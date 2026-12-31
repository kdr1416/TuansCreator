"""Put a package on this computer, new or over the version already there, and go back when it does not work out.

    python -B -m install.update <folder>    (from the unpacked package; the installer does this)
    python -B -m install.update --back      (from the installed folder: the version before)

Rules, skills, sounds, pictures, template/, videos and local/ are the person's: an update never writes them. Shared
numbers only gain the new ones, and a new number for one kind of video never covers one the person tuned. What is new in the template waits in template-moi/. What an update replaces goes to
backup/<version>/ first, so a failure or a power cut can be undone.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

from desk.common import store
from desk.common.store import StoreError

HERE = Path(__file__).resolve().parents[1]
MANIFEST, JOURNAL, NEW_TEMPLATE = "manifest.json", "cap-nhat.json", "template-moi"
MERGED = re.compile(r"brand/settings\.json|core/profiles/.+\.json")
SHARED, FOOTAGE = "brand/settings.json", "core/profiles/footage-edit/rules.json"
SYSTEM = ("name", "about", "engine", "uses")  # a kind's identity, written by the makers
BORROWED = ("sfx_min_gap_sec", "cut_tail_breath_sec", "cut_tail_max_sec", "min_segment_sec")  # 1.0 read these from footage for the explainer


def _read(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def _json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as error:
        raise StoreError(f"File {path} đang hỏng, chưa thay gì. Nhờ người hỗ trợ xem lại file này.") from error


def _dump(data) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def _theirs(path: str) -> bool:
    return bool(store.WRITABLE.fullmatch(path)) or path.split("/")[0] in ("template", "episodes", "local")


def _gain(mine, new):
    """Mine, plus the keys only the new one has."""
    if not (isinstance(mine, dict) and isinstance(new, dict)):
        return mine
    return {**{key: _gain(value, new.get(key)) for key, value in mine.items()}, **{key: value for key, value in new.items() if key not in mine}}


def _untouched(new, mine, shipped, later):
    """The part of new whose numbers underneath are still the shipped ones (or came with a later version)."""
    if isinstance(new, dict):
        part = lambda data, key: data.get(key) if isinstance(data, dict) else None
        found = {key: _untouched(value, part(mine, key), part(shipped, key), part(later, key)) for key, value in new.items()}
        return {key: value for key, value in found.items() if value is not None} or None
    return new if mine == (later if shipped is None else shipped) or mine is None else None


def _kind(path: str, mine: dict, new: dict, root: Path, package: Path) -> dict:
    """A kind of video after the update: its identity is the new one, its numbers stay the person's."""
    under = [(SHARED, lambda data: data)]
    if "/styles/" in path:  # a style also stands on the numbers of its profile
        under.append((path.split("/styles/")[0] + "/rules.json", lambda data: data.get("settings")))
    settings = new.get("settings") or {}
    for name, numbers in under:
        if not (root / "template" / name).is_file():
            settings = {}  # nothing to compare with: every number counts as tuned
            break
        settings = _untouched(settings, *(numbers(_json(folder / name)) for folder in (root, root / "template", package))) or {}
    new = {**new, **({"settings": settings} if "settings" in new else {})}
    if path == "core/profiles/explainer/rules.json" and (root / FOOTAGE).is_file():
        theirs = _json(root / FOOTAGE).get("lint_edit", {})
        new["lint_edit"] = {**new.get("lint_edit", {}), **{key: theirs[key] for key in BORROWED if key in theirs}}
    return {**_gain(mine, new), **{key: new[key] for key in SYSTEM if key in new}}


def _take(old, mine):
    """The keys of old, with my values where I have them."""
    if not (isinstance(old, dict) and isinstance(mine, dict)):
        return mine
    return {key: _take(value, mine[key]) if key in mine else value for key, value in old.items()}


GONE = object()


def _redo(old, after, now):
    """The version before (old), with what the person changed between the update (after) and now; GONE: not there."""
    if now == after:
        return old
    if isinstance(now, dict) and isinstance(after, dict):
        part = old if isinstance(old, dict) else {}
        found = {key: _redo(part.get(key, GONE), after.get(key, GONE), now.get(key, GONE)) for key in [*part, *(key for key in now if key not in part)]}
        return {key: value for key, value in found.items() if value is not GONE}
    return now


def _known(part, shared):
    return {key: _known(value, shared[key]) for key, value in part.items() if key in shared} if isinstance(part, dict) and isinstance(shared, dict) else part


def _back(root: Path, backup: Path, path: str, old: dict, after: dict, now: dict) -> dict:
    """A kind of video in the version before: numbers changed since the update stay, except those that version refuses."""
    before = lambda name: _read(backup / name) or _read(root / name) or b""
    program = b"".join(before(f"videocreator_harness/{name}.py") for name in ("profile", "settings")).decode()
    word = lambda name: not isinstance(name, str) or bool(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", program))
    data = _redo(old, after, now)
    if "settings" in data:
        data["settings"] = _known(data["settings"], json.loads(before(SHARED)))
    if "levels" in data:
        data["levels"] = {code: level for code, level in data["levels"].items() if word(code)}
    return {key: [name for name in value if word(name)] if key in ("effects", "opt_in", "opt_in_an") else value for key, value in data.items()}


def _journals(root: Path, state: str) -> list[Path]:
    found = [(data["step"], path.parent) for path in (root / "backup").glob(f"*/{JOURNAL}") if (data := _json(path))["state"] == state]
    return [folder for _, folder in sorted(found)]


def _undo(root: Path, backup: Path) -> None:
    journal = _json(backup / JOURNAL)
    for path, after in journal["files"].items():
        old, now = _read(backup / path), _read(root / path)
        if MERGED.fullmatch(path) and now and journal["state"] == "done" and hashlib.sha256(now).hexdigest() != after:
            mine, merged = json.loads(old), journal.get("merged", {}).get(path)
            both = "settings" in mine and merged  # both versions keep numbers per kind of video
            old = _dump(_back(root, backup, path, mine, merged, _json(root / path)) if both else _take(mine, _json(root / path)))  # numbers changed since the update stay
        if now != old:
            store._put(root / path, old)


def _changes(package: Path, root: Path, listed: dict) -> dict[str, bytes | None]:
    """path -> what the update writes there; None takes the file away."""
    found = {}
    for path in listed:
        data = (package / path).read_bytes()
        if not _theirs(path):
            found[path] = data
        elif path.startswith("template/"):
            if data != _read(root / path):
                found[path.replace("template", NEW_TEMPLATE, 1)] = data
        elif MERGED.fullmatch(path) and (root / path).is_file():
            mine = _json(root / path)
            new = json.loads(data)
            if (gained := _gain(mine, new) if path == SHARED else _kind(path, mine, new, root, package)) != mine:
                found[path] = _dump(gained)
    stale = [path for path in _json(root / MANIFEST)["files"] if not _theirs(path) and path not in listed]
    stale += [path.relative_to(root).as_posix() for path in (root / NEW_TEMPLATE).rglob("*") if path.is_file()]
    found = {**{path: None for path in stale}, **found}
    return {path: data for path, data in found.items() if _read(root / path) != data}


def apply(package: Path, root: Path) -> dict:
    """Install, or update when root holds a version. Raises with root as it was when a file cannot be written."""
    package, root = Path(package).resolve(), Path(root).resolve()
    manifest = _json(package / MANIFEST)
    if bad := [path for path, sha in manifest["files"].items() if store.sha(package, path) != sha]:
        raise StoreError(f"Bộ cài thiếu hoặc hỏng {len(bad)} file ({bad[0]}). Tải lại rồi giải nén lại, chưa có gì bị thay.")
    for backup in reversed(_journals(root, "writing")):  # the computer went off in the middle of the last update
        _undo(root, backup)
        shutil.rmtree(backup)
    if not (root / MANIFEST).is_file():
        for path in [*manifest["files"], MANIFEST]:  # the manifest last: without it the next run starts over
            store._put(root / path, (package / path).read_bytes())
        return {"replaced": list(manifest["files"]), "kept": [], "backup": None}

    changes = _changes(package, root, manifest["files"])
    kept = [path for path in manifest["files"] if _theirs(path) and not path.startswith("template/") and path not in changes]
    if (new := (package / MANIFEST).read_bytes()) != _read(root / MANIFEST):
        changes[MANIFEST] = new
    if not changes:
        return {"replaced": [], "kept": kept, "backup": None}
    version, homes = _json(root / MANIFEST)["version"], root / "backup"
    count = len(list(homes.glob(f"*/{JOURNAL}"))) + 1
    backup = next(home for number in range(1, 9999) if not (home := homes / (version + (f"-{number}" if number > 1 else ""))).exists())
    journal = {"from": version, "to": manifest["version"], "step": count, "state": "writing",
               "files": {path: data and hashlib.sha256(data).hexdigest() for path, data in changes.items()},
               "merged": {path: json.loads(data) for path, data in changes.items() if data and path != SHARED and MERGED.fullmatch(path)}}
    for path in changes:
        if (old := _read(root / path)) is not None:
            store._put(backup / path, old)
    store._put(backup / JOURNAL, _dump(journal))
    try:
        for path, data in changes.items():
            store._put(root / path, data)
        store._put(backup / JOURNAL, _dump({**journal, "state": "done"}))
    except BaseException:
        _undo(root, backup)
        shutil.rmtree(backup)
        raise
    return {"replaced": list(changes), "kept": kept, "backup": str(backup)}


def rollback(root: Path) -> None:
    """Back to the version before the last update."""
    root = Path(root).resolve()
    if not (done := _journals(root, "done")):
        raise StoreError("Không có bản cũ nào để quay về.")
    _undo(root, done[-1])
    store._put(done[-1] / JOURNAL, _dump({**_json(done[-1] / JOURNAL), "state": "back"}))


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if argv == ["--back"]:
            rollback(HERE)
            print(f"Đã quay về bản {_json(HERE / MANIFEST)['version']}.")
        elif len(argv) == 1 and not argv[0].startswith("-"):
            found = apply(HERE, Path(argv[0]))
            print(f"Đã chép {len(found['replaced'])} file." + (f" Giữ nguyên {len(found['kept'])} file của bạn. Bản cũ ở {found['backup']}" if found["backup"] else ""))
        else:
            print(__doc__)
            return 2
    except (StoreError, OSError) as error:
        print(f"Chưa xong, mọi thứ vẫn như cũ: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Settings page: names and ranges in catalog.json, numbers in the files the tools read.

    python -B -m desk.settings.values list [word] [--style X]                              ids, values, names
    python -B -m desk.settings.values set caption.size=90 "work.hooks=[1, 2]" [--style X]
    python -B -m desk.settings.values set level.SFX_GAP=off --style X                      off, warn or block

--style takes one kind of video (a profile or a style) and changes only that one; without it the number changes for
every kind that has none of its own. Checks and their limits belong to a kind, so they need --style.
"""

from __future__ import annotations

import argparse
import csv
import functools
import hashlib
import io
import json
import re
import sys
from pathlib import Path

from desk.common import store
from desk.common.store import StoreError
from tools.edit import dump_like
from videocreator_harness import settings
from videocreator_harness.profile import EXPLAINER_LEVELS, LEVELS

ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))["groups"]
EFFECTS = json.loads((ROOT / "desk" / "common" / "effects.json").read_text(encoding="utf-8"))
SHARED = json.loads((ROOT / "desk" / "library" / "shared.json").read_text(encoding="utf-8"))
SETTINGS, SPELLING = "brand/settings.json", "brand/spelling.json"
CSS, FONTS, SOUNDS = "brand/components/edopi-tokens.css", "brand/fonts/fonts.json", "brand/assets/sfx/sfx.csv"
EVERY = " Đổi ở đây là đổi cho mọi loại video."
NOTHING = object()
ALL_EFFECTS = list(dict.fromkeys(name for names in settings.EXPLAINER_EFFECTS.values() for name in names))
COLOR = re.compile(r"#[0-9A-Fa-f]{6}")


def _kind(root: Path, target: str | None) -> dict | None:
    """The kind of video being tuned; None: the numbers they all share."""
    if target in (None, "", "shared"):
        return None
    if kind := next((kind for kind in settings.kinds(root) if kind["id"] == target), None):
        return kind
    raise StoreError(f"Không có loại video {target}.")


class Files:
    """The files behind the page, in this copy or in its template. Changes wait in memory for one save."""

    def __init__(self, read, kind: dict | None):
        self.read, self.kind = read, kind
        self.own = kind["files"] if kind else []  # the profile, then the style: the later one wins
        self.text: dict[str, str] = {}
        self.data: dict[str, dict] = {}
        self.touched: set[str] = set()

    def _text(self, path: str) -> str:
        if path not in self.text:
            raw = self.read(path)
            if raw is None:
                raise KeyError(path)
            self.text[path] = raw.decode("utf-8")
        return self.text[path]

    def _json(self, path: str) -> dict:
        if path not in self.data:
            try:
                self.data[path] = json.loads(self._text(path).removeprefix("\ufeff"))
            except ValueError as error:
                raise StoreError(f"File {path} đang hỏng nên chưa đọc được: {error}") from error
        return self.data[path]

    def places(self, target: str) -> list[tuple[str, list[str]]]:
        """[(file, keys)] that may hold the value, low to high."""
        block, name = target.split(":", 1)
        keys = name.split(".")
        if block == "spelling":
            return [(SPELLING, keys)]
        shared = [(SETTINGS, keys)] if block == "settings" else []
        if block == "settings" and not _per_kind(name):
            return shared
        return shared + [(path, [{"lint": "lint_edit", "level": "levels"}.get(block, block), *keys]) for path in self.own]

    def held(self, place: tuple[str, list[str]]):
        """What this one file says, or NOTHING."""
        value = self._json(place[0])
        for key in place[1]:
            if not isinstance(value, dict) or key not in value:
                return NOTHING
            value = value[key]
        return value

    def _over(self, places):
        found = [value for place in places if (value := self.held(place)) is not NOTHING]
        return NOTHING if not found else functools.reduce(settings.merge, found) if all(isinstance(v, dict) for v in found) else found[-1]

    def get(self, target: str):
        """What counts now; KeyError when no file has it."""
        if target.startswith("css:"):
            if found := re.search(rf"^\s*{re.escape(target[4:])}:\s*([^;]+);", self._text(CSS), re.M):
                return found[1].strip()
            raise KeyError(target)
        if target.startswith("effects:"):
            on = self._effects()
            return [name for name in settings.EXPLAINER_EFFECTS[target[8:]] if name in on]
        value = self._over(self.places(target))
        if value is NOTHING:
            raise KeyError(target)
        return value

    def _effects(self) -> list[str]:
        """The effects of explainer videos that are on: one list for the four places; all of them when the file has none."""
        return self._json(self.own[0]).get("effects", ALL_EFFECTS)

    def level(self, code: str, default: str) -> str:
        value = self._over(self.places(f"level:{code}"))
        return default if value is NOTHING else value

    def put(self, target: str, value, default=NOTHING) -> None:
        """Write to the highest file; what equals the layer below (or a level's default) is left out, so it keeps following it."""
        if target.startswith("css:"):
            self.text[CSS] = re.sub(rf"^(\s*{re.escape(target[4:])}:\s*)[^;]+;", lambda m: f"{m[1]}{value};", self._text(CSS), count=1, flags=re.M)
            self.touched.add(CSS)
            return
        if target.startswith("effects:"):  # "pop" is in two places and is one switch
            on = {*self._effects(), *value} - (set(settings.EXPLAINER_EFFECTS[target[8:]]) - set(value))
            self._json(self.own[0])["effects"] = [name for name in ALL_EFFECTS if name in on]
            self.touched.add(self.own[0])
            return
        *lower, (path, keys) = self.places(target)
        below = self._over(lower)
        if value == (default if below is NOTHING else below):
            return self.drop(target)
        holder = self._json(path)
        for key in keys[:-1]:
            holder = holder.setdefault(key, {})
        holder[keys[-1]] = value
        self.touched.add(path)

    def drop(self, target: str) -> None:
        """Take the number out of the highest file, and the group it leaves empty."""
        path, keys = self.places(target)[-1]
        if self.held((path, keys)) is NOTHING:
            return
        for depth in range(len(keys) - 1, -1, -1):
            holder = self.held((path, keys[:depth]))
            del holder[keys[depth]]
            if holder or depth < 2:  # the block itself stays, empty
                break
        self.touched.add(path)

    def changes(self) -> dict[str, bytes]:
        return {path: (self.text[path] if path == CSS else dump_like(self.text[path], self.data[path])).encode() for path in sorted(self.touched)}


def _per_kind(name: str) -> bool:
    group, _, key = name.partition(".")
    return key.split(".")[0] in settings.KEYS.get(group, {}) and not {group, name} & settings.SHARED_ONLY


def _reader(root: Path):
    return lambda path: (Path(root) / path).read_bytes() if (Path(root) / path).is_file() else None


def _here(root: Path, target: str | None) -> Files:
    kind = _kind(root, target)
    files = Files(_reader(root), kind)
    for path in files.own:
        files._json(path)
    try:
        settings.load(root, kind and kind["profile"], kind and kind["style"])
    except ValueError as error:
        raise StoreError(f"File cấu hình có chỗ sai nên chưa mở được: {error}") from error
    return files


def _every_kind(root: Path) -> list[tuple[str, str, Files]]:
    """(id, name, files) of the kinds that can be read; a broken one says so when it is opened."""
    out = []
    for kind in settings.kinds(root):
        try:
            out.append((kind["id"], kind["name"], _here(root, kind["id"])))
        except StoreError:
            continue
    return out


def _handed_out(root: Path, target: str | None) -> Files | None:
    if store.template(root, SETTINGS) is None:
        return None
    return Files(lambda path: store.template(root, path), _kind(root, target))


def _shown(target: str, raw):
    """--caption-size: 72px → 72 · colours in capitals."""
    if not target.startswith("css:"):
        return raw
    number = re.fullmatch(r"(-?\d+(?:\.\d+)?)px", raw)
    return raw.upper() if not number else float(number[1]) if "." in number[1] else int(number[1])


def _stored(root: Path, target: str, value):
    """The other way round; a font id becomes the family list the explainer reads."""
    if target == "css:--caption-font":
        return f'"{next(f["family"] for f in _fonts(root) if f["id"] == value)}", "Bebas Neue", sans-serif'
    if target.startswith("css:"):
        return value.upper() if isinstance(value, str) else f"{value:g}px"
    return value


def _fonts(root: Path) -> list[dict]:
    return json.loads((Path(root) / FONTS).read_text(encoding="utf-8"))


def _options(root: Path, row: dict, value) -> list[list] | None:
    source = row.get("from")
    if source == "fonts":
        return [[font["id"], font["name"]] for font in _fonts(root)]
    if source == "sounds":
        path = Path(root) / SOUNDS
        rows = csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig"))) if path.is_file() else []
        sounds = [[Path(r["file"]).stem, r["use"] or Path(r["file"]).stem] for r in rows]
        found = [[None, "Không có tiếng"], ["accent", "Theo chữ nhấn"], *sounds]
        return found if any(option == value for option, _ in found) else [*found, [value, f"{value} (không còn trong thư viện)"]]
    if source == "effects":
        place = row["to"][0].split(":")[1]
        return [[name, SHARED["enter-pop" if (place, name) == ("enter", "pop") else name][2]] for name in settings.EXPLAINER_EFFECTS[place]]
    return row.get("options")


def _uses(files: Files, row: dict) -> bool:
    """Whether this kind of video shows the row; the shared page has every row but the ones that belong to a kind."""
    if row.get("only"):
        return bool(files.kind) and row["only"] == files.kind["profile"]
    for target in row.get("to", []):
        block, name = target.split(":", 1)
        if block == "settings" and files.kind and _per_kind(name) and name.split(".")[0] not in files.kind["uses"]:
            return False
    return bool(row.get("to") or row["codes"])


def _codes(files: Files, row: dict) -> list[str]:
    """The checks of the row that this kind of video can set."""
    if not files.kind:
        return []
    explainer = files.kind["profile"] == "explainer"
    return [code for code in row.get("codes", []) if (code in EXPLAINER_LEVELS) == explainer]


def _rows(files: Files) -> list[tuple[str, dict]]:
    """(group, row) with one row per effect where the catalog says "each"; rows whose key is not in the files are left out."""
    out = []
    for group in CATALOG:
        for row in group["items"]:
            targets = row.get("to", [])
            row = {**row, "codes": _codes(files, row), "by": row.get("by_kind", {}).get(files.kind and files.kind["profile"], row["by"])}
            if not _uses(files, row):
                continue
            if not targets:
                out.append((group["name"], {**row, "id": f"level.{row['codes'][0]}", "to": []}))
                continue
            try:
                value = files.get(targets[0])
            except KeyError:
                continue
            keys = [f".{key}" for key in value] if row.get("each") else [""]
            for key in keys:
                name = targets[0] + key
                one = {**row, "to": [target + key for target in targets], "title": row["title"].replace("{name}", EFFECTS.get(key[1:], key[1:])),
                       "id": (name.split(":", 1)[1] if name.startswith("settings:") else name.replace(":--", ".").replace(":", "."))}
                if row.get("each") and isinstance(value[key[1:]], list):
                    one["kind"] = "range"
                out.append((group["name"], one))
    return out


def _state(files: Files, row: dict) -> tuple:
    """Every value and level behind the row."""
    codes, targets = row["codes"], row["to"]
    return [files.get(target) for target in targets], [files.level(code, row["level"]) for code in codes]


def _layered(files: Files, row: dict) -> list[str]:
    """What the row keeps per kind of video, as places to look: its numbers, and its checks where there is a kind below."""
    if row["to"] and not any(target.startswith("lint:") or target.startswith("settings:") and _per_kind(target[9:]) for target in row["to"]):
        return []
    if any(target.startswith("css:") for target in row["to"]):
        return []
    return [*row["to"], *(f"level:{code}" for code in row["codes"] if len(files.own) > 1 or not row["to"])]


def _from(files: Files, row: dict, names: dict[str, str], others: list[tuple[str, Files]]) -> dict:
    """Where the number comes from, and what it goes back to."""
    found = {"own": False, "label": None, "back": None, "kept": []}
    targets = _layered(files, row)
    if not targets:
        return found
    if not files.kind:
        return {**found, "kept": [name for name, other in others if any(other.held(other.places(target)[-1]) is not NOTHING for target in targets)]}

    def source(places) -> str | None:
        return next((path for path, keys in reversed(places) if files.held((path, keys)) is not NOTHING), None)

    top, *lower = reversed(files.own)
    found["own"] = any(source(files.places(target)) == top for target in targets) or not lower and not row["to"]
    below = next((path for target in targets if (path := source(files.places(target)[:-1]))), lower[0] if lower else None)
    if found["own"]:
        return {**found, "label": "Riêng loại này", "back": f"Về {names[below]}" if below else None}
    return {**found, "label": f"Theo {names[below]}"}


def list_settings(root: Path, target: str | None) -> list[dict]:
    """The page's groups; `changed` compares with the copy as it was handed out, `from` tells which layer the number is in."""
    files, first = _here(root, target), _handed_out(root, target)
    kinds = settings.kinds(root)
    names = {SETTINGS: "bản chung", **{kind["files"][-1]: kind["name"] for kind in kinds}}
    others = [] if files.kind else [(name, other) for _, name, other in _every_kind(root)]
    groups: dict[str, list] = {}
    for group, row in _rows(files):
        values, levels = _state(files, row)
        value = _shown(row["to"][0], values[0]) if values else None
        try:
            changed = first is not None and _state(first, row) != (values, levels)
        except KeyError:  # the person's own style, or a key newer than the template
            changed = False
        everyone = files.kind and row["to"] and not row.get("only") and not _layered(files, row)
        groups.setdefault(group, []).append({
            "id": row["id"], "title": row["title"], "help": row["help"] + (EVERY if everyone else ""), "kind": row["kind"], "value": value,
            "options": _options(root, row, value), **{key: row.get(key) for key in ("min", "max", "step", "unit", "by", "always")},
            "level": levels[0] if levels else None, "changed": changed, "targets": row["to"], "from": _from(files, row, names, others)})
    notes = {group["name"]: group.get("notes", {}).get(files.kind and files.kind["profile"]) for group in CATALOG}
    return [{"name": name, "note": notes[name], "items": items} for name, items in groups.items()]


def sha(root: Path, target: str | None) -> str:
    """One hash over every file a number on this page can come from."""
    kind = _kind(root, target)
    paths = [SETTINGS, SPELLING, CSS, *(kind["files"] if kind else [])]
    return hashlib.sha256("".join(store.sha(root, path) for path in paths).encode()).hexdigest()


def _checked(root: Path, row: dict, value, now):
    """The value as it will be saved, or a StoreError the person can act on."""
    title, kind, unit = row["title"], row["kind"], f" {row['unit']}" if row.get("unit") else ""

    def number(v) -> bool:
        return settings._is(v, "num") and row["min"] <= v <= row["max"]

    if kind in ("number", "range"):
        limits = f"từ {settings.show(row['min'])} đến {settings.show(row['max'])}{unit}"
        if kind == "number" and not number(value):
            raise StoreError(f"{title}: chọn một số {limits}.")
        if kind == "range":
            if not isinstance(value, list) or len(value) != 2 or not all(map(number, value)):
                raise StoreError(f"{title}: chọn hai số {limits}.")
            if value[0] > value[1]:
                raise StoreError(f"{title}: số đầu phải nhỏ hơn hoặc bằng số sau.")
    elif kind == "switch" and not isinstance(value, bool):
        raise StoreError(f"{title}: chỉ có bật hoặc tắt.")
    elif kind == "color" and not (isinstance(value, str) and COLOR.fullmatch(value)):
        raise StoreError(f"{title}: màu phải có dạng #1B8556.")
    elif kind == "choice" and not any(type(value) is type(option) and value == option for option, _ in _options(root, row, now)):
        raise StoreError(f"{title}: không có lựa chọn này.")
    elif kind == "list":
        if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
            raise StoreError(f"{title}: mỗi dòng là một từ, không để trống.")
        if options := [option for option, _ in _options(root, row, now) or []]:
            if not set(value) <= set(options):
                raise StoreError(f"{title}: không có lựa chọn này.")
            if not set(row.get("always", [])) <= set(value):
                raise StoreError(f"{title}: phải có {', '.join(row.get('always', []))}.")
            return [option for option in options if option in value]
    elif kind == "map" and not (isinstance(value, dict) and all(k.strip() and isinstance(v, str) and v.strip() for k, v in value.items())):
        raise StoreError(f"{title}: mỗi dòng cần đủ hai chữ, không để trống.")
    elif kind == "level":
        raise StoreError(f"{title}: chỉ chọn mức Tắt, Nhắc hoặc Chặn.")
    return value


def _find(root: Path, files: Files, ids) -> dict[str, dict]:
    rows = {row["id"]: row for _, row in _rows(files)}
    if unknown := [i for i in ids if i not in rows]:
        having = [] if files.kind else [kind for kind, _, other in _every_kind(root) if any(
            row["id"] in unknown or any(f"level.{code}" in unknown for code in row["codes"]) for _, row in _rows(other))]
        raise StoreError(f"Mục này riêng từng loại. Thêm --style và một trong: {', '.join(having)}." if having else
                         f"Không có thông số {', '.join(unknown)}.")
    return {i: rows[i] for i in ids}


def _save(root: Path, files: Files, rows: dict[str, dict], label: str) -> None:
    changes = files.changes()
    names = [row["title"] for row in rows.values()]
    store.write(root, f"{label}: {names[0] if len(names) == 1 else f'{len(names)} thông số'}", changes)


def _fresh(root: Path, target: str | None, seen: str) -> None:
    if seen != sha(root, target):
        raise StoreError(f"Cấu hình {store.ELSEWHERE}")


def set_values(root: Path, target: str | None, changes: dict[str, dict], seen: str | None) -> None:
    """{id: {"value": …, "level": …}}, either key alone too; all of it is one step to undo. `seen` is sha() when the page loaded.
    `target`: one kind of video, or None / "shared" for the numbers they share."""
    with store.LOCK:
        if seen is not None:
            _fresh(root, target, seen)
        files = _here(root, target)
        rows = _find(root, files, changes)
        for i, change in changes.items():
            row = rows[i]
            if not isinstance(change, dict) or not change or not set(change) <= {"value", "level"}:
                raise StoreError(f"{row['title']}: chưa có gì để lưu.")
            now = _shown(row["to"][0], files.get(row["to"][0])) if row["to"] else None
            value = _checked(root, row, change["value"], now) if "value" in change else now
            if value != now or "level" in change:  # a row with two numbers sets both, though it shows the first
                for place in row["to"]:
                    files.put(place, _stored(root, place, value))
            if "level" in change:
                if not row["codes"] or change["level"] not in LEVELS:
                    raise StoreError(f"{row['title']}: chọn mức Tắt, Nhắc hoặc Chặn.")
                for code in row["codes"]:
                    files.put(f"level:{code}", change["level"], row["level"])
        if rows:
            _save(root, files, rows, "Đổi")


def reset(root: Path, target: str | None, ids: list[str]) -> None:
    """These settings as they were handed out."""
    with store.LOCK:
        files, first = _here(root, target), _handed_out(root, target)
        if first is None:
            raise StoreError("Máy này không có bản mẫu để trả về. Dùng Hoàn tác.")
        rows = _find(root, files, ids)
        for row in rows.values():
            try:
                values, levels = _state(first, row)
            except KeyError as error:
                raise StoreError(f"{row['title']}: bản mẫu không có mục này. Dùng Hoàn tác.") from error
            for place, value in zip(row["to"], values):
                files.put(place, value)
            for code, level in zip(row["codes"], levels):
                files.put(f"level:{code}", level, row["level"])
        if rows:
            _save(root, files, rows, "Về bản mẫu")


def drop(root: Path, target: str, ids: list[str], seen: str) -> None:
    """These settings follow the layer below again."""
    with store.LOCK:
        _fresh(root, target, seen)
        files = _here(root, target)
        rows = _find(root, files, ids)
        names = {SETTINGS: "", **{path: "" for path in files.own}}
        for row in rows.values():
            if not _from(files, row, names, [])["back"]:
                raise StoreError(f"{row['title']}: không giữ số riêng ở đây.")
            for place in _layered(files, row):
                files.drop(place)
        if rows:
            _save(root, files, rows, "Bỏ số riêng")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("list", "set"))
    parser.add_argument("what", nargs="*", help="list: part of a name; set: id=value …")
    parser.add_argument("--style", help="one kind of video: the style of its episode.json, or the profile when it has none")
    parser.add_argument("--root", type=Path, default=ROOT)
    a = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if a.do == "list":
            for item in (item for group in list_settings(a.root, a.style) for item in group["items"]):
                line = f"{item['id']} = {json.dumps(item['value'], ensure_ascii=False)}{f' [{item['level']}]' if item['level'] else ''} · {item['title']}"
                if all(word.lower() in line.lower() for word in a.what):
                    print(line)
            return 0
        by_code = {code: row["id"] for _, row in _rows(_here(a.root, a.style)) for code in row["codes"]}
        changes: dict[str, dict] = {}
        for pair in a.what:
            name, equals, text = pair.partition("=")
            if not equals:
                raise StoreError(f"Thiếu dấu = trong {pair}")
            if name.startswith("level."):
                changes.setdefault(by_code.get(name[6:], name), {})["level"] = text
                continue
            try:
                value = json.loads(text)
            except ValueError:
                value = text
            changes.setdefault(name, {})["value"] = value
        set_values(a.root, a.style, changes, None)
        print(f"Đã lưu: {', '.join(changes)}")
        return 0
    except StoreError as error:
        print(error)
        return 2


if __name__ == "__main__":
    sys.exit(main())

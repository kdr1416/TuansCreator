"""Rule texts: each "## " section of brand/STYLE.md, brand/rules/, brand/styles/ and MOTION is one rule; "" names the text above the first section.

    python -B -m desk.rules.texts list [--style <style>]
    python -B -m desk.rules.texts save brand/rules/captions.md --from <file>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from desk.common import store
from desk.common.store import StoreError
from tools.sync_skills import MAX_CHARS, broken_links
from videocreator_harness import settings

ROOT = Path(__file__).resolve().parents[2]
OFF = "local/off.json"  # {file: {title: {"text", "after": titles above it}}}: rules switched off; the assistant never reads it
OWN = "brand/rules/rieng.md"
MOTION = "core/skills/video-build/references/text-emphasis-motion.md"  # how accent text moves: the only rule file outside brand/
OWN_HEAD = "# Quy tắc riêng\n\n"
SECTION = re.compile(r"^## .*(?:\r?\n|\Z)", re.M)
STALE = f"Quy tắc này {store.ELSEWHERE}"


def _paths(root: Path) -> list[str]:
    found = [p.relative_to(root).as_posix() for folder in ("rules", "styles") for p in sorted((root / "brand" / folder).glob("*.md"))]
    return [path for path in [OWN, "brand/STYLE.md"] if (root / path).is_file()] + [path for path in found if path != OWN] \
        + [path for path in [MOTION] if (root / path).is_file()]


def _off(root: Path) -> dict:
    file = root / OFF
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}


def _split(text: str) -> tuple[str, list[dict]]:
    """The "# " line, then the sections in order."""
    top = re.match(r"\ufeff?# .*(?:\r?\n|\Z)", text)
    head, rest = (top[0], text[top.end():]) if top else ("", text)
    starts = [m.start() for m in SECTION.finditer(rest)]
    pieces = [rest[:starts[0] if starts else None], *(rest[a:b] for a, b in zip(starts, [*starts[1:], None]))]
    return head, [{"title": (piece.splitlines()[0][3:].strip() if number else ""), "raw": piece, "off": False}
                  for number, piece in enumerate(pieces) if number or piece.strip()]


def _load(root: Path, path: str) -> tuple[str, list[dict]]:
    """The file's first line and its rules, those switched off back in their place."""
    file = root / path
    head, found = _split(file.read_bytes().decode("utf-8") if file.is_file() else "")
    for title, entry in sorted(_off(root).get(path, {}).items(), key=lambda pair: len(pair[1]["after"])):
        at = max((n for n, rule in enumerate(found, 1) if rule["title"] in entry["after"]), default=0)
        found.insert(at, {"title": title, "raw": entry["text"], "off": True})
    return head, found


def sections(root: Path, path: str) -> dict[str, str]:
    """{id of a rule: its text} of one file."""
    return {f"{path}#{rule['title']}": rule["raw"] for rule in _load(Path(root), path)[1]}


def rule_of(code: str, rules: dict[str, str]) -> str:
    """The rule that has a line of its own for `code`, else the first that names it; "" for none."""
    own = re.compile(rf"^[|-] `{re.escape(code)}`", re.M)
    return next((key for key, raw in rules.items() if own.search(raw)), next((key for key, raw in rules.items() if f"`{code}`" in raw), ""))


def _parts(raw: str, title: str) -> tuple[str, str, str]:
    """Heading and blank lines, the body people edit, the end of the section."""
    start = SECTION.match(raw).end() if title else 0
    body = raw[start:]
    lead = len(body) - len(body.lstrip("\r\n"))
    tail = len(body.rstrip())
    return raw[:start + lead], body[lead:tail], body[max(tail, lead):]


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class _Numbers:
    """{name} → the value people read; a name the open kind of video does not know takes the value of one that does."""

    def __init__(self, root: Path, style: str | None):
        self.root, self.found = root, {}
        self.kinds = dict.fromkeys([(None, style), (None, None), *((kind["profile"], kind["style"]) for kind in settings.kinds(root))])

    def __call__(self, name: str) -> str | None:
        if name not in self.found:
            self.found[name] = None
            for profile, style in self.kinds:
                try:
                    self.found[name] = settings.show(settings.resolve(name, self.root, style, profile))
                    break
                except ValueError:
                    continue
        return self.found[name]


def check_text(root: Path, path: str, new: str, old: str = "") -> None:
    """Refuse a file the assistant could not follow: too long, an unknown {name} or a link to nothing (that `old` did not have)."""
    if len(new) >= MAX_CHARS:
        raise StoreError(f"Dài quá: {len(new)} ký tự, mỗi file phải dưới {MAX_CHARS}. Rút gọn hoặc bỏ bớt rồi lưu lại.")
    value = _Numbers(root, None)
    if wrong := [name for name in settings.names(new) if value(name) is None and name not in settings.names(old)]:
        raise StoreError(f"Không có thông số tên {{{wrong[0]}}}. Kiểm lại tên trong ngoặc nhọn.")
    if wrong := [link for link in broken_links(root / path, new) if link not in broken_links(root / path, old)]:
        raise StoreError(f"Liên kết tới file không có: {wrong[0]}")


def list_texts(root: Path, style: str | None = None) -> list[dict]:
    root = Path(root)
    value, groups = _Numbers(root, style), []
    off = _off(root)
    for path in dict.fromkeys([*_paths(root), *(path for path in off if off[path])]):
        head, found = _load(root, path)
        template = store.template(root, path)
        first = {rule["title"]: rule["raw"] for rule in _split(template.decode("utf-8"))[1]} if template is not None else {}
        name = head.lstrip("\ufeff# ").strip() or (OWN_HEAD if path == OWN else path).strip("# \n")
        items = []
        for rule in found:
            title, raw = rule["title"], rule["raw"]
            body = _parts(raw, title)[1].replace("\r\n", "\n")
            numbers = {key: shown for key in settings.names(body) if (shown := value(key)) is not None}
            items.append({
                "id": f"{path}#{title}", "title": title or "Chung", "body": body, "numbers": numbers,
                "shown": settings.NAME.sub(lambda m: numbers.get(m[1], m[0]), body),
                "off": rule["off"], "locked": path in store.LOCKED, "own": path == OWN, "sha": _hash(raw),
                "changed": template is not None and (rule["off"] or raw.replace("\r\n", "\n").strip() != first.get(title, "").replace("\r\n", "\n").strip()),
            })
        groups.append({"name": name, "items": items})
    return groups


def _open(root: Path, text_id: str) -> tuple[Path, str, str, list[dict], dict]:
    root, (path, _, title) = Path(root), text_id.partition("#")
    if path in store.LOCKED:
        raise StoreError("Quy tắc về quyền riêng tư luôn bật và không sửa được.")
    head, found = _load(root, path)
    rule = next((rule for rule in found if rule["title"] == title), None)
    if rule is None:
        raise StoreError(f"Không còn quy tắc này. Tải lại trang. ({text_id})")
    return root, path, head, found, rule


def _name(rule: dict, head: str) -> str:
    return rule["title"] or head.lstrip("\ufeff# ").strip()


def _join(head: str, found: list[dict]) -> str:
    text = head
    for rule in (rule for rule in found if not rule["off"]):
        text += ("" if not text or text.endswith("\n") else "\n") + rule["raw"]
    return text


def _save(root: Path, path: str, head: str, found: list[dict], label: str) -> None:
    """The file and local/off.json, as one step."""
    kept = {rule["title"]: {"text": rule["raw"], "after": [above["title"] for above in found[:n]]} for n, rule in enumerate(found) if rule["off"]}
    off = {key: rows for key, rows in {**_off(root), path: kept}.items() if rows}
    old = (root / path).read_bytes().decode("utf-8") if (root / path).is_file() else ""
    text = _join(head, found)
    check_text(root, path, text, old + "".join(row["text"] for row in _off(root).get(path, {}).values()))
    empty = path == OWN and not found
    store.write(root, label, {path: None if empty else text.encode("utf-8"),
                              OFF: json.dumps(off, ensure_ascii=False, indent=2).encode("utf-8") if off else None})


def _lines(body: str) -> str:
    body = body.replace("\r\n", "\n").strip()
    if not body:
        raise StoreError("Quy tắc đang trống. Muốn bỏ thì tắt nó đi.")
    if SECTION.search(body):
        raise StoreError("Trong một quy tắc không dùng dòng bắt đầu bằng “## ”: đó là tên quy tắc khác. Thêm quy tắc mới thay vào đó.")
    return body


def save_text(root: Path, text_id: str, body: str, sha: str) -> None:
    with store.LOCK:
        root, path, head, found, rule = _open(root, text_id)
        body = _lines(body)
        if _hash(rule["raw"]) != sha:
            raise StoreError(STALE)
        if rule["off"]:
            raise StoreError("Quy tắc đang tắt. Bật lại rồi hãy sửa.")
        before, _, after = _parts(rule["raw"], rule["title"])
        newline = "\r\n" if "\r\n" in head + rule["raw"] else "\n"
        rule["raw"] = before + body.replace("\n", newline) + after
        _save(root, path, head, found, f"Sửa quy tắc: {_name(rule, head)}")


def add_text(root: Path, title: str, body: str) -> str:
    with store.LOCK:
        root, title = Path(root), " ".join(title.split())
        if not title:
            raise StoreError("Quy tắc mới cần một cái tên.")
        head, found = _load(root, OWN)
        if any(rule["title"] == title for rule in found):
            raise StoreError(f"Đã có quy tắc tên “{title}”.")
        if found and not found[-1]["raw"].endswith("\n\n"):
            found[-1]["raw"] = found[-1]["raw"].rstrip() + "\n\n"
        found.append({"title": title, "raw": f"## {title}\n\n{_lines(body)}\n", "off": False})
        _save(root, OWN, head or OWN_HEAD, found, f"Thêm quy tắc: {title}")
        return f"{OWN}#{title}"


def set_off(root: Path, text_id: str, off: bool) -> None:
    with store.LOCK:
        root, path, head, found, rule = _open(root, text_id)
        rule["off"] = bool(off)
        _save(root, path, head, found, f"{'Tắt' if off else 'Bật'} quy tắc: {_name(rule, head)}")


def reset(root: Path, text_id: str) -> None:
    """Back to the handed-out text; a rule the person added is removed."""
    with store.LOCK:
        root, path, head, found, rule = _open(root, text_id)
        if path == OWN:
            found.remove(rule)
            return _save(root, path, head, found, f"Xoá quy tắc: {_name(rule, head)}")
        template = store.template(root, path)
        first = next((r["raw"] for r in _split(template.decode("utf-8"))[1] if r["title"] == rule["title"]), None) if template is not None else None
        if first is None:
            raise StoreError("Quy tắc này không có bản mẫu để trả về.")
        rule.update(raw=first.replace("\r\n", "\n").replace("\n", "\r\n" if "\r\n" in head else "\n"), off=False)
        _save(root, path, head, found, f"Về bản mẫu: {_name(rule, head)}")


def save_file(root: Path, path: str, text: str) -> None:
    """The whole file at once: how the assistant saves."""
    with store.LOCK:
        root = Path(root)
        if path in store.LOCKED or path != MOTION and not re.fullmatch(r"brand/(?:STYLE|(?:rules|styles)/[\w.-]+)\.md", path):
            raise StoreError(f"Không được sửa {path} từ đây.")
        old = (root / path).read_bytes().decode("utf-8") if (root / path).is_file() else ""
        check_text(root, path, text, old)
        store.write(root, f"Sửa quy tắc: {Path(path).name}", {path: text.replace("\r\n", "\n").replace("\n", "\r\n" if "\r\n" in old else "\n").encode("utf-8")})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("list", "save"))
    parser.add_argument("path", nargs="?", default="", help="save: brand/rules/<file>.md")
    parser.add_argument("--from", dest="source", type=Path, help="save: the new text of the whole file")
    parser.add_argument("--style", help="episode.json → style")
    parser.add_argument("--root", type=Path, default=ROOT)
    a = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if a.do == "list":
            for group in list_texts(a.root, a.style):
                for item in group["items"]:
                    print(f"{item['id']}{' [tắt]' if item['off'] else ''}{' [khoá]' if item['locked'] else ''} · {group['name']}")
            return 0
        if not a.path or not a.source:
            parser.error("save needs a path and --from")
        save_file(a.root, a.path, a.source.read_text(encoding="utf-8-sig"))
        print(f"Đã lưu: {a.path}")
        return 0
    except (StoreError, OSError) as error:
        print(error)
        return 2


if __name__ == "__main__":
    sys.exit(main())

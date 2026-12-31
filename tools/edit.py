#!/usr/bin/env python3
"""Look at and change edit.json by item id: change -> lint -> write -> build props, in one command.

    python -B -m tools.edit --episode <id> show [ID ...]        # no id: one line per item
    python -B -m tools.edit --episode <id> apply [--dry-run] <<'JSON'
    {"remove": ["S07"],
     "set": {"O-P1a": {"size": 160, "note": null}, "root": {"revision": "r8"}},
     "add": {"overlays": [{"id": "FX-P9", "type": "fx", "fx": "shake", "segment": "E01", "after": "O-P1a"}]}}
    JSON
    python -B -m tools.edit --episode <id> undo                 # back to the file before the last change

Order: remove, set (JSON merge patch: null drops a field, a list is replaced whole), add (`after`: an id, null = first;
default last). A change that brings a new lint blocker or fails to build leaves edit.json and props.json as they were.
The previous edit.json goes to build/history/. --sheet: three frames of every changed item in build/tmp/edit-sheet.jpg;
--at 12.4,15 adds those seconds.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from tools import build_edit, lint_edit
from videocreator_harness.episode import file_fingerprint

ROOT = Path(__file__).resolve().parents[1]
LISTS = ("segments", "overlays", "sfx")
REFS = ("segment", "on", "pairWith", "holdUntil")  # fields that hold another item's id
SHOWN = 10  # findings printed per kind


class EditError(ValueError):
    pass


def items(edit: dict) -> dict[str, dict]:
    return {item["id"]: item for name in LISTS for item in edit.get(name, [])}


def dangling(edit: dict) -> set[str]:
    ids = set(items(edit))
    found = {f"{i['id']}.{f} -> {i[f]}" for i in items(edit).values() for f in REFS if i.get(f) is not None and i[f] not in ids}
    return found | {f"cine.leak -> {x}" for x in (edit.get("cine") or {}).get("leak", []) if x not in ids}


def merge(old: Any, patch: Any) -> Any:
    if not isinstance(patch, dict):
        return patch
    out = dict(old) if isinstance(old, dict) else {}
    for key, value in patch.items():
        if value is None:
            out.pop(key, None)
        else:
            out[key] = merge(out.get(key), value)
    return out


def apply_change(edit: dict, change: dict) -> dict:
    if not isinstance(change, dict) or not change or set(change) - {"remove", "set", "add"}:
        raise EditError("cần JSON có khoá remove, set hoặc add")
    new = copy.deepcopy(edit)

    def place(item_id: str) -> tuple[list, int]:
        for name in LISTS:
            for i, item in enumerate(new.get(name, [])):
                if item["id"] == item_id:
                    return new[name], i
        raise EditError(f"không có mục {item_id!r}")

    for item_id in change.get("remove", []):
        where, i = place(item_id)
        del where[i]
    for item_id, patch in change.get("set", {}).items():
        if not isinstance(patch, dict):
            raise EditError(f"{item_id}: set cần một object các trường")
        if item_id == "root":
            if lists := set(patch) & set(LISTS):
                raise EditError(f"root: sửa {', '.join(sorted(lists))} theo từng id")
            new = merge(new, patch)
        else:
            where, i = place(item_id)
            where[i] = merge(where[i], patch)
    for name, added in change.get("add", {}).items():
        if name not in LISTS:
            raise EditError(f"add: {name!r} không phải {', '.join(LISTS)}")
        for item in added:
            item = dict(item)
            if not item.get("id"):
                raise EditError(f"add {name}: mục mới thiếu id")
            target = new.setdefault(name, [])
            at = len(target)
            if "after" in item:
                after = item.pop("after")
                where, i = (target, -1) if after is None else place(after)
                if where is not target:
                    raise EditError(f"{item['id']}: {after!r} không nằm trong {name}")
                at = i + 1
            target.insert(at, item)
    counts = Counter(item.get("id") for name in LISTS for item in new.get(name, []))
    if twice := [str(i) for i, n in counts.items() if n > 1 or not i]:
        raise EditError(f"id trùng hoặc trống: {', '.join(twice)}")
    if broken := dangling(new) - dangling(edit):
        raise EditError(f"trỏ tới mục không có: {'; '.join(sorted(broken))}")
    return new


def dump_like(text: str, data: dict) -> str:
    """JSON in the layout of `text`: BOM, indent, line ends, last newline."""
    indent = re.search(r"\n( +)\"", text)
    out = json.dumps(data, ensure_ascii=False, indent=len(indent.group(1)) if indent else 1)
    out += "\n" if text.endswith("\n") else ""
    return ("\ufeff" if text.startswith("\ufeff") else "") + (out.replace("\n", "\r\n") if "\r\n" in text else out)


def diff(before: dict, after: dict) -> list[str]:
    def short(value: Any) -> str:
        text = json.dumps(value, ensure_ascii=False)
        return text if len(text) <= 160 else f"{text[:157]}..."

    old, new = ({**items(e), "root": {k: v for k, v in e.items() if k not in LISTS}} for e in (before, after))
    lines = [f"- {i}" for i in old if i not in new]
    for i, item in new.items():
        if i not in old:
            lines.append(f"+ {i} {short(item)}")
            continue
        lines += [f"{i}.{k}: {short(old[i][k]) if k in old[i] else '(chưa có)'} → {short(item[k]) if k in item else '(bỏ)'}"
                  for k in dict.fromkeys([*old[i], *item]) if old[i].get(k) != item.get(k) or (k in old[i]) != (k in item)]
    return lines


def fresh(before: list[dict], after: list[dict]) -> list[dict]:
    """Findings of `after` that `before` lacks; numbers are masked so a moved time is not a new finding."""
    key = lambda f: (f["code"], re.sub(r"(?<![\w-])\d+(\.\d+)?", "#", f["detail"]))  # noqa: E731
    left, new = Counter(map(key, before)), []
    for finding in after:
        if left[key(finding)]:
            left[key(finding)] -= 1
        else:
            new.append(finding)
    return new


def clock(frame: int, fps: int) -> str:
    return f"{int(frame / fps // 60)}:{frame / fps % 60:04.1f}"


def spans(props: dict) -> dict[str, str]:
    return {i["id"]: clock(i["startFrame"], props["fps"]) + (f"–{clock(i['startFrame'] + i['durationFrames'], props['fps'])}"
                                                             if "durationFrames" in i else "")
            for name in LISTS for i in props.get(name, [])}


def try_build(episode_id: str) -> tuple[dict, str]:
    try:
        return build_edit.build_props(episode_id), ""
    except Exception as error:  # noqa: BLE001  any failure means "not built": the caller restores the files
        return {}, f"{type(error).__name__}: {error}"


def last_lint(path: Path, episode_id: str) -> dict:
    try:
        log = json.loads((path.parent / "build" / "log" / "lint-edit.json").read_text(encoding="utf-8"))
        if log["editSha256"] == file_fingerprint(path):
            return log
    except (OSError, ValueError, KeyError):
        pass
    return lint_edit.lint_edit(path, episode_id=episode_id)


def show(path: Path, episode_id: str, ids: list[str]) -> dict:
    edit = json.loads(path.read_text(encoding="utf-8-sig"))
    found = items(edit)
    if missing := [i for i in ids if i not in found and i != "root"]:
        raise EditError(f"không có mục {', '.join(missing)}")
    props, error = try_build(episode_id)
    at = spans(props) if props else {}
    if error:
        print(f"Chưa tính được mốc giờ: {error}")
    for i in ids or found:
        item = found.get(i) or {k: v for k, v in edit.items() if k not in LISTS}
        if ids:
            print(f"{i} {at.get(i, '')} {json.dumps(item, ensure_ascii=False)}")
        else:
            kind = item.get("motion") or item.get("fx") or item.get("scene") or item.get("type") or item.get("clip", "sfx")
            words = str(item.get("text") or item.get("assetId") or "").replace("\n", " / ")
            print(f"{i} {at.get(i, '')} {kind} {words[:60]}")
    return props


def put_props(path: Path, props: dict) -> str:
    """Write build/props.json; the error, or ""."""
    out, temp = path.parent / "build" / "props.json", path.with_name("edit.tmp.json")
    try:
        temp.write_text(json.dumps(props, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(temp, out)
    except OSError as failed:
        temp.unlink(missing_ok=True)
        return str(failed)
    return ""


def undo(path: Path, episode_id: str) -> tuple[int, dict, list[str]]:
    """Back to the newest copy in build/history/, which leaves the history; today's file stays there as undone-….json."""
    raw = path.read_bytes()
    history = path.parent / "build" / "history"
    copies = sorted(history.glob("edit-" + "[0-9]" * 8 + "-" + "[0-9]" * 6 + "-*.json"), key=lambda p: (p.name[:20], p.stat().st_mtime_ns))
    while copies and copies[-1].read_bytes() == raw:  # left by a change that could not be built
        copies.pop().unlink()
    if not copies:
        raise EditError("Không còn bản nào cũ hơn")
    old = copies[-1].read_bytes()
    before, after = (json.loads(data.decode("utf-8-sig")) for data in (raw, old))
    kept = history / f"undone-{time.strftime('%Y%m%d-%H%M%S')}-{file_fingerprint(path)[:6]}.json"
    kept.write_bytes(raw)
    temp = path.with_name("edit.tmp.json")
    temp.write_bytes(old)
    os.replace(temp, path)
    props, error = try_build(episode_id)
    error = error or put_props(path, props)
    if error:
        path.write_bytes(raw)
        kept.unlink()
        raise EditError(f"bản cũ {copies[-1].name} không dựng được: {error}")
    copies[-1].unlink()
    print("\n".join(diff(before, after)))
    print(f"Đã quay lại bản trước và build. Còn {len(copies) - 1} bản cũ hơn. Bản vừa bỏ: build/history/{kept.name}")
    was, now = items(before), items(after)
    return 0, props, [i for i in now if was.get(i) != now[i]]


def apply(path: Path, episode_id: str, change: dict, dry_run: bool) -> tuple[int, dict, list[str]]:
    """(exit code, props when built, ids changed or added)."""
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    before = json.loads(text.removeprefix("\ufeff"))
    after = apply_change(before, change)
    lines = diff(before, after)
    if not lines:
        raise EditError("không có gì đổi")
    print("\n".join(lines))
    old_props, _ = try_build(episode_id)
    temp = path.with_name("edit.tmp.json")
    try:
        temp.write_bytes(dump_like(text, after).encode("utf-8"))
        with ThreadPoolExecutor(2) as pool:
            old_job = pool.submit(last_lint, path, episode_id)
            new_job = pool.submit(lint_edit.lint_edit, temp, episode_id=episode_id)
            old_lint, new_lint = old_job.result(), new_job.result()
        blockers = fresh(old_lint["blockers"], new_lint["blockers"])
        for name, found in (("BLOCKER", blockers), ("WARNING", fresh(old_lint["warnings"], new_lint["warnings"]))):
            for item in found[:SHOWN]:  # one broken segment makes every item on it fail: the first lines name the cause
                print(f"  [{name} mới] {item['code']}: {item['detail']}")
            if len(found) > SHOWN:
                print(f"  … thêm {len(found) - SHOWN} {name}")
        if blockers:
            print("Chưa ghi gì: sửa lỗi chặn mới rồi chạy lại.")
            return 2, {}, []
        if dry_run:
            print("Thử: chưa ghi gì.")
            return 0, {}, []
        history = path.parent / "build" / "history"
        history.mkdir(parents=True, exist_ok=True)
        (history / f"edit-{time.strftime('%Y%m%d-%H%M%S')}-{file_fingerprint(path)[:6]}.json").write_bytes(raw)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    if new_lint["blockers"]:
        lint_edit.save_log(path, new_lint)
        for item in new_lint["blockers"]:
            print(f"  [BLOCKER có sẵn] {item['code']}: {item['detail']}")
        print("Đã ghi edit.json, chưa build vì còn lỗi chặn có sẵn.")
        return 0, {}, []
    props, error = try_build(episode_id)
    error = error or put_props(path, props)
    if error:
        path.write_bytes(raw)
        print(f"Build lỗi, đã trả lại edit.json: {error}")
        return 2, {}, []
    lint_edit.save_log(path, new_lint)
    old, new = items(before), items(after)
    changed = [i for i in new if old.get(i) != new[i]]
    was, now = spans(old_props) if old_props else {}, spans(props)
    for i in changed:
        print(f"{i}: {now[i]}" + (f" (trước {was[i]})" if i in was and was[i] != now[i] else ""))
    total = [clock(p["durationInFrames"], p["fps"]) for p in (old_props, props) if p]
    print(f"Đã ghi và build. Tổng {' → '.join(dict.fromkeys(total))}, cảnh báo {len(new_lint['warnings'])}.")
    return 0, props, changed


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--episode", required=True)
    sub = p.add_subparsers(dest="command", required=True)
    one, two, three = sub.add_parser("show"), sub.add_parser("apply"), sub.add_parser("undo", help="Back to the file before the last change")
    one.add_argument("ids", nargs="*")
    two.add_argument("--dry-run", action="store_true")
    for s in (one, two, three):
        s.add_argument("--sheet", action="store_true", help="Three frames of each item (show: of the ids named)")
        s.add_argument("--at", default="", help="Seconds, e.g. 12.4,15")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    path = ROOT / "episodes" / a.episode / "edit.json"
    try:
        seconds = [float(t) for t in a.at.split(",") if t]
        if a.command == "show":
            props, ids, code = show(path, a.episode, a.ids), a.ids, 0
        elif a.command == "undo":
            code, props, ids = undo(path, a.episode)
        else:
            code, props, ids = apply(path, a.episode, json.loads(sys.stdin.buffer.read().decode("utf-8-sig")), a.dry_run)
    except (EditError, OSError, ValueError) as error:
        print(f"LỖI, chưa ghi gì: {error}")
        return 2
    if (a.sheet or seconds) and props:
        from tools import still_sheet
        try:
            print(still_sheet.make(path.parent, props, still_sheet.moments(props, ids if a.sheet else [], seconds)))
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Không ra được ảnh kiểm: {error}")
            return 1
    return code


if __name__ == "__main__":
    sys.exit(main())

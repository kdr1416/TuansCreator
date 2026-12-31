"""Save files for the page: every save is one step in local/history/ and can be undone; only the files listed here are writable."""

from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path

LOCK = threading.RLock()  # one save at a time inside the page's server
HISTORY = "local/history"
PART = r"\.?[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*"  # no "..", no trailing dot (Windows drops it), no drive, no backslash
WRITABLE = re.compile(rf"""
    brand/(?:settings|spelling)\.json | brand/STYLE\.md | brand/components/edopi-tokens\.css
    | brand/(?:rules|styles)/{PART}\.md | brand/assets/(?:sfx|images)/(?:{PART}/)*{PART}
    | core/profiles/(?:{PART}/)+{PART}\.json | (?:core|\.claude|\.agents|\.codex|\.gemini)/skills/(?:{PART}/)+{PART}
    | local/(?:off|machine)\.json""", re.X)
LOCKED = {"brand/rules/privacy.md"}
ELSEWHERE = "đã đổi ở nơi khác sau khi bạn mở trang. Tải lại trang rồi sửa lại."


class StoreError(Exception):
    """A refusal the person reads on the page."""


def _file(root: Path, path: str) -> Path:
    root = Path(root).resolve()
    if not WRITABLE.fullmatch(path) or path.lower() in LOCKED or not (root / path).resolve().is_relative_to(root):
        raise StoreError(f"Không được sửa {path} từ trang này.")
    return root / path


def _read(file: Path) -> bytes | None:
    return file.read_bytes() if file.is_file() else None


def _sha(data: bytes | None) -> str:
    return hashlib.sha256(data).hexdigest() if data is not None else ""


def sha(root: Path, path: str) -> str:
    """Hash of the file, "" when it does not exist."""
    return _sha(_read(Path(root) / path))


def template(root: Path, path: str) -> bytes | None:
    """The file as it was handed out; None when this copy has no template/ or the file is the person's own."""
    return _read(Path(root) / "template" / path)


def _patient(action) -> None:
    """Windows refuses while a scanner or an editor holds the file: try for a second."""
    for wait in (0.05, 0.1, 0.2, 0.3, 0.4, None):
        try:
            return action()
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def _put(file: Path, data: bytes | None) -> None:
    if data is None:
        return _patient(lambda: file.unlink(missing_ok=True))
    file.parent.mkdir(parents=True, exist_ok=True)
    temp = file.with_name(f"{file.name}.{os.getpid()}.moi")
    try:
        temp.write_bytes(data)
        _patient(lambda: os.replace(temp, file))
    finally:
        with contextlib.suppress(OSError):
            temp.unlink(missing_ok=True)


def _swap(files: dict[Path, bytes | None]) -> None:
    """Every file or none."""
    before, done = {file: _read(file) for file in files}, []
    try:
        for file, data in files.items():
            _put(file, data)
            done.append(file)
    except OSError as error:
        for file in done:
            _put(file, before[file])
        raise StoreError(f"Không ghi được {error.filename and Path(error.filename).name or file.name}: đóng chương trình đang mở file này rồi thử lại.") from error


def _steps(root: Path) -> list[Path]:
    return sorted((p for p in (Path(root) / HISTORY).glob("*.json") if p.stem.isdigit()), key=lambda p: int(p.stem))


def write(root: Path, label: str, files: dict[str, bytes | None]) -> None:
    """Save these files as one step named `label`; None deletes. Files that stay the same are left out."""
    with LOCK:
        new = {path: data for path, data in files.items() if _read(_file(root, path)) != data}
        if not new:
            return
        entry = {"label": label, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "files": {}}
        for path, data in new.items():
            before = _read(Path(root) / path)
            entry["files"][path] = {"before": None if before is None else base64.b64encode(before).decode(), "after": _sha(data)}
        steps = _steps(root)
        step = Path(root) / HISTORY / f"{int(steps[-1].stem) + 1 if steps else 1}.json"
        # the step first: a crash halfway leaves something to undo
        _swap({step: json.dumps(entry, ensure_ascii=False).encode()})
        try:
            _swap({Path(root) / path: data for path, data in new.items()})
        except StoreError:
            step.unlink()
            raise


def last(root: Path) -> str | None:
    """Name of the step undo() would take back."""
    steps = _steps(root)
    return json.loads(steps[-1].read_text(encoding="utf-8"))["label"] if steps else None


def undo(root: Path) -> str:
    """Take back the newest step; returns its name."""
    with LOCK:
        steps = _steps(root)
        if not steps:
            raise StoreError("Không còn việc nào để hoàn tác.")
        entry, files = json.loads(steps[-1].read_text(encoding="utf-8")), {}
        for path, was in entry["files"].items():
            if path == "docs/edit-fields.md":  # version 1.0.1 saved this generated card with the numbers
                continue
            files[_file(root, path)] = before = None if was["before"] is None else base64.b64decode(was["before"])
            if sha(root, path) not in (was["after"], _sha(before)):
                raise StoreError(f"Chưa hoàn tác “{entry['label']}”: {path} {ELSEWHERE}")
        _swap(files)
        steps[-1].unlink()
        return entry["label"]

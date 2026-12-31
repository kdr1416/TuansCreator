"""What the page can ask for: one line per address, each handing over to the part that owns the work."""

from __future__ import annotations

import base64
import binascii
import json
import os
from pathlib import Path

from desk.common import store
from desk.common.store import StoreError
from desk.export import backup, release, videos
from desk.library import items
from desk.onboard import taste
from desk.rules import skills, texts
from desk.settings import values
from tools import machine
from videocreator_harness import settings

FIT = ("lanes", "whisper_model", "device", "compute_type")
# the smallest computer of each level
LEVELS = {fit["tier"]: {key: fit[key] for key in FIT} for ram, vram in ((16, 0), (24, 4), (32, 8))
          for fit in [machine.choose({"ram_gb": ram, "vram_gb": vram, "free_gb": 999})]}


def _styles(root: Path, engine: str | None = None) -> list[dict]:
    """The kinds of video to choose from; with `engine`, only those it draws."""
    return [{key: kind[key] for key in ("id", "name", "about")} for kind in settings.kinds(root) if engine in (None, kind["engine"])]


def _links(root: Path, style: str | None) -> dict[str, str]:
    """{name} in a rule -> the setting that holds the number."""
    return {target.removeprefix("settings:").replace(":--", ".").replace(":", "."): item["id"]
            for group in values.list_settings(root, style) for item in group["items"] for target in item["targets"]}


def _reset(root: Path, body: dict) -> None:
    if body["what"] == "setting":
        return values.reset(root, body.get("style"), [body["id"]])
    {"rule": texts, "skill": skills}[body["what"]].reset(root, body["id"])


def _add(root: Path, body: dict) -> str:
    try:
        data = base64.b64decode(body["data"], validate=True)
    except (binascii.Error, ValueError) as error:
        raise StoreError("File này không đọc được. Chọn lại file.") from error
    return items.add_item(root, body["kind"], body["name"], data, body["meta"])


def _open_folder(root: Path, body: dict) -> None:
    os.startfile(videos.folder(root, body["id"]))


def _machine(root: Path) -> dict:
    now, measured = machine.load(root), machine.measure()
    fit = machine.choose(measured)
    level = next((name for name, one in LEVELS.items() if all(now[key] == one[key] for key in FIT)), "")
    return {"user": now["user"], "backup_dir": now["backup_dir"], "level": level, "levels": list(LEVELS), "fits": fit["tier"],
            "measured": measured, "refuse": fit["refuse"]}


def _set_machine(root: Path, body: dict) -> None:
    user, place = " ".join(str(body["user"]).split())[:60], str(body["backup_dir"]).strip().strip('"')
    if place and not (Path(place).is_absolute() and Path(place).is_dir()):
        raise StoreError(f"Không thấy thư mục {place}. Mở thư mục đó, chép địa chỉ rồi dán vào đây.")
    if (level := body["level"]) and level not in LEVELS:
        raise StoreError("Không có mức máy này.")
    with store.LOCK:
        data = {**machine._saved(root), "user": user, "backup_dir": place, **LEVELS.get(level, {})}
        store.write(root, "Đổi mục Máy này", {machine.FILE: (json.dumps(data, ensure_ascii=False, indent=1) + "\n").encode()})


GET = {
    "videos": lambda root, ask: videos.list_videos(root),
    "review": lambda root, ask: videos.review(root, ask.get("id", "")),
    "settings": lambda root, ask: {"sha": values.sha(root, ask.get("style")), "styles": _styles(root), "groups": values.list_settings(root, ask.get("style"))},
    "rules": lambda root, ask: {"styles": _styles(root), "groups": texts.list_texts(root, ask.get("style")), "links": _links(root, ask.get("style")),
                                "effects": {e["code"]: {"id": e["id"], "rule": e["rule"]} for e in items.list_library(root, ask.get("style"))["effects"]}},
    "skills": lambda root, ask: skills.list_skills(root),
    "library": lambda root, ask: {"styles": _styles(root), "items": items.list_library(root, ask.get("style"))},
    "machine": lambda root, ask: _machine(root),
    "taste": lambda root, ask: {"styles": _styles(root, "remotion"), **taste.questions(root, ask.get("style"))},
}
POST = {
    "settings": lambda root, body: values.set_values(root, body.get("style"), body["changes"], body["sha"]),
    "settings/lower": lambda root, body: values.drop(root, body.get("style"), body["ids"], body["sha"]),
    "text": lambda root, body: texts.save_text(root, body["id"], body["body"], body["sha"]),
    "text/add": lambda root, body: texts.add_text(root, body["title"], body["body"]),
    "text/off": lambda root, body: texts.set_off(root, body["id"], body["off"]),
    "skill": lambda root, body: skills.save_skill(root, body["id"], body["body"], body["sha"]),
    "reset": _reset,
    "undo": lambda root, body: store.undo(root),
    "library/add": _add,
    "library/hide": lambda root, body: items.set_hidden(root, body.get("style"), body["kind"], body["id"], body["hidden"]),
    "export": lambda root, body: release.export(root, body["id"], body["sha"], body["ticks"]),
    "backup": lambda root, body: str(backup.backup(root, body["id"])),
    "open-folder": _open_folder,
    "machine": _set_machine,
    "taste": lambda root, body: taste.save(root, body.get("style"), body["picks"], body["sha"]),
    "taste/skip": lambda root, body: taste.skip(root),
}

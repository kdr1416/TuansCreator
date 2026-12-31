"""Skills: saved in core/skills/, copied to every assistant's folder in the same step.

    python -B -m desk.rules.skills save video-voice --from <file>
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from desk.common import store
from desk.common.store import StoreError
from desk.rules.texts import check_text
from tools import sync_skills

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "core/skills"
# What a person calls each one, in working order; any other goes last under its own heading.
NAMES = {
    "video-episode": "Mở video, báo bước kế tiếp", "video-script": "Viết kịch bản", "video-look": "Chọn hình và hướng hình",
    "video-voice": "Giọng đọc và cắt lời", "video-build": "Dựng hình", "video-build/references/text-emphasis-motion.md": "Dựng hình: chữ nhấn chuyển động",
    "video-review": "Bản nháp và góp ý", "video-release": "Xuất bản cuối", "video-localize": "Bản ngôn ngữ khác",
}


def _path(skill_id: str) -> str:
    """video-voice → its SKILL.md; a file beside it goes by its path."""
    return f"{SOURCE}/{skill_id}" if "/" in skill_id else f"{SOURCE}/{skill_id}/SKILL.md"


def _text(data: bytes) -> str:
    return data.decode("utf-8").replace("\r\n", "\n")


def list_skills(root: Path) -> list[dict]:
    root, items = Path(root), []
    for file in sorted((root / SOURCE).glob("*/**/*.md")):
        path = file.relative_to(root).as_posix()
        skill_id = path[len(SOURCE) + 1:].removesuffix("/SKILL.md")
        body, first = _text(file.read_bytes()), store.template(root, path)
        title, about = (re.search(pattern, body, re.M) for pattern in (r"^# (.+)", r"^description: (.+)"))
        items.append({"id": skill_id, "title": NAMES.get(skill_id) or (title[1] if title else skill_id), "about": about[1] if about else "", "body": body,
                      "changed": first is not None and _text(first) != body, "sha": store.sha(root, path)})
    order = [*NAMES]
    return sorted(items, key=lambda item: order.index(item["id"]) if item["id"] in NAMES else len(order))


def save_skill(root: Path, skill_id: str, body: str, sha: str | None) -> None:
    """sha None: the assistant saves over what is there."""
    _write(root, skill_id, body, sha, f"Sửa skill: {skill_id}")


def _write(root: Path, skill_id: str, body: str, sha: str | None, label: str) -> None:
    with store.LOCK:
        root, path = Path(root), _path(skill_id)
        if skill_id not in [item["id"] for item in list_skills(root)]:
            raise StoreError(f"Không có skill tên {skill_id}.")
        if sha is not None and sha != store.sha(root, path):
            raise StoreError(f"Skill này {store.ELSEWHERE}")
        raw = (root / path).read_bytes()
        body = body.replace("\r\n", "\n")
        files = {path: body.replace("\n", "\r\n" if b"\r\n" in raw else "\n").encode("utf-8")}
        if path.endswith("/SKILL.md"):
            if not re.match(rf"---\nname: {re.escape(skill_id)}\n(?:.*\n)*?description: \S.*\n(?:.*\n)*?---\n", body):
                raise StoreError(f"Giữ nguyên phần đầu giữa hai dòng ---: phải có “name: {skill_id}” và “description: …”, thiếu là trợ lý không thấy skill.")
            for target in sync_skills.TARGETS:
                files[f"{target.relative_to(sync_skills.ROOT).as_posix()}/{skill_id}/SKILL.md"] = sync_skills.render(skill_id, target, body).encode("utf-8")
        check_text(root, path, body, _text(raw))
        store.write(root, label, files)


def reset(root: Path, skill_id: str) -> None:
    first = store.template(root, _path(skill_id))
    if first is None:
        raise StoreError("Skill này không có bản mẫu để trả về.")
    _write(root, skill_id, _text(first), None, f"Về bản mẫu: {skill_id}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("save",))
    parser.add_argument("name")
    parser.add_argument("--from", dest="source", type=Path, required=True, help="the new text of the whole file")
    parser.add_argument("--root", type=Path, default=ROOT)
    a = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        save_skill(a.root, a.name, a.source.read_text(encoding="utf-8-sig"), None)
        print(f"Đã lưu và chép cho trợ lý: {a.name}")
        return 0
    except (StoreError, OSError) as error:
        print(error)
        return 2


if __name__ == "__main__":
    sys.exit(main())

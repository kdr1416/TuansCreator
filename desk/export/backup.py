"""Copy a video's sources, voice, pictures, decisions, log and final to the shared folder."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from desk.common.store import StoreError
from desk.export import videos
from tools import machine

# all a rebuild needs: drawings and scenes live in review/; build/ and the drafts can be made again
KEEP = ("source", "voice", "review", "edit.json", "decisions.md", "episode.json", "AGENTS.md", "release.jsonl", videos.FINAL)


def backup(root: Path, episode_id: str) -> Path:
    here, own = videos.folder(root, episode_id), machine.load(Path(root))
    if not own["backup_dir"]:
        raise StoreError("Chọn thư mục sao lưu ở mục Máy này trước.")
    if not Path(own["backup_dir"]).is_dir():
        raise StoreError(f"Không thấy thư mục {own['backup_dir']}. Cắm ổ hoặc nối mạng rồi thử lại.")
    place = videos.backup_place(root, episode_id)
    if not place:
        raise StoreError("Điền tên của bạn ở mục Máy này trước.")
    try:
        for name in KEEP:
            files = [here / name] if (here / name).is_file() else (here / name).rglob("*")
            for file in files:
                target = place / file.relative_to(here)
                if not file.is_file() or target.is_file() and videos._same_file(file, target):
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                part = target.with_name(target.name + ".part")
                shutil.copy2(file, part)
                os.replace(part, target)
    except OSError as error:
        raise StoreError("Chép dở thì hỏng. Xem ổ sao lưu còn chỗ không rồi bấm lại, máy sẽ chép tiếp.") from error
    return place

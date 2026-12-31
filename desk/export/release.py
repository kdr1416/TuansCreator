"""Export: the bytes the person watched become the final video, with a line in the log."""

from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path

from desk.common import store
from desk.common.store import StoreError
from desk.export import videos
from tools import machine

TICKS = ("medical", "rights", "consent", "privacy", "watched")


def export(root: Path, episode_id: str, sha: str, ticks: list[str]) -> dict:
    with store.LOCK:
        here = videos.folder(root, episode_id)
        if set(ticks) != set(TICKS):
            raise StoreError("Tích đủ 5 ô rồi mới xuất được.")
        who = str(machine.load(Path(root))["user"]).strip()
        if not who:
            raise StoreError("Điền tên của bạn ở mục Máy này trước khi xuất.")
        draft, final = here / videos.DRAFT, here / videos.FINAL
        if draft.is_file() and videos.digest(draft) != sha:
            raise StoreError("Bản nháp đã được dựng lại sau khi bạn xem. Hãy xem lại bản nháp mới.")
        if problems := videos.review(root, episode_id)["problems"]:
            raise StoreError("\n".join(problems))
        copy = final.with_name("final.part.mp4")
        try:
            shutil.copyfile(draft, copy)
            if videos.digest(copy) != sha:
                raise StoreError("Bản nháp vừa đổi trong lúc chép. Hãy xem lại bản nháp mới.")
            if final.is_file() and videos.digest(final) != sha:
                stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(final.stat().st_mtime))
                (here / "build/history").mkdir(parents=True, exist_ok=True)
                shutil.copy2(final, here / "build/history" / f"final-{stamp}.mp4")
            store._patient(lambda: os.replace(copy, final))
            line = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "who": who, "file": videos.FINAL, "sha256": sha, "ticks": list(TICKS)}
            with (here / "release.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps(line, ensure_ascii=False) + "\n")
        except OSError as error:
            raise StoreError("Không ghi được bản cuối. Đóng trình xem video, xem ổ đĩa còn chỗ không, rồi bấm lại.") from error
        finally:
            copy.unlink(missing_ok=True)
        return line

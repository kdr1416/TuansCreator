"""First-visit page: eight A/B questions, each worth one setting. Unanswered ones stay as they are."""

from __future__ import annotations

import json
from pathlib import Path

from desk.common.store import StoreError
from desk.settings import values

PAIRS = json.loads(Path(__file__).with_name("taste.json").read_text(encoding="utf-8"))
CLIPS = "desk/onboard/previews"
ASKED = "local/taste-asked"  # beside the history, not in it: Hoàn tác takes back the answers, not the visit


def questions(root: Path, style: str | None) -> dict:
    def side(pair: dict, n: int) -> dict:
        clip = f"{CLIPS}/{pair['id']}-{'ab'[n]}.mp4"
        return {"name": pair["names"][n], "file": clip if (Path(root) / clip).is_file() else ""}

    return {"asked": (Path(root) / ASKED).exists(), "sha": values.sha(root, style),
            "pairs": [{"id": pair["id"], "question": pair["question"], "a": side(pair, 0), "b": side(pair, 1)} for pair in PAIRS]}


def skip(root: Path) -> None:
    file = Path(root) / ASKED
    file.parent.mkdir(parents=True, exist_ok=True)
    file.touch()


def save(root: Path, style: str | None, picks: dict[str, str], seen: str) -> None:
    """{question id: "a" | "b"}, saved as one step to undo."""
    known = {pair["id"]: pair for pair in PAIRS}
    if any(name not in known or side not in ("a", "b") for name, side in picks.items()):
        raise StoreError("Lựa chọn này không có. Tải lại trang rồi chọn lại.")
    values.set_values(root, style, {known[name]["setting"]: {"value": known[name][side]} for name, side in picks.items()}, seen)
    skip(root)

"""Count flashes in a video the way WCAG 2.3.1 describes them (an approximation, not a certified analyser).

shortcut: brightness only, saturated red flashes are not counted; add a red pass if a style ever strobes red.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

COLS, ROWS, FPS = 18, 32, 30
CHANGE, DARK, AREA = 0.10, 0.80, 0.25  # of full brightness; the darker side; share of the picture
RIPPLE = 3  # frames within which cells count as changing together


def _brightness(video: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(video), "-map", "0:v:0", "-vf",
                          f"fps={FPS},scale={COLS}:{ROWS}:flags=area,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return (np.frombuffer(raw, np.uint8).reshape(-1, COLS * ROWS) / 255) ** 2.2


def _changes(light: np.ndarray) -> list[tuple[int, int]]:
    """(frame, +1 or -1) each time a quarter of the picture turned brighter or darker, directions alternating."""
    low, high = light[0].copy(), light[0].copy()  # extremes since the cell's last change
    last = np.zeros(light.shape[1], np.int8)
    seen = {1: np.full(light.shape[1], -99), -1: np.full(light.shape[1], -99)}
    found: list[tuple[int, int]] = []
    for frame, now in enumerate(light):
        np.minimum(low, now, out=low)
        np.maximum(high, now, out=high)
        moved = {1: (now - low >= CHANGE) & (low < DARK) & (last != 1), -1: (high - now >= CHANGE) & (now < DARK) & (last != -1)}
        for way, cells in moved.items():
            last[cells], seen[way][cells] = way, frame
            low[cells] = high[cells] = now[cells]
            if cells.any() and (frame - seen[way] < RIPPLE).mean() >= AREA and (not found or found[-1][1] != way):
                found.append((frame, way))
    return found


def worst_second(video: Path) -> tuple[int, float]:
    """Most flashes in any one second, and the second it starts at. A flash is one change and its opposite."""
    frames = [frame for frame, _ in _changes(_brightness(video))]
    count, start = max(((sum(first <= f < first + FPS for f in frames) // 2, -first) for first in frames), default=(0, 0))
    return count, -start / FPS

"""Lints that listen to and look at the source files of a footage-edit episode (called by lint_edit; warnings only).

SOURCE_CUT    the source clip already has a shot change close to an edit cut: two cuts in a row on screen.
INBOX_UNUSED  a file waits in voice/inbox but assets.csv never mentions it.
VOICE_LEVEL   the AI narrator and the footage voice sit too far apart in loudness.
"""

from __future__ import annotations

import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Iterator

W, H = 54, 96
JUMP = 12.0  # mean grey difference (0-255) between two frames that reads as a cut
DEFAULTS = {"double_cut_sec": 1.0, "voice_level_max_lu": 2.5}
AUDIO = (".wav", ".mp3", ".m4a", ".flac")


def grey_frames(media: Path, start: float = 0.0, length: float | None = None, fps: int = 30) -> Iterator[Any]:
    """Frames of `media` (or of one range) as small grey float arrays, streamed."""
    import numpy as np

    span = ["-ss", f"{start:.3f}"] + (["-t", f"{length:.3f}"] if length else [])
    proc = subprocess.Popen(["ffmpeg", "-v", "error", *span, "-i", str(media), "-an", "-vf", f"fps={fps},scale={W}:{H}:flags=area",
                             "-pix_fmt", "gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    try:
        while len(raw := proc.stdout.read(W * H)) == W * H:
            yield np.frombuffer(raw, np.uint8).reshape(H, W).astype(np.float32)
    finally:
        proc.stdout.close()
        proc.wait()


def cuts_in(frames: Iterator[Any], fps: int = 30) -> list[float]:
    """Seconds where the picture changes at once; a burst of jumps (flash, whip) counts once."""
    import numpy as np

    out: list[float] = []
    prev = None
    last = -99
    for i, frame in enumerate(frames):
        if prev is not None and float(np.abs(frame - prev).mean()) > JUMP:
            if i - last > 6:
                out.append(round(i / fps, 3))
            last = i
        prev = frame
    return out


def lufs(parts: list[tuple[Path, float, float]]) -> float | None:
    """Integrated loudness of (file, start, end) ranges played back to back."""
    if not parts:
        return None
    args, graph = [], ""
    for i, (path, start, end) in enumerate(parts):
        args += ["-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", str(path)]
        graph += f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo[a{i}];"
    graph += "".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1,ebur128[o]"
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-filter_complex", graph, "-map", "[o]", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    return float(found[-1]) if found else None


def picture(seg: dict) -> tuple[str, float, float]:
    """(clip, start, length) of what a segment shows."""
    pic = seg.get("picture")
    clip, start = (pic["clip"], pic["in"]) if pic else (seg["clip"], seg["in"])
    return clip, start, seg["out"] - seg["in"]


def near_cuts(segments: list[dict], cuts_of: Callable[[str, float, float], list[float]], gap: float,
              covered: list[tuple[float, float]] = ()) -> list[tuple[str, float, float, float]]:
    """(segment id, second in the source, second on the timeline, distance) of source cuts within `gap` of an edit cut.

    `cuts_of(clip, start, length)` gives the cuts of a source range, in source seconds."""
    out, t0 = [], 0.0
    for seg in segments:
        clip, start, length = picture(seg)
        for cut in cuts_of(clip, start, length):
            at = cut - start
            distance = min(at, length - at)
            # under one frame from the edge = the edit cut itself
            if 0.034 < distance < gap and not any(a - 0.034 <= t0 + at <= b + 0.034 for a, b in covered):
                out.append((seg["id"], cut, round(t0 + at, 2), round(distance, 2)))
        t0 += length
    return out


def check_media(root: Path, edit: dict, played: Callable[[str], str | None], covered: list[tuple[float, float]],
                cfg: dict, warn: Callable[..., None]) -> None:
    cfg = {**DEFAULTS, **cfg}

    def path_of(clip: str) -> Path | None:
        rel = played(clip)
        return root / rel if rel and (root / rel).is_file() else None

    def cuts_of(clip: str, start: float, length: float) -> list[float]:
        path = path_of(clip)
        if not path or path.suffix.lower() in AUDIO:
            return []
        return [round(start + at, 3) for at in cuts_in(grey_frames(path, start, length))]

    if edit.get("aroll") != "audio":
        ranges = list({picture(seg) for seg in edit["segments"]})
        with ThreadPoolExecutor(6) as pool:
            cuts = dict(zip(ranges, pool.map(lambda r: cuts_of(*r), ranges)))
        for sid, cut, at, distance in near_cuts(edit["segments"], lambda *r: cuts[r], float(cfg["double_cut_sec"]), covered):
            warn("SOURCE_CUT", f"segment {sid}: the source already cuts at {cut:.2f}s ({at:.2f}s on the timeline), {distance:.2f}s "
                               "from an edit cut: two cuts in a row. Move the picture range or cover it.")

    inbox = root / "voice" / "inbox"
    if inbox.is_dir():
        assets = root / "source" / "assets.csv"
        known = assets.read_text(encoding="utf-8-sig") if assets.is_file() else ""
        for item in sorted(inbox.iterdir()):
            if item.suffix.lower() in AUDIO and item.name not in known:
                warn("INBOX_UNUSED", f"voice/inbox/{item.name} is not in assets.csv: cut it in, or note there why it is not used.")

    groups: dict[bool, list] = {True: [], False: []}
    for seg in edit["segments"]:
        if path := path_of(seg["clip"]):
            groups[path.suffix.lower() in AUDIO].append((path, seg["in"], seg["out"]))
    if groups[True] and groups[False]:
        narrator, footage = lufs(groups[True]), lufs(groups[False])
        if narrator is not None and footage is not None and abs(narrator - footage) > float(cfg["voice_level_max_lu"]):
            warn("VOICE_LEVEL", f"narrator {narrator:.1f} LUFS, footage voice {footage:.1f} LUFS: "
                                f"{'raise' if narrator < footage else 'lower'} the narrator by {abs(narrator - footage):.1f} dB.")

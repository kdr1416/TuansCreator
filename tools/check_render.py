#!/usr/bin/env python3
"""Compare a rendered footage-edit MP4 with the episode's own sources, frame by frame.

    python -B -m tools.check_render --episode <id> [--video output/draft-g4.mp4] [--sheet]

Blocks:  WRONG_MEDIA (footage or B-roll is not the clip props.json names), FRAME_COUNT.
Warns:   WRONG_FRAME (right clip, shifted), DARK_FRAME, DOUBLE_CUT (two picture changes within 1 s),
         VOICE_LEVEL (narrator against footage voice, on the finished sound).
Every number goes to build/log/check-render.json. --sheet writes review/contact-<video>.jpg with the time on each frame.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from tools.lint_media import AUDIO, DEFAULTS, JUMP, lufs
from videocreator_harness import settings
from videocreator_harness.profile import load_profile_rules, load_style_rules, merge_levels, read_style

ROOT = Path(__file__).resolve().parents[1]
W, H, PAD = 108, 192, 4
TILE = (216, 384)  # one frame of a contact sheet
SAME, OTHER = 0.9, 0.6  # correlation: the same frame / not this clip at all
DARK = 20.0
BELOW_TEXT, DRAWING = slice(80, 185), slice(40, 140)  # rows free of accents on footage / of captions on B-roll


def load(props: Path) -> dict:
    return json.loads(props.read_text(encoding="utf-8"))


def decode(video: Path, first: int, count: int, fps: int, zoom: float = 1.0, origin: str = "50% 50%") -> np.ndarray:
    ox, oy = (float(v.strip("%")) / 100 for v in origin.split())
    crop = f"crop=iw/{zoom}:ih/{zoom}:(iw-iw/{zoom})*{ox}:(ih-ih/{zoom})*{oy}," if zoom != 1 else ""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, first - .5) / fps:.5f}", "-i", str(video), "-frames:v", str(count), "-an",
                          "-vf", f"fps={fps}:round=down,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{crop}scale={W}:{H}",
                          "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


def corr(x: np.ndarray, y: np.ndarray) -> float:
    x, y = x.astype(np.float32), y.astype(np.float32)
    x, y = x - x.mean(), y - y.mean()
    return float((x * y).sum() / (np.sqrt((x * x).sum() * (y * y).sum()) + 1e-6))


def items_of(props: dict) -> tuple[list[dict], list[str]]:
    """What must be on screen: footage and B-roll with its first source frame; and the ids that cannot be compared."""
    items, skipped = [], []
    for seg in [] if props.get("aroll") == "audio" else props["segments"]:
        pic = seg.get("picture") or seg
        if pic["src"].endswith(AUDIO):
            continue
        items.append({"id": seg["id"], "src": pic["src"], "from": pic["sourceStartFrame"], "at": seg["startFrame"], "n": seg["durationFrames"],
                      "zoom": pic.get("zoom") or 1, "origin": pic.get("zoomOrigin") or "50% 50%", "footage": True})
    for ov in props["overlays"]:
        if ov["type"] != "broll":
            continue
        if ov.get("box") or ov.get("fill") or not ov["src"].endswith(".mp4"):  # a card, a blurred band or a still
            skipped.append(ov["id"])
            continue
        items.append({"id": ov["id"], "src": ov["src"], "from": ov.get("startFrom") or 0, "at": ov["startFrame"], "n": ov["durationFrames"],
                      "zoom": ov.get("zoom") or 1, "origin": "50% 50%", "footage": False})
    return items, skipped


def spans_mask(overlays: list[dict], kind: str, total: int) -> np.ndarray:
    mask = np.zeros(total, bool)
    for ov in overlays:
        if ov["type"] == kind:
            mask[ov["startFrame"]:ov["startFrame"] + ov["durationFrames"]] = True
    return mask


def compare(item: dict, video: np.ndarray, source: np.ndarray, lead: int, skip: np.ndarray) -> dict | None:
    """Correlation of each visible frame with its source frame (and the best offset within ±PAD)."""
    rows = BELOW_TEXT if item["footage"] else DRAWING
    exact, offsets, frames = [], [], []
    for i in range(item["n"]):
        f, k = item["at"] + i, lead + i
        if f >= len(video) or skip[f] or k >= len(source):
            continue
        near = {q - k: corr(video[f][rows], source[q][rows]) for q in range(max(0, k - PAD), min(len(source), k + PAD + 1))}
        exact.append(near[0])
        offsets.append(max(near, key=lambda d: (near[d] > near[0] + 0.002, near[d])))  # a still picture stays at offset 0
        frames.append(f)
    if not frames:
        return None
    low = [f for f, c in zip(frames, exact) if c < SAME]
    return {"id": item["id"], "frames": len(frames), "median": round(float(np.median(exact)), 3), "min": round(min(exact), 3),
            "offset": int(np.median(offsets)), "low": low}


def picture_changes(video: np.ndarray, ignore: np.ndarray) -> list[int]:
    diff = [float(np.abs(video[i].astype(np.float32) - video[i - 1]).mean()) for i in range(1, len(video))]
    out: list[int] = []
    last = -99
    for i in (i + 1 for i, d in enumerate(diff) if d > JUMP and not ignore[i + 1]):
        if i - last > 6:  # a flash or whip is one change
            out.append(i)
        last = i
    return out


def clock(frame: int, fps: int) -> str:
    return f"{int(frame / fps // 60)}:{frame / fps % 60:05.2f}"


def voice_rules(episode: Path) -> tuple[float, str, list[tuple[str, str]]]:
    """(LU allowed between narrator and footage voice, level of VOICE_LEVEL, blockers) for this episode's style."""
    rules, _ = load_profile_rules(ROOT, "footage-edit")
    style, _ = read_style(episode / "episode.json")
    style_rules = load_style_rules(ROOT, style, "footage-edit")[0] if style else {}
    try:
        cfg = settings.lint_thresholds(ROOT, style, "footage-edit")
    except ValueError as error:
        return DEFAULTS["voice_level_max_lu"], "warn", [("PROFILE_RULES_INVALID", str(error))]
    return {**DEFAULTS, **cfg}["voice_level_max_lu"], merge_levels(rules, style_rules).get("VOICE_LEVEL", "warn"), []


def check(episode: Path, props: dict, video_path: Path) -> dict:
    fps, total = props["fps"], props["durationInFrames"]
    blockers, warnings = [], []
    video = decode(video_path, 0, total + 30, fps)
    if len(video) != total:
        blockers.append(("FRAME_COUNT", f"{len(video)} frames, the timeline has {total}"))
    size = max(total, len(video))
    fx, covered = spans_mask(props["overlays"], "fx", size), spans_mask(props["overlays"], "broll", size)
    items, skipped = items_of(props)

    def run(item: dict) -> dict | None:
        first = max(0, item["from"] - PAD)
        source = decode(episode / props["media"][item["src"]], first, item["n"] + 2 * PAD, fps, item["zoom"], item["origin"])
        return compare(item, video, source, item["from"] - first, covered if item["footage"] else np.zeros(size, bool))

    with ThreadPoolExecutor(4) as pool:
        results = [r for r in pool.map(run, items) if r]
    for r in results:
        where = f"{r['id']} from {clock(r['low'][0], fps)}" if r["low"] else r["id"]
        visible_low = [f for f in r["low"] if not fx[f]]
        if r["median"] < OTHER:
            blockers.append(("WRONG_MEDIA", f"{where}: does not look like its source (correlation {r['median']})"))
        elif abs(r["offset"]) > 1:  # one frame is resampling, nobody sees it
            warnings.append(("WRONG_FRAME", f"{r['id']}: {r['offset']:+d} frames off its source"))
        elif len(visible_low) > r["frames"] / 2:
            warnings.append(("WRONG_FRAME", f"{where}: {len(visible_low)}/{r['frames']} frames differ from the source"))
    dark = [int(i) for i in np.where(video.mean((1, 2)) < DARK)[0]]
    if dark:
        warnings.append(("DARK_FRAME", f"{len(dark)} dark frames, first at {clock(dark[0], fps)}"))
    changes = picture_changes(video, fx)
    for a, b in zip(changes, changes[1:]):
        if b - a < DEFAULTS["double_cut_sec"] * fps:
            warnings.append(("DOUBLE_CUT", f"two picture changes {(b - a) / fps:.2f}s apart at {clock(a, fps)}"))
    voices = [[(video_path, s["startFrame"] / fps, (s["startFrame"] + s["durationFrames"]) / fps) for s in props["segments"] if bool(s.get("voice")) is v]
              for v in (True, False)]
    levels = [lufs(v) for v in voices]
    limit, how, issues = voice_rules(episode)
    blockers += issues
    if None not in levels and abs(levels[0] - levels[1]) > limit and how != "off":
        (blockers if how == "block" else warnings).append(("VOICE_LEVEL", f"narrator {levels[0]:.1f} LUFS, footage voice {levels[1]:.1f} LUFS"))
    return {"video": str(video_path), "frames": len(video), "blockers": blockers, "warnings": warnings, "compared": results,
            "not_compared": skipped, "changes": changes, "voice_lufs": levels}


def board(pictures: Iterable, labels: list[str], out: Path, cols: int = 6) -> Path:
    """Small frames in a grid, labels drawn by PIL (ffmpeg drawtext crashes on this machine)."""
    from PIL import Image, ImageDraw

    w, h = TILE
    page = Image.new("RGB", (min(cols, len(labels)) * w, -(-len(labels) // cols) * h))
    for i, (label, picture) in enumerate(zip(labels, pictures)):
        ImageDraw.Draw(picture).text((6, 6), label, fill="yellow", stroke_width=2, stroke_fill="black", font_size=22)
        page.paste(picture, (i % cols * w, i // cols * h))
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out, quality=88)
    return out


def sheet(video: Path, seconds: list[float], out: Path, cols: int = 6) -> Path:
    """One small frame per second listed, with its time."""
    from PIL import Image

    w, h = TILE

    def grab(t: float) -> Image.Image:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={w}:{h}",
                              "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        return Image.frombytes("RGB", (w, h), raw)

    with ThreadPoolExecutor(6) as pool:
        return board(pool.map(grab, seconds), [f"{int(t // 60)}:{t % 60:04.1f}" for t in seconds], out, cols)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--episode", required=True)
    p.add_argument("--video", default="output/draft-g4.mp4", help="Relative to the episode folder")
    p.add_argument("--sheet", action="store_true", help="Also write a contact sheet: the middle of every segment and B-roll")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    episode = ROOT / "episodes" / a.episode
    props = load(episode / "build" / "props.json")
    result = check(episode, props, episode / a.video)
    log = episode / "build" / "log" / "check-render.json"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    for level, found in (("BLOCKER", result["blockers"]), ("WARNING", result["warnings"])):
        for code, detail in found[:6]:
            print(f"  [{level}] {code}: {detail}")
        if len(found) > 6:
            print(f"  … {len(found) - 6} more")
    print(f"check_render: {'BLOCKED' if result['blockers'] else 'ok'}, {result['frames']} frames, {len(result['compared'])} clips compared"
          + (f", look at {', '.join(result['not_compared'])} yourself" if result["not_compared"] else "") + f" ({log.name})")
    if a.sheet:
        fps = props["fps"]
        middles = sorted({(i["startFrame"] + i["durationFrames"] // 2) / fps for i in props["segments"] + [o for o in props["overlays"] if o["type"] == "broll"]})
        print(sheet(episode / a.video, middles, episode / "review" / f"contact-{Path(a.video).stem}.jpg"))
    return 1 if result["blockers"] else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Build Remotion props (build/props.json) from edit.json + transcript.json (footage-edit profile).

    python -B -m tools.build_edit --episode <id> [--force]

Runs tools.lint_edit first and stops on blockers (unless --force). Seconds are converted to
output frames once, from cumulative boundaries, so segment lengths never drift.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from tools.lint_edit import lint_edit

ROOT = Path(__file__).resolve().parents[1]
VIDEO = (".mp4", ".mov", ".webm", ".m4v")
AUDIO = (".mp3", ".wav", ".m4a", ".aac")
IMAGE = (".webp", ".png", ".jpg", ".jpeg", ".svg")
CAPTION_MAX_CHARS = 56   # ~2 lines of the Kit caption bar (44px Barlow Bold, 864px)
CAPTION_MIN_CHARS = 18   # do not close a caption on punctuation before this
CAPTION_PAUSE_SEC = 0.35


def find_media(episode: Path, asset_id: str, overrides: dict, kinds: tuple[str, ...]) -> str:
    """Return the media path relative to the episode folder for an asset ID."""
    if asset_id in overrides:
        rel = str(overrides[asset_id]).replace("\\", "/")
        if not (episode / rel).is_file():
            raise FileNotFoundError(f"media override for {asset_id} not found: {rel}")
        return rel
    folder = episode / "source/media/approved-candidates"
    for ext in kinds:
        if (folder / f"{asset_id}{ext}").is_file():
            return f"source/media/approved-candidates/{asset_id}{ext}"
    raise FileNotFoundError(f"no media for {asset_id} in {folder.relative_to(ROOT)} ({', '.join(kinds)})")


def chunk_captions(words: list[dict], max_chars: int = CAPTION_MAX_CHARS) -> list[list[dict]]:
    """Group words into caption cards: break on long pauses, length, or sentence punctuation."""
    chunks, current = [], []
    for i, w in enumerate(words):
        if current:
            text = " ".join(x["word"].strip() for x in current + [w])
            pause = w["start"] - current[-1]["end"]
            if len(text) > max_chars or pause > CAPTION_PAUSE_SEC:
                chunks.append(current)
                current = []
        current.append(w)
        joined = " ".join(x["word"].strip() for x in current)
        if re.search(r"[.!?;:]$", w["word"].strip()) and len(joined) >= CAPTION_MIN_CHARS:
            chunks.append(current)
            current = []
    if current:
        chunks.append(current)
    return chunks


# Hand-written caption cards (edit.json segment "captions"): clean wording and line breaks, *stars* mark the
# words drawn in red. Every word must be a spoken word, in order; only fillers and stutter repeats may be left out.
CAPTION_FILLERS = {"á", "à", "ạ", "ờ", "ừ", "ừm", "dạ"}
_PUNCT = re.compile(r"[^\w]+", re.UNICODE)


def _norm(word: str) -> str:
    return _PUNCT.sub("", word).lower()


def align_cards(cards: list[str], words: list[dict], seg_id: str) -> list[tuple[str, list | None, dict]]:
    """Match each card's words to the transcript; return (text, spans, first word) per card."""
    out, i = [], 0

    def skippable(k: int) -> bool:
        w = _norm(words[k]["word"])
        return w in CAPTION_FILLERS or (k > 0 and w == _norm(words[k - 1]["word"]))

    for card in cards:
        plain = card.replace("*", "")
        first = None
        for token in filter(None, (_norm(t) for t in plain.split())):
            while i < len(words) and _norm(words[i]["word"]) != token:
                if not skippable(i):
                    raise ValueError(f"{seg_id}: caption '{plain}' does not match speech at "
                                     f"'{words[i]['word'].strip()}' (expected '{token}')")
                i += 1
            if i == len(words):
                raise ValueError(f"{seg_id}: caption word '{token}' is not in the speech")
            first = first or words[i]
            i += 1
        if first is None:
            raise ValueError(f"{seg_id}: empty caption card")
        parts = [(t, n % 2 == 1) for n, t in enumerate(card.split("*")) if t]
        out.append((plain, [[t, hot] for t, hot in parts] if len(parts) > 1 or parts[0][1] else None, first))
    for k in range(i, len(words)):
        if not skippable(k):
            raise ValueError(f"{seg_id}: spoken word '{words[k]['word'].strip()}' missing from the captions")
    return out


CUT_FX = ("punch", "whip", "flash")  # Owner 27/11: zoomcut/blur/wipe demoed and rejected
BROLL_ENTER = ("iris", "push", "pop", "split")  # Owner 27/11: card, kenburns, exit iris demoed and rejected
ACCENT_MOTION = ("slam", "pop", "mask", "marker", "underline", "stack")
ANNOTATION_SHAPES = ("circle", "arrow")


def _fx(value: str, allowed: tuple[str, ...], where: str) -> str:
    if value not in allowed:
        raise ValueError(f"{where}: unknown effect '{value}' (allowed: {', '.join(allowed)})")
    return value


def frame_size(episode: Path) -> tuple[int, int]:
    """Output size from episode.json "frame" (an approved override, e.g. 16:9); default is the brand 9:16."""
    meta = episode / "episode.json"
    frame = json.loads(meta.read_text(encoding="utf-8-sig")).get("frame") if meta.is_file() else None
    if not frame:
        return 1080, 1920
    width, height = int(frame["width"]), int(frame["height"])
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValueError(f"episode.json frame {width}x{height}: need positive even numbers")
    return width, height


def build_props(episode_id: str) -> dict[str, Any]:
    episode = ROOT / "episodes" / episode_id
    edit = json.loads((episode / "edit.json").read_text(encoding="utf-8-sig"))
    transcript = json.loads((episode / edit["transcript"]).read_text(encoding="utf-8-sig"))
    fps = int(edit.get("fps", 30))
    width, height = frame_size(episode)
    overrides = edit.get("media", {})
    frame = lambda seconds: int(round(seconds * fps))  # noqa: E731
    media: dict[str, str] = {}  # public path (media/<asset><ext>) -> path relative to the episode folder

    def add_media(asset_id: str, kinds: tuple[str, ...]) -> str:
        rel = find_media(episode, asset_id, overrides, kinds)
        public = f"media/{asset_id}{Path(rel).suffix.lower()}"
        media[public] = rel
        return public

    segments, captions, starts = [], [], {}
    t_out = 0.0
    for seg in edit["segments"]:
        t_in, t_end = float(seg["in"]), float(seg["out"])
        start, end = frame(t_out), frame(t_out + t_end - t_in)
        source_start = frame(t_in)
        starts[seg["id"]] = (t_out, start, end)
        segments.append({
            "id": seg["id"], "clip": seg["clip"],
            "src": add_media(seg["clip"], VIDEO),
            "startFrame": start, "durationFrames": end - start,
            "sourceStartFrame": source_start, "sourceEndFrame": source_start + (end - start),
            "zoom": float(seg.get("zoom", 1.0)),
        })
        if fx := seg.get("transIn"):  # opt-in cut effect into this segment (Transitions.tsx)
            segments[-1]["transIn"] = _fx(fx, CUT_FX, seg["id"])
        words = [w for w in transcript["clips"][seg["clip"]]["words"]
                 if w["start"] >= t_in - 0.04 and w["end"] <= t_end + 0.04]
        claim = (seg.get("claimIds") or ["NO-CLAIM"])[0]
        if seg.get("captions"):
            cards = align_cards(seg["captions"], words, seg["id"])
        else:
            cards = [(" ".join(w["word"].strip() for w in c), None, c[0]) for c in chunk_captions(words)]
        for i, (text, spans, first) in enumerate(cards):
            c_start = start if i == 0 else frame(t_out + first["start"] - t_in)
            c_end = end - 1 if i == len(cards) - 1 else frame(t_out + cards[i + 1][2]["start"] - t_in) - 1
            caption = {"text": text, "startFrame": c_start, "endFrame": max(c_start, c_end),
                       "claimId": claim, "voiceCueId": f"{seg['id']}_C{i + 1}"}
            if spans:
                caption["spans"] = spans  # [[text, red?], ...] for the footage-edit caption (Episode.tsx)
            captions.append(caption)
        t_out += t_end - t_in

    overlays = []
    for ov in edit.get("overlays", []):
        seg_t, seg_start, _ = starts[ov["segment"]]
        start = frame(seg_t + float(ov["start"]))
        item = {"id": ov["id"], "type": ov["type"], "startFrame": start,
                "durationFrames": frame(seg_t + float(ov["end"])) - start}
        if ov.get("text"):
            item["text"] = ov["text"]
        for key in ("lead", "note", "variant"):  # text accent tiers (Overlays.tsx); note = attribution line
            if ov.get(key):
                item[key] = ov[key]
        if ov.get("motion"):  # opt-in accent motion (Overlays.tsx)
            item["motion"] = _fx(ov["motion"], ACCENT_MOTION, ov["id"])
            # Owner 27/11: stack fits a short punchy phrase ("Mắt bụp"), not a number/duration ("Khoảng 6 tháng")
            plain = str(ov.get("text", "")).replace("*", "").split()
            if item["motion"] == "stack" and (len(plain) > 3 or any(ch.isdigit() for ch in "".join(plain))):
                raise ValueError(f"{ov['id']}: stack needs a short phrase (<= 3 words, no numbers)")
        if ov.get("assetId"):
            kinds = VIDEO + IMAGE if ov["type"] == "broll" else IMAGE
            item["src"] = add_media(ov["assetId"], kinds)
        if ov["type"] == "broll":
            item["zoom"] = float(ov.get("zoom", 1.0))
            for key in ("fadeIn", "fadeOut"):  # opt-in dissolve with the footage (Overlays.tsx)
                if ov.get(key):
                    item[key] = True
            if ov.get("tone") is not None:  # opt-in brightness (Overlays.tsx): tame bright B-roll against the footage
                tone = float(ov["tone"])
                if not 0.5 <= tone <= 1.0:
                    raise ValueError(f"{ov['id']}: tone {tone} must be within 0.5–1.0")
                item["tone"] = tone
            if ov.get("enter"):  # opt-in B-roll entrance (Overlays.tsx)
                item["enter"] = _fx(ov["enter"], BROLL_ENTER, ov["id"])
        if ov["type"] == "annotation":  # self-drawn ring/arrow on the footage, % of the frame (Overlays.tsx)
            item["shape"] = _fx(ov.get("shape", ""), ANNOTATION_SHAPES, ov["id"])
            key = "box" if item["shape"] == "circle" else "path"
            points = ov.get(key)
            if not (isinstance(points, list) and len(points) == 4 and all(0 <= float(v) <= 100 for v in points)):
                raise ValueError(f"{ov['id']}: annotation needs '{key}' = 4 numbers in 0–100 (% of frame)")
            item[key] = [float(v) for v in points]
        overlays.append(item)

    sfx = []
    for cue in edit.get("sfx", []):  # sound effects on the output timeline (layers/Sfx.tsx)
        seg_t = starts[cue["segment"]][0]
        item = {"id": cue["id"], "src": add_media(cue["assetId"], AUDIO),
                "startFrame": frame(seg_t + float(cue["start"])), "volume": float(cue.get("volume", 1.0))}
        if cue.get("trimStart"):  # skip lead-in silence of the file
            item["startFrom"] = frame(float(cue["trimStart"]))
        if cue.get("length"):
            item["durationFrames"] = max(1, frame(float(cue["length"])))
        sfx.append(item)

    props = {
        "episodeId": episode_id, "revision": edit.get("revision"), "fps": fps, "width": width, "height": height,
        "durationInFrames": frame(t_out), "segments": segments, "overlays": overlays, "captions": captions,
        "media": dict(sorted(media.items())),
    }
    if sfx:
        props["sfx"] = sfx
    if grade := edit.get("grade"):  # opt-in counter-grade for A-roll colour (ARoll.tsx); absent = untouched
        props["grade"] = {k: float(grade.get(k, 1.0)) for k in ("saturation", "red", "blue")}
    return props


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode", required=True)
    parser.add_argument("--force", action="store_true", help="Build even if lint_edit reports blockers")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    episode = ROOT / "episodes" / args.episode
    lint = lint_edit(episode / "edit.json", episode_id=args.episode)
    for item in lint["blockers"][:10]:
        print(f"  [BLOCKER] {item['code']}: {item['detail']}")
    if lint["blockers"] and not args.force:
        print("lint_edit: blocked — fix edit.json (or --force for a draft).")
        return 2
    props = build_props(args.episode)
    out = episode / "build" / "props.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(props, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: {len(props['segments'])} segments, {len(props['captions'])} captions, "
          f"{props['durationInFrames']} frames ({props['durationInFrames'] / props['fps']:.2f}s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

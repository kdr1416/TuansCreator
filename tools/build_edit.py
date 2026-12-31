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
from tools.plan_edit import (CAPTION_FILLERS, CAPTION_FONT, MEANING_MOTION, PATIENT, PHRASE_TAIL_SEC, _norm, align_cards, resolve_sfx,  # noqa: F401  (re-exported)
                             plan, split_cards, split_words)
from videocreator_harness import settings
from videocreator_harness.profile import load_style_rules, read_style

ROOT = Path(__file__).resolve().parents[1]
VIDEO = (".mp4", ".mov", ".webm", ".m4v")
AUDIO = (".mp3", ".wav", ".m4a", ".aac")
IMAGE = (".webp", ".png", ".jpg", ".jpeg", ".svg")
ENGINE_ACCENT_TOP = 260  # Overlays.tsx ACCENT_TOP
CAPTION_MIN_CHARS = 18   # do not close a caption on punctuation before this
CAPTION_PAUSE_SEC = 0.35
# captionStyle.phrase (Owner 07/12/2026: captions follow the speech): short cards that
# appear with their first word and leave 0.4 s after their last, so long cards never run ahead of the voice.
# No lead (Owner 09/12/2026): a card appears exactly when its first word is spoken.
# Hand-written phrase cards are timed by tools/plan_edit.py (>= 1.2 s, never under a text accent).
PHRASE_MAX_CHARS, PHRASE_PAUSE_SEC = 24, 0.2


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


def chunk_captions(words: list[dict], max_chars: int,
                   pause_sec: float = CAPTION_PAUSE_SEC) -> list[list[dict]]:
    """Group words into caption cards: break on long pauses, length, or sentence punctuation."""
    chunks, current = [], []
    for i, w in enumerate(words):
        if current:
            text = " ".join(x["word"].strip() for x in current + [w])
            pause = w["start"] - current[-1]["end"]
            if len(text) > max_chars or pause > pause_sec:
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
# A word written "spoken=shown" (e.g. "xử=chỉnh") matches the spoken word but shows the Owner-approved wording.
CUT_FX = ("punch", "whip", "flash", "glide", "sway")  # Owner 27/11: zoomcut/blur/wipe rejected; glide/sway = soft slide, no blur (G4 21/12)
BROLL_ENTER = ("iris", "push", "pop", "split")  # Owner 27/11: card, kenburns, exit iris demoed and rejected
ACCENT_MOTION = ("slam", "pop", "mask", "marker", "underline", "stack")
ANNOTATION_SHAPES = ("circle", "arrow")
ANIM_SCENES = ("eyes", "breast", "implant", "torso", "pectus")  # anim/Anim.tsx (Owner G2 14/12/2026: audio-only episodes drawn as live scenes; 15/12: breast cut B-roll)
ANIM_KEY_FIELDS = ("ease", "left", "right", "both", "cam", "measure", "energy", "breast", "implant", "torso", "pectus")
ANIM_ICONS = ("clock", "battery")
# Style-only effects (core/profiles/footage-edit/styles/<style>.json "effects"; Owner 03/12/2026: footage-edit-punchy).
FRAME_FX = ("mono", "invert", "alert", "speedlines", "punchzoom", "shake", "glitch", "shockwave", "warmglow", "sunrays", "heartbeat", "shine", "softring", "hearts", "stars", "chroma", "cinebars", "dolly", "ghost", "focuspull", "spotlight", "lightleak")
STYLE_MOTION = ("sparkle", "burst", "spam", "drop", "reveal", "stamp", "snap", "highlight", "countup", *MEANING_MOTION)
PUNCHY_LINE = ("pop", "drop", "reveal", "stamp", "snap")  # Punchy.tsx PunchyLine: hotAt / split apply to these
MARKS = ("x", "check", "warn", "implant")
BROLL_FADE_FRAMES = 7  # = BROLL_FADE in Overlays.tsx
ENTER_SETTLE_FRAMES = 24  # iris/push/pop spring settles in ~24 frames; a dissolved-in step must wait for it


def style_effects(episode: Path) -> tuple[str | None, frozenset[str]]:
    """(style, effect names it enables); lint_edit already reports a bad or unknown style."""
    style, error = read_style(episode / "episode.json")
    if not style or error:
        return None, frozenset()
    record, error = load_style_rules(ROOT, style, "footage-edit")
    return (None, frozenset()) if error else (style, frozenset(record.get("effects", [])))


def _enabled(base: tuple[str, ...], extra: tuple[str, ...], effects: frozenset[str]) -> tuple[str, ...]:
    return base + tuple(e for e in extra if e in effects)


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
    numbers = settings.for_episode(episode)
    accent_top = numbers["accent"]["top"]
    lines_min, lines_max = map(float, numbers["effects"]["speedlines_sec"])  # Owner 03/12/2026: with the accent text, 2–5s
    edit = json.loads((episode / "edit.json").read_text(encoding="utf-8-sig"))
    transcript = json.loads((episode / edit["transcript"]).read_text(encoding="utf-8-sig"))
    fps = int(edit.get("fps", 30))
    width, height = frame_size(episode)
    style, effects = style_effects(episode)
    overrides = edit.get("media", {})
    frame = lambda seconds: int(round(seconds * fps))  # noqa: E731
    media: dict[str, str] = {}  # public path (media/<asset><ext>) -> path relative to the episode folder

    def add_media(asset_id: str, kinds: tuple[str, ...]) -> str:
        rel = find_media(episode, asset_id, overrides, kinds)
        public = f"media/{asset_id}{Path(rel).suffix.lower()}"
        media[public] = rel
        return public

    cap_style = settings.caption_style(edit, numbers)
    planned = plan(edit, transcript, fps, numbers)  # accents with `say` timed on the speech; phrase cards around them
    if bad := [d for c, d in planned["issues"] if c in ("SAY_NOT_SPOKEN", "CAPTION_MISMATCH")]:
        raise ValueError(bad[0])
    segments, captions, starts = [], [], {}
    t_out = 0.0
    for seg in edit["segments"]:
        t_in, t_end = float(seg["in"]), float(seg["out"])
        start, end = frame(t_out), frame(t_out + t_end - t_in)
        source_start = frame(t_in)
        starts[seg["id"]] = (t_out, start, end)
        segments.append({
            "id": seg["id"], "clip": seg["clip"],
            "src": add_media(seg["clip"], VIDEO + AUDIO),
            "startFrame": start, "durationFrames": end - start,
            "sourceStartFrame": source_start, "sourceEndFrame": source_start + (end - start),
            "zoom": float(seg.get("zoom", 1.0)),
        })
        if origin := seg.get("zoomOrigin"):  # CSS transform-origin, e.g. "0% 40%": zoom away from one edge
            segments[-1]["zoomOrigin"] = str(origin)
        if segments[-1]["src"].endswith(AUDIO):  # voice-over cut (e.g. AI narrator): audio clip, picture below
            segments[-1]["voice"] = True
            if pic := seg.get("picture"):  # muted footage under the voice; absent = grid canvas (B-roll covers it)
                segments[-1]["picture"] = {"src": add_media(pic["clip"], VIDEO), "sourceStartFrame": frame(float(pic["in"])),
                                           "zoom": float(pic.get("zoom", 1.0))}
        if (tail := seg.get("tailFrames")) is not None:  # shorter voice fade-out where speech runs on past the cut (ARoll.tsx)
            if not (isinstance(tail, int) and 1 <= tail <= 8):
                raise ValueError(f"{seg['id']}: tailFrames must be an integer 1–8")
            segments[-1]["tailFrames"] = tail
        if fx := seg.get("transIn"):  # opt-in cut effect into this segment (Transitions.tsx)
            segments[-1]["transIn"] = _fx(fx, CUT_FX, seg["id"])
        words = [w for w in transcript["clips"][seg["clip"]]["words"]
                 if w["start"] >= t_in - 0.04 and w["end"] <= t_end + 0.04]
        words = split_words(words)
        claim = (seg.get("claimIds") or ["NO-CLAIM"])[0]
        phrase = bool(cap_style.get("phrase"))
        if phrase and "captions" in seg:  # hand-written cards ([] = none, never auto-chunked under an accent): timed by the planner (tools/plan_edit.py)
            for caption in (c for c in planned["captions"] if c["voiceCueId"].startswith(f"{seg['id']}_C")):
                caption = {**caption, "claimId": claim}
                if seg.get("captionTop"):
                    caption["top"] = int(seg["captionTop"])
                captions.append(caption)
            t_out += t_end - t_in
            continue
        if seg.get("captions"):
            texts, patient = split_cards(seg["captions"])
            cards = align_cards(texts, words, seg["id"])
        else:
            chunks = chunk_captions(words, PHRASE_MAX_CHARS, PHRASE_PAUSE_SEC) if phrase else chunk_captions(words, numbers["caption"]["max_chars"])
            cards = [(" ".join(w["word"].strip() for w in c), None, c[0], c[-1]) for c in chunks]
            patient = [False] * len(cards)
        at = lambda t: frame(t_out + t - t_in)  # noqa: E731  source second -> timeline frame
        for i, (text, spans, first, last) in enumerate(cards):
            next_start = at(cards[i + 1][2]["start"]) if i < len(cards) - 1 else None
            if phrase:  # auto-chunked phrase cards: appear on the first word; leave PHRASE_TAIL_SEC after the last
                c_start = max(start, at(first["start"]))
                if captions:
                    c_start = max(c_start, captions[-1]["endFrame"] + 1)
                nxt_cap = next_start - 1 if next_start is not None else end - 1
                c_end = min(end - 1, at(last["end"] + PHRASE_TAIL_SEC), nxt_cap)
            else:
                c_start = start if i == 0 else at(first["start"])
                c_end = end - 1 if next_start is None else next_start - 1
            caption = {"text": text, "startFrame": c_start, "endFrame": max(c_start, c_end),
                       "claimId": claim, "voiceCueId": f"{seg['id']}_C{i + 1}"}
            if patient[i]:
                caption["speaker"] = "patient"
            if spans:
                caption["spans"] = spans  # [[text, red?], ...] for the footage-edit caption (Episode.tsx)
            if seg.get("captionTop"):  # per-segment height of the top caption (captionStyle.top), e.g. a taller head
                caption["top"] = int(seg["captionTop"])
            captions.append(caption)
        t_out += t_end - t_in

    overlays = []
    for ov in planned["overlays"]:
        seg_t, seg_start, _ = starts[ov["segment"]]
        start = frame(seg_t + float(ov["start"]))
        item = {"id": ov["id"], "type": ov["type"], "startFrame": start,
                "durationFrames": frame(seg_t + float(ov["end"])) - start}
        if ov.get("text"):
            item["text"] = ov["text"]
        for key in ("lead", "note", "variant"):  # text accent tiers (Overlays.tsx); note = attribution line
            if ov.get(key):
                item[key] = ov[key]
        if ov.get("motion"):  # opt-in accent motion (Overlays.tsx; sparkle/burst/spam only with a style that enables them)
            item["motion"] = _fx(ov["motion"], _enabled(ACCENT_MOTION, STYLE_MOTION, effects), ov["id"])
            # Owner 27/11: stack fits a short punchy phrase ("Mắt bụp"), not a number/duration ("Khoảng 6 tháng")
            plain = str(ov.get("text", "")).replace("*", "").split()
            if item["motion"] == "stack" and (len(plain) > 3 or any(ch.isdigit() for ch in "".join(plain))):
                raise ValueError(f"{ov['id']}: stack needs a short phrase (<= 3 words, no numbers)")
            if item["motion"] == "highlight" and "*" not in str(ov.get("text", "")):
                raise ValueError(f"{ov['id']}: highlight needs one *marked* run")
            if item["motion"] == "countup" and not re.match(r"^\d+([.,]\d+)?\D*$", "".join(plain)):
                raise ValueError(f"{ov['id']}: countup text is a number with an optional unit (\"98%\")")
            if item["motion"] == "stamp" and len(plain) > 3:
                raise ValueError(f"{ov['id']}: stamp needs a short phrase (<= 3 words)")
            if item["motion"] in MEANING_MOTION:  # the red phrase acts out its meaning, words land when said (Meaning.tsx)
                if not re.fullmatch(r"[^*\n]*\*[^*\n]+\*\s*", str(ov.get("text", ""))) or not ov.get("wordAt") or ov.get("lead") or ov.get("mark"):
                    raise ValueError(f"{ov['id']}: {item['motion']} needs `say` and text ending in its one *red* phrase, without lead or mark")
                if item["motion"] == "stone" and not re.fullmatch(r"\S+( \S+)? \*[^\s*]{1,4}\*", str(ov["text"]).strip()):
                    raise ValueError(f"{ov['id']}: stone needs one or two plain words then one short *red* word (\"Cứng như *đá*\")")
                item["wordAt"] = [frame(float(t)) for t in ov["wordAt"]]
        if ov.get("split") is not None:  # punchy accent: opt-in word-by-word entrance (Punchy.tsx PunchyLine)
            if ov["split"] != "word" or ov.get("motion", "pop") not in PUNCHY_LINE or not effects:
                raise ValueError(f"{ov['id']}: split must be \"word\" on a pop/drop/reveal/stamp/snap accent of a punchy style")
            item["split"] = "word"
        if ov.get("list"):  # punchy accent: checklist rows, one per "\n" line (Punchy.tsx CheckList)
            if ov["type"] != "text" or ov.get("motion", "pop") not in PUNCHY_LINE or not effects or "\n" not in str(ov.get("text", "")):
                raise ValueError(f"{ov['id']}: list needs a multi-line pop/drop/reveal/stamp/snap accent of a punchy style")
            item["list"] = True
        if ov.get("oneLine"):  # punchy accent: shrink to one line instead of wrapping (Punchy.tsx PunchyLine)
            if ov.get("motion", "pop") not in PUNCHY_LINE or not effects:
                raise ValueError(f"{ov['id']}: oneLine needs a pop/drop/reveal/stamp/snap accent of a punchy style")
            item["oneLine"] = True
        if ov.get("hotAt") is not None:  # punchy accent: lead-in enters light, the *red* part takes `motion` on the spoken word
            hot_at = float(ov["hotAt"])
            if "*" not in str(ov.get("text", "")) or not 0 < hot_at < float(ov["end"]) - float(ov["start"]):
                raise ValueError(f"{ov['id']}: hotAt needs a *red* part and a time inside the accent")
            item["hotAt"] = frame(hot_at)
        if ov.get("beats") is not None:  # `say` accent (plan_edit): each plain / *red* run enters when it is said
            item["beats"] = [frame(float(b)) for b in ov["beats"]]
            if ov.get("lead"):
                item["leadAt"] = frame(float(ov.get("leadAt", 0)))
        if ov.get("top") is not None:  # accent block top in px (Overlays.tsx), default 260
            if not (ov["type"] == "text" or (ov["type"] == "fx" and ov.get("fx") == "stars")) or not 120 <= float(ov["top"]) <= 1100:
                raise ValueError(f"{ov['id']}: 'top' needs a text accent (or stars fx) and 120–1100 px")
            item["top"] = int(ov["top"])
        elif ov["type"] == "text" and accent_top != ENGINE_ACCENT_TOP:
            item["top"] = int(accent_top)
        if ov.get("size") is not None:  # punchy accent: main line size in px (default 92), e.g. a one-word hook
            if ov["type"] != "text" or ov.get("motion", "pop") not in (*PUNCHY_LINE, *MEANING_MOTION, "highlight") or not 60 <= float(ov["size"]) <= 160:
                raise ValueError(f"{ov['id']}: 'size' needs a pop/drop/reveal/stamp/snap/highlight or meaning text accent and 60–160 px")
            item["size"] = int(ov["size"])
        if ov.get("mark"):  # badge after the accent words (Punchy.tsx)
            if ov["type"] != "text" or "mark" not in effects:
                raise ValueError(f"{ov['id']}: 'mark' needs a text accent and a style that enables it")
            if ov["mark"] == "implant" and not (ov.get("list") and str(ov["text"]).count("\n") == 2):
                raise ValueError(f"{ov['id']}: mark \"implant\" needs 3 'list' rows: volume, projection, diameter")
            item["mark"] = _fx(ov["mark"], MARKS, ov["id"])
        if ov["type"] == "review":  # customer quote card (Mood.tsx ReviewCard); style must enable it
            if "review" not in effects or not ov.get("text"):
                raise ValueError(f"{ov['id']}: review needs text (the quote) and a style that enables it")
            item["name"] = str(ov.get("name", ""))
        if ov["type"] == "fx":  # frame effect window (Punchy.tsx)
            item["fx"] = _fx(ov.get("fx", ""), _enabled((), FRAME_FX, effects), ov["id"])
            length = float(ov["end"]) - float(ov["start"])
            if item["fx"] == "speedlines" and not lines_min - 1e-6 <= length <= lines_max + 1e-6:
                raise ValueError(f"{ov['id']}: speedlines run {lines_min:g}–{lines_max:g}s with the accent text")
            if ov.get("box") is not None:  # spotlight: the part kept sharp and lit (FootFx.tsx)
                if item["fx"] != "spotlight" or len(ov["box"]) != 4 or not all(0 <= float(v) <= 100 for v in ov["box"]):
                    raise ValueError(f"{ov['id']}: 'box' on an fx needs spotlight and [x, y, w, h] in %")
                item["box"] = [float(v) for v in ov["box"]]
        if ov.get("assetId"):
            kinds = VIDEO + IMAGE if ov["type"] == "broll" else IMAGE
            item["src"] = add_media(ov["assetId"], kinds)
        if ov.get("anchor"):  # icon centred just above the caption (Episode.tsx Captions)
            if ov["type"] != "icon" or ov["anchor"] != "caption":
                raise ValueError(f"{ov['id']}: anchor must be \"caption\" on an icon")
            item["anchor"] = "caption"
        if ov["type"] == "broll":
            item["zoom"] = float(ov.get("zoom", 1.0))
            if ov.get("sourceIn") is not None:  # video B-roll: start this many seconds into the source clip
                if not item.get("src", "").endswith(VIDEO) or float(ov["sourceIn"]) < 0:
                    raise ValueError(f"{ov['id']}: sourceIn needs a video B-roll and a time >= 0")
                item["startFrom"] = frame(float(ov["sourceIn"]))
            for key in ("fadeIn", "fadeOut"):  # opt-in dissolve with the footage (Overlays.tsx)
                if ov.get(key):
                    item[key] = True
            if ov.get("tone") is not None:  # opt-in brightness (Overlays.tsx): tame bright B-roll against the footage
                tone = float(ov["tone"])
                if not 0.5 <= tone <= 1.0:
                    raise ValueError(f"{ov['id']}: tone {tone} must be within 0.5–1.0")
                item["tone"] = tone
            if ov.get("enter"):  # opt-in B-roll entrance (Overlays.tsx); float = cut-out product photo (Punchy.tsx)
                item["enter"] = _fx(ov["enter"], _enabled(BROLL_ENTER, ("float",), effects), ov["id"])
                if item["enter"] == "float" and not item.get("src", "").endswith(".png"):
                    raise ValueError(f"{ov['id']}: float needs a cut-out PNG (transparent background)")
            if ov.get("box") is not None:  # inset card [x, y, w, h] in % of the frame over the footage (Overlays.tsx)
                box = ov["box"]
                if not (isinstance(box, list) and len(box) == 4 and all(0 <= float(v) <= 100 for v in box)):
                    raise ValueError(f"{ov['id']}: B-roll 'box' needs 4 numbers in 0–100 (% of frame)")
                item["box"] = [float(v) for v in box]
            if ov.get("fill"):  # 16:9 band over a blurred copy (Punchy.tsx)
                item["fill"] = _fx(ov["fill"], ("blur",) if "fill-blur" in effects else (), ov["id"])
        if ov["type"] == "annotation":  # self-drawn ring/arrow on the footage, % of the frame (Overlays.tsx)
            item["shape"] = _fx(ov.get("shape", ""), ANNOTATION_SHAPES, ov["id"])
            key = "box" if item["shape"] == "circle" else "path"
            points = ov.get(key)
            if not (isinstance(points, list) and len(points) == 4 and all(0 <= float(v) <= 100 for v in points)):
                raise ValueError(f"{ov['id']}: annotation needs '{key}' = 4 numbers in 0–100 (% of frame)")
            item[key] = [float(v) for v in points]
        if ov["type"] == "anim":  # self-drawn scene moved by keyframes (anim/Anim.tsx); key times are seconds on the segment
            item["scene"] = _fx(ov.get("scene", ""), ANIM_SCENES, ov["id"])
            keys = []
            for key in ov.get("keys") or []:
                k = {n: v for n, v in key.items() if n in ANIM_KEY_FIELDS}
                k["f"] = frame(seg_t + float(key["t"])) - start
                if key.get("dur") is not None:
                    k["dur"] = max(1, frame(float(key["dur"])))
                keys.append(k)
            item["keys"] = sorted(keys, key=lambda k: k["f"])
            if ov.get("blinks"):
                item["blinks"] = [frame(seg_t + float(t)) - start for t in ov["blinks"]]
            span = lambda n: {"f": frame(seg_t + float(n["t"])) - start, "end": frame(seg_t + float(n["end"])) - start}
            if ov.get("notes"):  # callouts: the doctor's own words (Owner 14/12/2026), pill + leader to an eye part
                item["notes"] = [{**span(n), "text": str(n["text"]), "at": str(n["at"])} for n in ov["notes"]]
            if ov.get("icons"):
                item["icons"] = [{**span(n), "kind": _fx(n.get("kind", ""), ANIM_ICONS, ov["id"])} for n in ov["icons"]]
            if ov.get("fadeIn"):
                item["fadeIn"] = True
            if ov.get("label") is False:  # hide the "Hình minh hoạ" badge (brand/STYLE.md: only for pictures that read as a patient record)
                item["label"] = False
            if ov.get("box") is not None:  # inset card over the footage, % of the frame (anim/Anim.tsx)
                box = ov["box"]
                if not (isinstance(box, list) and len(box) == 4 and all(0 <= float(v) <= 100 for v in box)):
                    raise ValueError(f"{ov['id']}: anim 'box' needs 4 numbers in 0–100 (% of frame)")
                item["box"] = [float(v) for v in box]
        overlays.append(item)

    # Owner 03/12/2026: no footage flash inside a B-roll run or right before a cut. A B-roll ending at a
    # cut drops its fade-out (hard cut); one straight after another dissolves over it (no entrance).
    cuts = {frame(v[0]) for v in starts.values()} | {frame(t_out)}
    brolls = sorted((o for o in overlays if o["type"] == "broll" or (o["type"] == "anim" and not o.get("box"))), key=lambda o: o["startFrame"])
    ends = {o["startFrame"] + o["durationFrames"] for o in brolls}
    for ov in brolls:
        if ov["startFrame"] in ends:
            ov.pop("enter", None)
            ov["fadeIn"] = True
    for ov in brolls:
        end = ov["startFrame"] + ov["durationFrames"]
        if ov.get("fadeOut") and end in cuts:
            del ov["fadeOut"]
        if any(n.get("fadeIn") and n["startFrame"] == end for n in brolls):
            ov["durationFrames"] += BROLL_FADE_FRAMES
            ov.pop("fadeOut", None)
            if ov.get("enter") and ov["durationFrames"] < ENTER_SETTLE_FRAMES + BROLL_FADE_FRAMES:
                raise ValueError(f"{ov['id']}: next B-roll step starts before the '{ov['enter']}' entrance settles "
                                 f"(>= {ENTER_SETTLE_FRAMES} frames).")

    sfx = []
    for cue in resolve_sfx(edit, planned["overlays"], fps):  # sound effects on the output timeline (layers/Sfx.tsx)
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
    if cap_style:  # opt-in caption tweaks (Episode.tsx)
        props["captionStyle"] = cap_style
    if CAPTION_FONT["id"] != "bebas":  # Episode.tsx has Bebas built in
        props["captionFont"] = {key: CAPTION_FONT[key] for key in ("family", "file", "weight", "wide") if key in CAPTION_FONT}
    if style:
        props["style"] = style
    if edit.get("aroll") == "audio":  # voice only from the cuts; picture = grid canvas + overlays (ARoll.tsx)
        props["aroll"] = "audio"
    if cine := edit.get("cine"):  # opt-in cinematic polish (layers/Cine.tsx), Owner 19/12/2026
        ids = {seg["id"] for seg in segments}
        bad = [k for k in cine if k not in ("rack", "drift", "grain", "leak")] + [x for x in cine.get("leak", []) if x not in ids]
        if bad:
            raise ValueError(f"cine: unknown key or leak segment {bad}")
        props["cine"] = {k: (list(v) if k == "leak" else bool(v)) for k, v in cine.items()}
    if grade := edit.get("grade"):  # opt-in counter-grade for A-roll colour (ARoll.tsx); absent = untouched
        props["grade"] = {k: float(grade.get(k, 1.0)) for k in ("saturation", "red", "blue", "gamma", "contrast")}
        if grade.get("soften"):  # 0–1 blur blend over the A-roll (skin)
            props["grade"]["soften"] = float(grade["soften"])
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

#!/usr/bin/env python3
"""Lint edit.json (footage-edit profile) against the word-level transcript, claims and assets.

    python -B -m tools.lint_edit --episode <id> [--edit episodes/<id>/edit.json] [--json]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from videocreator_harness.profile import load_profile_rules, read_profile

ROOT = Path(__file__).resolve().parents[1]
OVERLAY_TYPES = {"text", "icon", "lower-third", "broll", "annotation"}
DEFAULTS = {"min_segment_sec": 1.0, "sfx_min_gap_sec": 0.8, "word_boundary_tolerance_sec": 0.04, "text_overlay_min_gap_sec": 5.0,
            "text_overlay_max_chars": 32, "zoom_warn": 1.2, "zoom_max": 1.5,
            "broll_hold_min_sec": 1.0, "broll_footage_gap_min_sec": 2.5}


def _rows(path: Path, key: str) -> dict[str, dict[str, str]]:
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return {row[key].strip(): row for row in csv.DictReader(stream) if row.get(key)}


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def normalize(text: str) -> str:
    """Compare words, not punctuation or case (diacritics kept)."""
    text = unicodedata.normalize("NFC", text).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def _num(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def lint_edit(
    edit_path: Path,
    *,
    episode_id: str = "tai-kham",
    episode_path: Path | None = None,
    claims_path: Path | None = None,
    assets_path: Path | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    ep_root = ROOT / "episodes" / episode_id
    edit_path = Path(edit_path)
    episode_path = Path(episode_path) if episode_path else ep_root / "episode.json"
    claims = _rows(Path(claims_path) if claims_path else ep_root / "source" / "claims.csv", "claim_id")
    assets = _rows(Path(assets_path) if assets_path else ep_root / "source" / "assets.csv", "asset_id")
    blockers: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    def block(code: str, detail: str, file: str = "edit.json") -> None:
        blockers.append({"code": code, "file": file, "detail": detail})

    def warn(code: str, detail: str, file: str = "edit.json") -> None:
        (blockers if strict else warnings).append({"code": code, "file": file, "detail": detail})

    profile, profile_error = read_profile(episode_path)
    if profile_error:
        block("INVALID_PROFILE", profile_error, "episode.json")
    elif profile != "footage-edit":
        warn("PROFILE_MISMATCH", f"profile is {profile!r}, not 'footage-edit'.", "episode.json")
    rules, rules_error = load_profile_rules(ROOT, "footage-edit")
    if rules_error:
        block("PROFILE_RULES_INVALID", rules_error, "core/profiles/footage-edit/rules.json")
    cfg = {**DEFAULTS, **rules.get("lint_edit", {})}
    tol = float(cfg["word_boundary_tolerance_sec"])

    result: dict[str, Any] = {"edit": str(edit_path), "profile": profile, "segments": 0, "durationSec": 0.0}
    try:
        edit = _json(edit_path)
        if not isinstance(edit, dict) or not isinstance(edit.get("segments"), list) or not edit["segments"]:
            raise ValueError("expected a non-empty 'segments' list")
        transcript_ref = edit.get("transcript")
        if not isinstance(transcript_ref, str) or not transcript_ref:
            raise ValueError("expected 'transcript' (path relative to edit.json)")
        transcript_path = edit_path.parent / transcript_ref
        transcript = _json(transcript_path)
        clips = transcript.get("clips") if isinstance(transcript, dict) else None
        if not isinstance(clips, dict):
            raise ValueError("transcript must contain a 'clips' object")
    except (OSError, ValueError) as error:
        block("EDIT_SCHEMA", str(error))
        return _finish(result, blockers, warnings)

    def words_of(clip_id: str) -> list[dict[str, Any]]:
        words = clips.get(clip_id, {}).get("words", [])
        return [w for w in words if isinstance(w, dict) and _num(w.get("start")) is not None and _num(w.get("end")) is not None]

    def inside_word(clip_id: str, t: float) -> dict[str, Any] | None:
        for w in words_of(clip_id):
            if w["start"] < t - tol and w["end"] > t + tol:
                return w
        return None

    def check_asset(asset_id: str, where: str) -> None:
        row = assets.get(asset_id)
        if row is None:
            block("ASSET_UNKNOWN", f"{where}: {asset_id!r} not in assets.csv.")
        elif row.get("rights_status") != "cleared" or row.get("privacy_status") not in ("cleared", "not_applicable"):
            warn("ASSET_RIGHTS_PENDING", f"{where}: {asset_id} {row.get('rights_status')}/{row.get('privacy_status')}.")

    def check_zoom(value: Any, where: str) -> None:
        zoom = _num(value) if value is not None else 1.0
        if zoom is None or zoom <= 0:
            block("EDIT_SCHEMA", f"{where}: zoom must be a positive number.")
        elif zoom > cfg["zoom_max"]:
            block("ZOOM_LIMIT", f"{where}: zoom {zoom}× > {cfg['zoom_max']}×.")
        elif zoom > cfg["zoom_warn"]:
            warn("ZOOM_LIMIT", f"{where}: zoom {zoom}× > {cfg['zoom_warn']}× (keep jump-cut cover subtle).")

    seen: set[str] = set()
    starts: dict[str, float] = {}
    lengths: dict[str, float] = {}
    t_out = 0.0
    for index, seg in enumerate(edit["segments"]):
        sid = seg.get("id") if isinstance(seg, dict) else None
        where = f"segment {sid or index}"
        if not isinstance(seg, dict) or not isinstance(sid, str) or not sid:
            block("EDIT_SCHEMA", f"{where}: needs an 'id'.")
            continue
        if sid in seen:
            block("EDIT_SCHEMA", f"{where}: duplicate id.")
        seen.add(sid)
        clip, t_in, t_end = seg.get("clip"), _num(seg.get("in")), _num(seg.get("out"))
        if not isinstance(clip, str) or t_in is None or t_end is None:
            block("EDIT_SCHEMA", f"{where}: needs 'clip' and numeric 'in'/'out' (source seconds).")
            continue
        check_asset(clip, where)
        info = clips.get(clip)
        if not isinstance(info, dict):
            block("TRANSCRIPT_MISSING", f"{where}: no transcript for {clip}.")
            continue
        duration = _num(info.get("duration"))
        if not (0 <= t_in < t_end) or (duration is not None and t_end > duration + tol):
            block("IN_OUT_RANGE", f"{where}: {t_in}–{t_end}s outside clip {clip} (0–{duration}).")
            continue
        length = t_end - t_in
        if length < cfg["min_segment_sec"]:
            warn("MIN_SEGMENT", f"{where}: {length:.2f}s < {cfg['min_segment_sec']}s.")
        for label, t in (("in", t_in), ("out", t_end)):
            word = inside_word(clip, t)
            if word:
                block("WORD_BOUNDARY", f"{where}: {label}={t}s cuts word {word.get('word', '').strip()!r}.")
        spoken = " ".join(str(w.get("word", "")).strip() for w in words_of(clip)
                          if w["start"] >= t_in - tol and w["end"] <= t_end + tol)
        text = seg.get("text")
        if not isinstance(text, str) or normalize(text) != normalize(spoken):
            block("TRANSCRIPT_MISMATCH", f"{where}: text must match kept words: {spoken!r}.")
        claim_ids = seg.get("claimIds")
        if isinstance(claim_ids, list) and claim_ids:
            for cid in claim_ids:
                row = claims.get(cid)
                if row is None:
                    block("CLAIM_ID_TRACE", f"{where}: claim {cid!r} is not in claims.csv.")
                elif row.get("medical_status") != "approved":
                    warn("CLAIM_PENDING", f"{where}: claim {cid} medical_status={row.get('medical_status')}.")
        elif not (isinstance(seg.get("noClaimReason"), str) and seg["noClaimReason"].strip()):
            block("CLAIM_ID_TRACE", f"{where}: needs 'claimIds' or a 'noClaimReason'.")
        check_zoom(seg.get("zoom"), where)
        starts[sid], lengths[sid] = t_out, length
        t_out += length

    last_text_at: float | None = None
    overlays = edit.get("overlays", [])
    if not isinstance(overlays, list):
        block("EDIT_SCHEMA", "'overlays' must be a list.")
        overlays = []
    timed, brolls = [], []
    for index, ov in enumerate(overlays):
        oid = ov.get("id", index) if isinstance(ov, dict) else index
        where = f"overlay {oid}"
        if not isinstance(ov, dict) or ov.get("type") not in OVERLAY_TYPES or ov.get("segment") not in starts:
            block("EDIT_SCHEMA", f"{where}: needs a known type and an existing 'segment'.")
            continue
        o_start, o_end = _num(ov.get("start")), _num(ov.get("end"))
        if o_start is None or o_end is None or not (0 <= o_start < o_end <= lengths[ov["segment"]] + tol):
            block("OVERLAY_RANGE", f"{where}: start/end must fit inside segment {ov['segment']}.")
            continue
        if ov["type"] in ("broll", "icon") and ov.get("assetId"):
            check_asset(ov["assetId"], where)
        elif ov["type"] == "broll":
            block("EDIT_SCHEMA", f"{where}: B-roll needs an 'assetId'.")
        if ov["type"] == "broll":
            check_zoom(ov.get("zoom"), where)
        if ov["type"] in ("text", "lower-third"):
            label = ov.get("text")
            if not isinstance(label, str) or not label.strip():
                block("EDIT_SCHEMA", f"{where}: needs 'text'.")
            elif len(label) > cfg["text_overlay_max_chars"]:
                warn("TEXT_OVERLAY_LENGTH", f"{where}: {len(label)} chars > {cfg['text_overlay_max_chars']}.")
        if ov["type"] == "text":
            timed.append((starts[ov["segment"]] + o_start, where, ov.get("id"), ov.get("pairWith")))
        if ov["type"] == "broll":
            brolls.append((starts[ov["segment"]] + o_start, starts[ov["segment"]] + o_end, where, ov))
    text_ids = {oid for _, _, oid, _ in timed}
    last_id = None
    for at, where, oid, pair in sorted(timed, key=lambda t: t[0]):
        if pair is not None and pair not in text_ids:
            block("EDIT_SCHEMA", f"{where}: pairWith {pair!r} is not a text accent.")
        paired = pair is not None and pair == last_id  # Owner 27/11: a before/after pair may sit closer than the gap
        if last_text_at is not None and at - last_text_at < cfg["text_overlay_min_gap_sec"] and not paired:
            warn("TEXT_OVERLAY_DENSITY", f"{where}: {at - last_text_at:.1f}s after the previous accent (< {cfg['text_overlay_min_gap_sec']}s).")
        last_text_at, last_id = at, oid

    # Owner 27/11 (cat-mi-han-quoc r10): B-roll runs hold their last frame before footage returns,
    # and two runs with only a sliver of footage between them are joined instead.
    runs: list[list] = []
    for item in sorted(brolls, key=lambda b: b[0]):
        if runs and item[0] <= runs[-1][-1][1] + tol:
            runs[-1].append(item)
        else:
            runs.append([item])
    for run, after in zip(runs, runs[1:] + [None]):
        end, where, last = run[-1][1], run[-1][2], run[-1][3]
        if end >= t_out - tol:
            continue
        parent = (assets.get(str(last.get("assetId"))) or {}).get("parent_asset_id", "").strip()
        hold = _num(last.get("holdSec"))
        if hold is None and parent and len(run) > 1:
            hold = run[-1][1] - run[-1][0]
        if hold is None or hold < cfg["broll_hold_min_sec"] - 1e-6:
            warn("BROLL_HOLD", f"{where}: hold the last B-roll frame >= {cfg['broll_hold_min_sec']}s before the footage returns "
                               "(hold clip with parent_asset_id, or 'holdSec').")
        if after is not None and after[0][0] - end < cfg["broll_footage_gap_min_sec"] - 1e-6:
            warn("BROLL_GAP", f"{after[0][2]}: only {after[0][0] - end:.1f}s of footage after the previous B-roll "
                              f"(< {cfg['broll_footage_gap_min_sec']}s); join the two B-rolls.")

    sfx = edit.get("sfx", [])
    if not isinstance(sfx, list):
        block("EDIT_SCHEMA", "'sfx' must be a list.")
        sfx = []
    cue_times = []
    for index, cue in enumerate(sfx):
        where = f"sfx {cue.get('id', index) if isinstance(cue, dict) else index}"
        if not isinstance(cue, dict) or not cue.get("assetId") or cue.get("segment") not in starts:
            block("EDIT_SCHEMA", f"{where}: needs an 'assetId' and an existing 'segment'.")
            continue
        check_asset(cue["assetId"], where)
        at, volume, length = _num(cue.get("start")), _num(cue.get("volume", 1.0)), cue.get("length")
        if at is None or starts[cue["segment"]] + at < 0 or at > lengths[cue["segment"]] + tol:
            block("SFX_RANGE", f"{where}: start must fall inside the video (may lead the cut, e.g. -0.2).")
        elif at is not None:
            cue_times.append((starts[cue["segment"]] + at, where))
        if volume is None or not 0 < volume <= 1:
            block("SFX_VOLUME", f"{where}: volume must be in (0, 1].")
        if length is not None and (_num(length) is None or _num(length) <= 0):
            block("EDIT_SCHEMA", f"{where}: length must be a positive number of seconds.")
        trim = cue.get("trimStart")
        if trim is not None and (_num(trim) is None or _num(trim) < 0):
            block("EDIT_SCHEMA", f"{where}: trimStart must be seconds >= 0.")
    cue_times.sort()  # Owner 27/11: at least sfx_min_gap_sec between two sound effects, layers included
    for (a, _), (b, where) in zip(cue_times, cue_times[1:]):
        if b - a < cfg["sfx_min_gap_sec"] - 1e-6:
            block("SFX_GAP", f"{where}: {b - a:.2f}s after the previous sound effect (< {cfg['sfx_min_gap_sec']}s).")

    result["segments"] = len(starts)
    result["durationSec"] = round(t_out, 3)
    return _finish(result, blockers, warnings)


def _finish(result: dict[str, Any], blockers: list, warnings: list) -> dict[str, Any]:
    result["status"] = "blocked" if blockers else ("pass_with_warnings" if warnings else "pass")
    result["blockers"] = blockers
    result["warnings"] = warnings
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode", default="tai-kham")
    parser.add_argument("--edit", type=Path, default=None, help="Default: episodes/<id>/edit.json")
    parser.add_argument("--episode-json", type=Path, default=None)
    parser.add_argument("--claims", type=Path, default=None)
    parser.add_argument("--assets", type=Path, default=None)
    parser.add_argument("--strict", action="store_true", help="Treat warnings as blockers")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    edit = args.edit or ROOT / "episodes" / args.episode / "edit.json"
    result = lint_edit(edit, episode_id=args.episode, episode_path=args.episode_json,
                       claims_path=args.claims, assets_path=args.assets, strict=args.strict)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Edit Lint [{result['status'].upper()}]: {result['segments']} segments, {result['durationSec']}s")
        for kind in ("blockers", "warnings"):
            for item in result[kind]:
                print(f"  [{kind[:-1].upper()}] {item['code']}: {item['detail']}")
    return 2 if result["status"] == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())

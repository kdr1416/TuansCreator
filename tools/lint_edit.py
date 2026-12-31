#!/usr/bin/env python3
"""Lint edit.json (footage-edit profile) against the word-level transcript, claims and assets.

    python -B -m tools.lint_edit --episode <id> [--edit episodes/<id>/edit.json] [--json]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any

from tools.cut_breath import load_db, quiet_at, tight
from tools.lint_accent import check_accent_timing, check_kept_captions, check_motion_repeat
from tools.lint_media import check_media
from tools.lint_punchy import check_style_effects
from tools.plan_edit import WARNING_ISSUES, plan, resolve_sfx
from videocreator_harness import settings
from videocreator_harness.episode import file_fingerprint
from videocreator_harness.profile import load_profile_rules, load_style_rules, merge_levels, read_profile, read_style

ROOT = Path(__file__).resolve().parents[1]
SPELLING = ROOT / "brand" / "spelling.json"  # ASR pairs (wrong → right), warn TRANSCRIPT_SPELLING
SHOWN = 4  # warnings printed per code; the rest is in build/log/lint-edit.json
OVERLAY_TYPES = {"text", "icon", "lower-third", "broll", "annotation", "fx", "review", "anim"}
# Owner 30/12: heavy low sounds tire the ear. Kind read from the file name ("sfx-alert-bass" is an alert, not a bass)
SFX_KINDS = {"thud": re.compile(r"thud|rumble"), "kick": re.compile(r"kick|808"), "bass": re.compile(r"^([a-z]+-)?bass")}
DEFAULTS = {"min_segment_sec": 1.0, "sfx_min_gap_sec": 0.8, "sfx_kind_max": {"thud": 2, "kick": 3, "bass": 1}, "word_boundary_tolerance_sec": 0.04, "text_overlay_min_gap_sec": 5.0,
            "text_overlay_max_chars": 32, "zoom_warn": 1.2, "zoom_max": 1.5,
            "broll_hold_min_sec": 1.0, "broll_footage_gap_min_sec": 2.5,
            "broll_static_max_sec": 3.0, "timebase_tolerance_sec": 0.05}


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


def _probe_audio_sec(media: Path) -> float | None:
    """Audio stream length as played (container timestamps), or None without ffprobe/audio."""
    if not shutil.which("ffprobe") or not media.is_file():
        return None
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration",
                          "-of", "csv=p=0", str(media)], capture_output=True, text=True).stdout.strip()
    try:
        return round(float(out), 3)
    except ValueError:
        return None


def _num(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _overrides(episode_path: Path) -> list[dict]:
    try:
        data = json.loads(Path(episode_path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    items = data.get("overrides", []) if isinstance(data, dict) else []
    return [o for o in items if isinstance(o, dict)] if isinstance(items, list) else []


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
    spelling = {normalize(k): v for k, v in (_json(SPELLING).get("pairs", {}) if SPELLING.exists() else {}).items()}

    levels: dict[str, str] = {}
    stopped: list[str] = []  # blockers that make later checks meaningless; a rule the user set to "block" does not

    def report(code: str, level: str, detail: str, file: str) -> None:
        level = levels.get(code, level)
        if level != "off":
            (blockers if level == "block" else warnings).append({"code": code, "file": file, "detail": detail})
        if level == "block" and code not in levels:
            stopped.append(code)

    def block(code: str, detail: str, file: str = "edit.json") -> None:
        report(code, "block", detail, file)

    def warn(code: str, detail: str, file: str = "edit.json") -> None:
        report(code, "block" if strict else "warn", detail, file)

    profile, profile_error = read_profile(episode_path)
    if profile_error:
        block("INVALID_PROFILE", profile_error, "episode.json")
    elif profile != "footage-edit":
        warn("PROFILE_MISMATCH", f"profile is {profile!r}, not 'footage-edit'.", "episode.json")
    rules, rules_error = load_profile_rules(ROOT, "footage-edit")
    if rules_error:
        block("PROFILE_RULES_INVALID", rules_error, "core/profiles/footage-edit/rules.json")
    style, style_error = read_style(episode_path)
    style_rules = {}
    if style and not style_error:
        style_rules, style_error = load_style_rules(ROOT, style, "footage-edit")
    if style_error:
        block("INVALID_STYLE", style_error, "episode.json")
    levels.update(merge_levels(rules, style_rules))
    numbers = None
    if not (rules_error or style_error):
        try:
            numbers = settings.load(profile="footage-edit", style=style)
        except ValueError as error:
            block("PROFILE_RULES_INVALID", str(error), str(error).split(": ")[0])
    numbers = numbers or settings.load()
    cfg = {**DEFAULTS, **settings.merge(rules.get("lint_edit", {}), style_rules.get("lint_edit", {}))}
    tol = float(cfg["word_boundary_tolerance_sec"])

    result: dict[str, Any] = {"edit": str(edit_path), "profile": profile, "style": style, "segments": 0,
                              "durationSec": 0.0}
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

    audio: dict[str, list[float] | None] = {}

    def played(clip_id: str) -> str | None:  # the file build_edit renders: edit.json "media" override, else assets.csv
        return (edit.get("media") or {}).get(clip_id) or assets.get(clip_id, {}).get("asset")

    def db_of(clip_id: str) -> list[float] | None:  # source loudness for CUT_TIGHT (None without media/ffmpeg)
        if clip_id not in audio:
            rel = played(clip_id)
            audio[clip_id] = load_db(ep_root / rel) if rel else None
        return audio[clip_id]

    timebase_checked: set[str] = set()

    def check_timebase(clip_id: str, info: dict[str, Any]) -> None:
        """Transcript times must be in the played media's time base (ASR sample time ≠ PTS when packets drop)."""
        rel, want = played(clip_id), _num(info.get("duration"))
        if clip_id in timebase_checked or not rel or want is None:
            return
        timebase_checked.add(clip_id)
        have = _probe_audio_sec(ep_root / rel)
        if have is not None and abs(have - want) > cfg["timebase_tolerance_sec"]:
            block("TRANSCRIPT_TIMEBASE", f"{clip_id}: transcript made on {want}s of audio, {rel} plays {have}s; "
                  f"captions and cuts drift. Run tools.retime_clip --clip {clip_id} --ref <audio the transcript was made on>.")

    seen: set[str] = set()
    starts: dict[str, float] = {}
    seg_src: dict[str, tuple[str, float, float]] = {}  # segment -> (clip, in, out)
    lengths: dict[str, float] = {}
    t_out = 0.0
    flash_cuts: list[float] = []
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
        check_timebase(clip, info)
        duration = _num(info.get("duration"))
        if not (0 <= t_in < t_end) or (duration is not None and t_end > duration + tol):
            block("IN_OUT_RANGE", f"{where}: {t_in}–{t_end}s outside clip {clip} (0–{duration}).")
            continue
        length = t_end - t_in
        if length < cfg["min_segment_sec"]:
            warn("MIN_SEGMENT", f"{where}: {length:.2f}s < {cfg['min_segment_sec']}s.")
        db = db_of(clip)
        for label, t in (("in", t_in), ("out", t_end)):
            word = inside_word(clip, t)
            if word and not (db and quiet_at(db, t_in, t_end, t, cfg)):  # ASR spans often include silence
                block("WORD_BOUNDARY", f"{where}: {label}={t}s cuts word {word.get('word', '').strip()!r}.")
        after = [w["start"] for w in words_of(clip) if w["start"] >= t_end - tol]
        loose = tight(db, t_in, t_end, cfg, min(after) if after else None) if db else None
        if loose:
            warn("CUT_TIGHT", f"{where}: cut clips the voice or keeps a leftover sound; try in={loose[0]} out={loose[1]} (tools.cut_breath; move a word start/end in the transcript if ASR got it wrong).")
        spoken = " ".join(str(w.get("word", "")).strip() for w in words_of(clip)
                          if w["start"] >= t_in - tol and w["end"] <= t_end + tol)
        for word in normalize(spoken).split():
            if word in spelling:
                warn("TRANSCRIPT_SPELLING", f"{where}: {word!r} → {spelling[word]!r}? (brand/spelling.json)",
                     "source/transcript.json")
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
        seg_src[sid] = (clip, t_in, t_end)
        if seg.get("transIn") == "flash" and index:
            flash_cuts.append(t_out)
        t_out += length

    last_text_at: float | None = None
    overlays = edit.get("overlays", [])
    if not isinstance(overlays, list):
        block("EDIT_SCHEMA", "'overlays' must be a list.")
        overlays = []
    elif not stopped:  # the planner build_edit uses: accents with `say`, phrase cards (tools/plan_edit.py)
        try:
            planned = plan(edit, transcript, int(edit.get("fps", 30)), numbers)
        except (KeyError, TypeError, ValueError) as error:
            block("EDIT_SCHEMA", f"planner: {error}")
        else:
            overlays = planned["overlays"]
            check_kept_captions(edit, planned, int(edit.get("fps", 30)), normalize, warn)
            if isinstance(edit.get("sfx"), list):
                edit = {**edit, "sfx": resolve_sfx(edit, overlays, int(edit.get("fps", 30)))}
            for code, detail in planned["issues"]:
                (warn if code in WARNING_ISSUES else block)(code, detail)
    timed, brolls, spans = [], [], []
    for index, ov in enumerate(overlays):
        oid = ov.get("id", index) if isinstance(ov, dict) else index
        where = f"overlay {oid}"
        if not isinstance(ov, dict) or ov.get("type") not in OVERLAY_TYPES or ov.get("segment") not in starts:
            block("EDIT_SCHEMA", f"{where}: needs a known type and an existing 'segment'.")
            continue
        o_start, o_end = _num(ov.get("start")), _num(ov.get("end"))
        room = t_out - starts[ov["segment"]] if ov["type"] in ("text", "anim", "lower-third") else lengths[ov["segment"]]  # accents, live scenes and the name card may run past the cut
        if o_start is None or o_end is None or not (0 <= o_start < o_end <= room + tol) or o_start > lengths[ov["segment"]]:
            block("OVERLAY_RANGE", f"{where}: start/end must fit inside segment {ov['segment']}.")
            continue
        if ov["type"] in ("broll", "icon") and ov.get("assetId"):
            check_asset(ov["assetId"], where)
        elif ov["type"] == "broll":
            block("EDIT_SCHEMA", f"{where}: B-roll needs an 'assetId'.")
        if ov["type"] == "broll":
            check_zoom(ov.get("zoom"), where)
        if ov["type"] == "anim":  # live scene (anim/Anim.tsx): key times are seconds on the segment, inside the overlay
            keys = ov.get("keys")
            if ov.get("scene") not in ("eyes", "breast", "implant", "torso", "pectus") or not isinstance(keys, list) or not all(
                    isinstance(k, dict) and _num(k.get("t")) is not None and o_start - tol <= k["t"] <= o_end + tol for k in keys):
                block("EDIT_SCHEMA", f"{where}: anim needs scene \"eyes\"/\"breast\" and keys with 't' inside start–end.")
        if ov["type"] in ("text", "lower-third", "review"):
            label = ov.get("text")
            if not isinstance(label, str) or not label.strip():
                block("EDIT_SCHEMA", f"{where}: needs 'text'.")
            elif len(label) > cfg["text_overlay_max_chars"]:
                warn("TEXT_OVERLAY_LENGTH", f"{where}: {len(label)} chars > {cfg['text_overlay_max_chars']}.")
        spans.append((starts[ov["segment"]] + o_start, starts[ov["segment"]] + o_end, where, ov))
        if ov["type"] == "text":
            timed.append((starts[ov["segment"]] + o_start, where, ov.get("id"), ov.get("pairWith")))
        if ov["type"] == "broll":
            brolls.append((starts[ov["segment"]] + o_start, starts[ov["segment"]] + o_end, where, ov))
    approved = {str(o.get("rule", "")).rsplit(":", 1)[-1] for o in _overrides(episode_path)
                if str(o.get("rule", "")).startswith(f"brand:styles/{style}:") and o.get("reason") and o.get("approved_by")}
    check_style_effects(spans, flash_cuts, frozenset(style_rules.get("effects", [])), block, warn,
                        float(cfg.get("fx_broll_gap_min_sec", 1.5)),
                        frozenset(style_rules.get("opt_in", [])) - approved, numbers["effects"]["mono_max_sec"])
    accents = []  # Owner 06/12/2026: accents follow the speech (tools/lint_accent.py)
    for _, _, where, ov in spans:
        if ov["type"] == "text" and isinstance(ov.get("text"), str):
            clip, t_in, t_end = seg_src[ov["segment"]]
            words = [(tok, w["start"] - t_in, w["end"] - t_in) for w in words_of(clip)
                     if w["start"] >= t_in - tol and w["end"] <= t_end + tol for tok in normalize(str(w.get("word", ""))).split()]
            accents.append((where, ov, words))
    caption_style = edit.get("captionStyle")
    check_accent_timing(accents, normalize, float(cfg.get("text_speech_lead_max_sec", 0.8)),
                        isinstance(caption_style, dict) and bool(caption_style.get("yieldTo")), warn)
    if style_rules.get("effects"):
        check_motion_repeat([(a, w, ov) for a, _, w, ov in spans if ov["type"] == "text"], warn)
    text_ids = {oid for _, _, oid, _ in timed}
    last_id = None
    for at, where, oid, pair in sorted(timed, key=lambda t: t[0]):
        if pair is not None and pair not in text_ids:
            block("EDIT_SCHEMA", f"{where}: pairWith {pair!r} is not a text accent.")
        paired = pair is not None and pair == last_id  # Owner 27/11: a before/after pair may sit closer than the gap
        if last_text_at is not None and at - last_text_at < cfg["text_overlay_min_gap_sec"] and not paired:
            warn("TEXT_OVERLAY_DENSITY", f"{where}: {at - last_text_at:.1f}s after the previous accent (< {cfg['text_overlay_min_gap_sec']}s).")
        last_text_at, last_id = at, oid

    # Owner 27/11: B-roll runs hold their last frame before footage returns,
    # and two runs with only a sliver of footage between them are joined instead.
    runs: list[list] = []
    for item in sorted(brolls, key=lambda b: b[0]):
        if runs and item[0] <= runs[-1][-1][1] + tol:
            runs[-1].append(item)
        else:
            runs.append([item])
    for run in runs:  # Owner 03/12/2026: a self-made drawing builds up on keywords, not one still
        ids = [str(ov.get("assetId")) for _, _, _, ov in run]
        parents = {(assets.get(a) or {}).get("parent_asset_id", "").strip() for a in ids} - {""}
        for a0, a1, w, ov in run:
            row = assets.get(str(ov.get("assetId"))) or {}
            still = row.get("license") == "self-made" and Path(row.get("asset", "")).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            if still and not row.get("parent_asset_id", "").strip() and row.get("asset_id") not in parents \
                    and a1 - a0 > cfg["broll_static_max_sec"] + 1e-6:
                warn("BROLL_STATIC", f"{w}: drawing {ov.get('assetId')} stays one still for {a1 - a0:.1f}s; "
                                     "reveal its parts on keywords (tools.illustration_steps).")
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
        # Owner 03/12/2026: a sliver of footage between B-roll and a cut is busy; run the B-roll to the cut.
        cut = min((c for c in starts.values() if c > end + tol), default=None)
        if cut is not None and cut - end < cfg["broll_footage_gap_min_sec"] - 1e-6:
            warn("BROLL_CUT_GAP", f"{where}: only {cut - end:.1f}s of footage before the cut at {cut:.2f}s; "
                                  "end the B-roll at the cut.")
        if after is not None and after[0][0] - end < cfg["broll_footage_gap_min_sec"] - 1e-6:
            warn("BROLL_GAP", f"{after[0][2]}: only {after[0][0] - end:.1f}s of footage after the previous B-roll "
                              f"(< {cfg['broll_footage_gap_min_sec']}s); join the two B-rolls.")

    sfx = edit.get("sfx", [])
    if not isinstance(sfx, list):
        block("EDIT_SCHEMA", "'sfx' must be a list.")
        sfx = []
    cue_times = []
    kinds: dict[str, list[str]] = {kind: [] for kind in SFX_KINDS}
    for index, cue in enumerate(sfx):
        where = f"sfx {cue.get('id', index) if isinstance(cue, dict) else index}"
        if not isinstance(cue, dict) or not cue.get("assetId") or cue.get("segment") not in starts:
            block("EDIT_SCHEMA", f"{where}: needs an 'assetId' and an existing 'segment'.")
            continue
        check_asset(cue["assetId"], where)
        stem = Path(played(cue["assetId"]) or cue["assetId"]).stem.lower()
        for kind, name in SFX_KINDS.items():
            if name.search(stem):
                kinds[kind].append(str(cue.get("id", index)))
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
    for kind, ids in kinds.items():
        limit = cfg["sfx_kind_max"].get(kind)
        if limit is not None and len(ids) > limit:
            block("SFX_KIND_MAX", f"{kind} used {len(ids)} times ({', '.join(ids)}), at most {limit} per video; "
                                  "swap some for another kind of sound.")
    cue_times.sort()  # Owner 27/11: at least sfx_min_gap_sec between two sound effects, layers included
    for (a, _), (b, where) in zip(cue_times, cue_times[1:]):
        if b - a < cfg["sfx_min_gap_sec"] - 1e-6:
            block("SFX_GAP", f"{where}: {b - a:.2f}s after the previous sound effect (< {cfg['sfx_min_gap_sec']}s).")

    if not stopped and shutil.which("ffmpeg"):  # reads the media files: last, once the edit itself holds
        check_media(ep_root, edit, played, [(a0, a1) for a0, a1, _, _ in brolls], cfg, warn)
    result["segments"] = len(starts)
    result["durationSec"] = round(t_out, 3)
    return _finish(result, blockers, warnings)


def _finish(result: dict[str, Any], blockers: list, warnings: list) -> dict[str, Any]:
    result["status"] = "blocked" if blockers else ("pass_with_warnings" if warnings else "pass")
    result["blockers"] = blockers
    result["warnings"] = warnings
    return result


def save_log(edit: Path, result: dict[str, Any]) -> None:
    """harness.context and tools.edit read the last lint of the live edit."""
    log = edit.parent / "build" / "log" / "lint-edit.json"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps({"editSha256": file_fingerprint(edit), **result}, ensure_ascii=False, indent=1), encoding="utf-8")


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
    if args.edit is None and edit.is_file():
        save_log(edit, result)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Edit Lint [{result['status'].upper()}]: {result['segments']} segments, {result['durationSec']}s")
        for item in result["blockers"]:
            print(f"  [BLOCKER] {item['code']}: {item['detail']}")
        seen: dict[str, int] = {}
        for item in result["warnings"]:
            seen[item["code"]] = seen.get(item["code"], 0) + 1
            if args.edit or seen[item["code"]] <= SHOWN:
                print(f"  [WARNING] {item['code']}: {item['detail']}")
        more = [f"{code} +{n - SHOWN}" for code, n in seen.items() if n > SHOWN]
        if more and not args.edit:
            print(f"  … {', '.join(more)}: build/log/lint-edit.json")
    return 2 if result["status"] == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())

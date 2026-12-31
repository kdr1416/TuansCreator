#!/usr/bin/env python3
"""Cut breath: find cuts that clip the voice's natural decay, from the source audio (not ASR timings).

ASR word ends are often early, so a cut on a word boundary can chop the tail of the sound.
For each segment this measures 10 ms loudness around in/out and suggests a looser cut that keeps
the decay plus a short breath, without reaching into the next sound. lint_edit warns CUT_TIGHT.

    python -B -m tools.cut_breath --episode <id>     # footage-edit: edit.json segments; explainer: voice/segments/*.wav
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from videocreator_harness import settings

ROOT = Path(__file__).resolve().parents[1]
SR, HOP = 16000, 0.01  # 10 ms frames
DEFAULTS = {"cut_tail_breath_sec": 0.15, "cut_tail_max_sec": 0.2, "cut_lead_sec": 0.06,
            "cut_silence_drop_db": 22.0, "cut_leftover_max_sec": 0.4, "cut_gap_min_sec": 0.08, "cut_tight_min_sec": 0.04,
            "cut_floor_margin_db": 6.0, "cut_silence_min_drop_db": 10.0, "cut_floor_window_sec": 3.0,
            "cut_tail_until_max_sec": 1.0}


def load_db(media: Path) -> list[float] | None:
    """Mono loudness (dBFS) per 10 ms frame, or None without ffmpeg/audio."""
    if not shutil.which("ffmpeg") or not media.exists():
        return None
    try:
        import numpy as np
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", str(SR),
                              "-f", "s16le", "-"], capture_output=True, check=True).stdout
    except (ImportError, subprocess.CalledProcessError, OSError):
        return None
    a = np.frombuffer(raw, dtype=np.int16).astype(float) / 32768
    n = int(SR * HOP)
    a = a[: len(a) // n * n].reshape(-1, n)
    if not len(a):
        return None
    db = 20 * np.log10(np.sqrt((a ** 2).mean(axis=1)) + 1e-9)
    return np.convolve(db, np.ones(3) / 3, mode="same").tolist()  # 30 ms smoothing: no flicker at the threshold


def _threshold(db: list[float], t_in: float, t_out: float, c: dict) -> float:
    """Quiet = N dB under the speech level; in a noisy room (speech only ~20 dB over the floor) a few dB over
    the room floor instead, never closer than cut_silence_min_drop_db to the speech."""
    c = {**DEFAULTS, **c}
    inside = sorted(db[int(round(t_in / HOP)):int(round(t_out / HOP))]) or [-90.0]
    speech = inside[int(len(inside) * 0.9)]
    w = int(c["cut_floor_window_sec"] / HOP)
    room = sorted(db[max(0, int(round(t_in / HOP)) - w):int(round(t_out / HOP)) + w]) or [-90.0]
    floor = room[int(len(room) * 0.1)]
    return max(speech - c["cut_silence_drop_db"],
               min(floor + c["cut_floor_margin_db"], speech - c["cut_silence_min_drop_db"]))


def quiet_at(db: list[float], t_in: float, t_out: float, t: float, cfg: dict | None = None) -> bool:
    """True when the frame at t is silence relative to the segment's speech (an ASR word span padded with silence)."""
    k, thr = int(round(t / HOP)), _threshold(db, t_in, t_out, {**DEFAULTS, **(cfg or {})})
    return any(0 <= j < len(db) and db[j] < thr for j in (k - 1, k))  # last kept or first dropped frame


def suggest(db: list[float], t_in: float, t_out: float, cfg: dict | None = None,
            until: float | None = None) -> tuple[float, float]:
    """Return (in, out) that keep the voice decay + breath and a short lead, stopping before the next sound.

    `until` = start of the next transcript word: ASR word ends are often early, so the decay may run past
    cut_tail_max_sec; it is kept up to that word (at most cut_tail_until_max_sec)."""
    c = {**DEFAULTS, **(cfg or {})}
    i0, i1 = int(round(t_in / HOP)), int(round(t_out / HOP))
    thr = _threshold(db, t_in, t_out, c)
    quiet = lambda k: 0 <= k < len(db) and db[k] < thr
    k = i1
    while k > i0 and quiet(k - 1):  # cut already in silence: measure from where the voice ended
        k -= 1
    end = min(len(db), i1 + int(c["cut_tail_max_sec"] / HOP))
    if until is not None:
        end = min(len(db), max(end, min(int(round(until / HOP)), i1 + int(c["cut_tail_until_max_sec"] / HOP))))
    while k < end and not quiet(k):  # voice decaying after the cut; not silent by `end` = more speech, leave it
        k += 1
    new_out = t_out
    lead_in = _lead(db, i0, i1, thr, c)
    head, tail = _leftover(db, i0, i1, thr, c, 1), _leftover(db, i1 - 1, i0, thr, c, -1)
    if head is not None:  # starts on the tail of the previous word (ASR start too early): cut in the pause after it
        lead_in = _lead(db, head, i1, thr, c, trim=True)
    if tail is not None:  # ends on the onset of the next word: cut in the pause before it, keep a breath
        while tail > i0 and db[tail - 1] < thr:
            tail -= 1
        return lead_in, round(min(tail + int(c["cut_tail_breath_sec"] / HOP), _next_loud(db, tail, thr)) * HOP, 2)
    if k < end:  # decay ends inside the window: keep it, then breathe while it stays quiet
        b = k
        while b < min(len(db), k + int(c["cut_tail_breath_sec"] / HOP)) and quiet(b):
            b += 1
        new_out = b * HOP
    return lead_in, round(max(new_out, t_out), 2)


def _next_loud(db: list[float], k: int, thr: float) -> int:
    while k < len(db) and db[k] < thr:
        k += 1
    return k


def _leftover(db: list[float], i: int, stop: int, thr: float, c: dict, step: int) -> int | None:
    """A cut that lands on sound, then a pause within cut_leftover_max_sec → index where the pause starts (from i)."""
    if not (0 <= i < len(db)) or db[i] < thr:
        return None
    span, gap = int(c["cut_leftover_max_sec"] / HOP), int(c["cut_gap_min_sec"] / HOP)
    k, run = i, 0
    while abs(k - i) < span and (k - stop) * step < 0 and 0 <= k < len(db):
        run = run + 1 if db[k] < thr else 0
        if run >= gap:
            return k - step * (gap - 1)  # first quiet frame of the pause (in walking direction)
        k += step
    return None


def _lead(db: list[float], i0: int, i1: int, thr: float, c: dict, trim: bool = False) -> float:
    k = i0
    while k < i1 and db[k] < thr:  # onset of the first sound
        k += 1
    onset = k
    while k > onset - int(c["cut_lead_sec"] / HOP) and 0 < k <= len(db) and db[k - 1] < thr:  # lead through quiet only
        k -= 1
    return round((k if trim else min(k, i0)) * HOP, 2)


def runon(db: list[float], t_out: float, until: float, cfg: dict | None = None, t_in: float | None = None) -> float | None:
    """No pause between the last kept word and the next one: the quietest 10 ms in between (cut + fade there), else None."""
    c = {**DEFAULTS, **(cfg or {})}
    a, b = int(round(t_out / HOP)), int(round(until / HOP))
    if b - a < 1:
        return None
    thr = _threshold(db, t_in if t_in is not None else t_out - 2.0, t_out, c)
    gap = int(c["cut_gap_min_sec"] / HOP)
    run = 0
    for k in range(a, min(b, len(db))):
        run = run + 1 if db[k] < thr else 0
        if run >= gap:
            return None
    k = min(range(a, min(b, len(db))), key=lambda j: db[j])
    return round(k * HOP, 2)


def tight(db: list[float], t_in: float, t_out: float, cfg: dict | None = None,
          until: float | None = None) -> tuple[float, float] | None:
    """Suggested (in, out) when a cut lands on sound and suggest() frees >= cut_tight_min_sec, else None."""
    c = {**DEFAULTS, **(cfg or {})}
    new_in, new_out = suggest(db, t_in, t_out, c, until)
    thr = _threshold(db, t_in, t_out, c)
    loud = lambda t: 0 <= int(round(t / HOP)) < len(db) and db[int(round(t / HOP))] >= thr
    hit = abs(new_in - t_in) >= c["cut_tight_min_sec"] and (loud(t_in) or new_in > t_in)
    hit = hit or (loud(t_out - HOP) and abs(new_out - t_out) >= c["cut_tight_min_sec"])
    return (new_in, new_out) if hit else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode", required=True)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ep = ROOT / "episodes" / args.episode
    try:
        profile, style = settings.episode_kind(ep)
        cfg = {**DEFAULTS, **settings.lint_thresholds(style=style, profile=profile)}
    except ValueError as error:
        parser.error(str(error))
    if not (ep / "edit.json").exists():
        return _check_files(sorted((ep / "voice/segments").glob("*.wav")), cfg)
    edit = json.loads((ep / "edit.json").read_text(encoding="utf-8"))
    cache: dict[str, list[float] | None] = {}
    for seg in edit.get("segments", []):
        clip = seg["clip"]
        if clip not in cache:
            media = next((ep / "source/media/approved-candidates").glob(f"{clip}.*"), None)
            cache[clip] = load_db(media) if media else None
        if cache[clip] is None:
            print(f"{seg['id']}: no audio for {clip}")
            continue
        s = tight(cache[clip], seg["in"], seg["out"], cfg)
        print(f"{seg['id']}: in {seg['in']} out {seg['out']}" + (f" → in {s[0]} out {s[1]}" if s else " ok"))
    return 0


def _check_files(files: list[Path], cfg: dict = DEFAULTS) -> int:
    """Explainer: each voice segment file is one cut; its edges must not clip the voice or keep a leftover sound."""
    if not files:
        print("no edit.json and no voice/segments/*.wav")
        return 1
    bad = 0
    for f in files:
        db = load_db(f)
        if not db:
            print(f"{f.name}: no audio")
            continue
        end = round(len(db) * HOP, 2)
        thr = _threshold(db, 0.0, end, cfg)
        s = tight(db, 0.0, end, cfg) or (0.0, end)
        notes = [f"đầu: cắt sau {s[0]}s (mẩu tiếng thừa)" if s[0] > 0 else "",
                 "đầu: giọng bị cụt, lấy sớm hơn trong bản gốc" if s[0] == 0 and db[0] >= thr else "",
                 f"đuôi: cắt tại {s[1]}s (mẩu tiếng thừa)" if s[1] < end else "",
                 "đuôi: giọng bị cụt, nới trong bản gốc" if s[1] >= end and db[-1] >= thr else ""]
        notes = [n for n in notes if n]
        bad += bool(notes)
        print(f"{f.name}: " + ("; ".join(notes) or "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

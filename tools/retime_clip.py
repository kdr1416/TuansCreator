#!/usr/bin/env python3
"""Retime a clip's transcript and edit cuts from the audio the transcript was made on to the media's played time.

ASR decodes audio by sample count; Remotion plays by timestamps (PTS). A file with dropped or padded audio
packets makes the two drift apart in steps (seen: −2.63 s over 409 s), so captions, accents
and cuts land on the wrong words. This cross-correlates `--ref` (audio in the transcript's time base: the old file
or its decoded wav) with the media edit.json plays, then maps every word, line and segment in/out. Raw times stay
in `raw_start`/`raw_end`; the transcript clip gets the media path, sha256 and duration it now matches
(lint_edit TRANSCRIPT_TIMEBASE compares that duration with the media).

    python -B -m tools.retime_clip --episode <id> --clip V1 --ref <old.mp4|old.wav>          # report only
    python -B -m tools.retime_clip --episode <id> --clip V1 --ref <old.mp4|old.wav> --apply
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SR = 8000
STEP, WIN, SEARCH, MIN_Q = 1.0, 2.0, 0.6, 0.8  # map every 1 s with a 2 s window, ±0.6 s around the last lag


def decode(path: Path):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(float)


def lag_map(ref, media) -> list[tuple[float, float]]:
    """[(ref time, media − ref lag)] where a 2 s window matches with normalised correlation > MIN_Q."""
    import numpy as np
    from numpy.fft import irfft, rfft
    out, prev = [], 0.0
    for t in np.arange(0, len(ref) / SR - WIN - 1, STEP):
        i = int(t * SR)
        x = ref[i:i + int(WIN * SR)]
        if np.sqrt((x ** 2).mean()) < 200:  # silence: nothing to match
            continue
        j0 = max(0, i + int((prev - SEARCH) * SR))
        y = media[j0:i + int((prev + SEARCH + WIN) * SR)]
        if len(y) < len(x):
            break
        n = 1 << int(np.ceil(np.log2(len(y) + len(x))))
        c = irfft(rfft(y, n) * np.conj(rfft(x, n)), n)[:len(y) - len(x) + 1]
        k = int(c.argmax())
        q = c[k] / (np.linalg.norm(x) * np.linalg.norm(y[k:k + len(x)]) + 1e-9)
        if q > MIN_Q:
            prev = (j0 + k - i) / SR
            out.append((round(float(t), 2), round(prev, 4)))
    return out


def mapper(ref, media, points: list[tuple[float, float]]):
    """t (ref) → t (media). Between two map points with different lags, pick the lag that matches t ±0.4 s best."""
    import numpy as np
    ts = [p[0] for p in points]

    def lag(t: float) -> float:
        k = bisect.bisect_right(ts, t)
        cands = {points[max(k - 1, 0)][1]} | ({points[k][1]} if k < len(points) else set())
        if len(cands) == 1:
            return cands.pop()
        i = int((t - 0.4) * SR)
        x = ref[max(i, 0):i + int(0.8 * SR)]
        best = None
        for d in cands:
            j = max(int((t - 0.4 + d) * SR), 0)
            y = media[j:j + len(x)]
            if len(y) < len(x):
                continue
            q = (x * y).sum() / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9)
            best = max(best or (q, d), (q, d))
        return best[1] if best else points[max(k - 1, 0)][1]

    return lambda t: round(t + lag(t), 3)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip()
    return round(float(out), 3)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--episode", required=True)
    p.add_argument("--clip", required=True)
    p.add_argument("--ref", required=True, help="audio/video in the transcript's current time base")
    p.add_argument("--apply", action="store_true")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ep = ROOT / "episodes" / a.episode
    edit_path = ep / "edit.json"
    edit = json.loads(edit_path.read_text(encoding="utf-8"))
    tr_path = ep / edit.get("transcript", "source/transcript.json")
    tr = json.loads(tr_path.read_text(encoding="utf-8"))
    clip = tr["clips"][a.clip]
    media = ep / (edit.get("media", {}).get(a.clip) or clip["media"])
    ref = Path(a.ref) if Path(a.ref).is_absolute() else ep / a.ref
    A, B = decode(ref), decode(media)
    points = lag_map(A, B)
    if not points:
        print("no matching audio between ref and media")
        return 1
    lags = [d for _, d in points]
    print(f"{len(points)} map points; lag {min(lags):+.3f} … {max(lags):+.3f} s")
    for (t0, d0), (t1, d1) in zip(points, points[1:]):
        if abs(d1 - d0) > 0.02:
            print(f"  step {t0:.0f}–{t1:.0f}s: {d0:+.3f} → {d1:+.3f}")
    new = mapper(A, B, points)
    for seg in (s for s in edit["segments"] if s["clip"] == a.clip):
        print(f"{seg['id']}: {seg['in']}–{seg['out']} → {new(seg['in'])}–{new(seg['out'])}")
    if not a.apply:
        return 0
    for w in clip.get("words", []) + clip.get("lines", []):
        w.setdefault("raw_start", w["start"])
        w.setdefault("raw_end", w["end"])
        w["start"], w["end"] = new(w["start"]), new(w["end"])
    clip.update(media=media.relative_to(ep).as_posix(), sha256=sha256(media), duration=probe_duration(media),
                time_base="pts", retimed_from=clip.get("sha256"))
    for seg in (s for s in edit["segments"] if s["clip"] == a.clip):
        seg["in"], seg["out"] = new(seg["in"]), new(seg["out"])
    tr_path.write_text(json.dumps(tr, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    edit_path.write_text(json.dumps(edit, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"retimed {tr_path.relative_to(ROOT)} and {edit_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Master the final audio onto a rendered video, keeping true peak <= -1 dBTP.

    Dual-bus mode (voice + SFX separated — recommended):
        python -B -m tools.master_audio \\
            --in <render.mp4> --voice <voice.wav> --sfx <sfx_mix.wav> \\
            --out <final.mp4>

    Legacy mode (pre-mixed voice+SFX, backward-compatible):
        python -B -m tools.master_audio \\
            --in <render.mp4> --sfx <combined.wav> --out <final.mp4> [--episode <id>]

Dual-bus: compressor on voice only; SFX bus bypass compressor to preserve transients.
Both buses are mixed, then alimiter applied. Target: −12 LUFS / ≤ −1 dBTP.
Each pass is measured with ebur128 (peak=true); if true peak > --max-tp the limiter
ceiling drops 0.04 and re-masters. Logs to <out>.master.json.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from videocreator_harness import settings

ROOT = Path(__file__).resolve().parents[1]

# --- filter definitions ---
_VOICE_COMPRESSOR = "acompressor=threshold=-22dB:ratio=2.5:attack=15:release=250:makeup=1"
_LIMITER = "alimiter=limit={limit:.2f}:attack=5:release=60:level=false"
_RESAMPLE = "aresample=48000"

# Dual-bus: compress voice, leave SFX dry, mix, then limit
DUAL_FILTER = (
    "[1:a]{compressor},volume={{volume}}dB[voice];"
    "[2:a]volume={{sfx_trim}}dB[sfx];"
    "[voice][sfx]amix=inputs=2:normalize=0[mix];"
    "[mix]{limiter},{resample}[out]"
).format(compressor=_VOICE_COMPRESSOR, limiter=_LIMITER, resample=_RESAMPLE)

# Legacy single-bus (unchanged from original)
LEGACY_CHAIN = (
    f"{_VOICE_COMPRESSOR},volume={{volume}}dB,{_LIMITER},{_RESAMPLE}"
)

STEP = 0.04


def _run_dual(src: Path, voice: Path, sfx: Path, out: Path,
              limit: float, volume: float, sfx_trim: float) -> None:
    filt = DUAL_FILTER.format(volume=volume, sfx_trim=sfx_trim, limit=limit)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-i", str(src), "-i", str(voice), "-i", str(sfx),
         "-filter_complex", filt,
         "-map", "0:v:0", "-map", "[out]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-shortest", "-movflags", "+faststart", str(out)],
        check=True,
    )


def _run_legacy(src: Path, sfx: Path, out: Path, limit: float, volume: float) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-i", str(src), "-i", str(sfx),
         "-map", "0:v:0", "-map", "1:a:0",
         "-af", LEGACY_CHAIN.format(volume=volume, limit=limit),
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-shortest", "-movflags", "+faststart", str(out)],
        check=True,
    )


def measure(path: Path) -> dict[str, float]:
    """Integrated loudness (LUFS), loudness range and true peak (dBTP) from ffmpeg ebur128."""
    err = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(path), "-vn", "-af",
         "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    ).stderr
    summary = err[err.rfind("Summary:"):]
    get = lambda pat: float(re.search(pat, summary, re.S).group(1))  # noqa: E731
    return {
        "lufs": get(r"I:\s+(-?[\d.]+) LUFS"),
        "lra": get(r"LRA:\s+(-?[\d.]+) LU"),
        "dbtp": get(r"True peak:.*?Peak:\s+(-?[\d.]+|-inf) dBFS"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--in", dest="src", required=True, type=Path)
    parser.add_argument("--voice", type=Path, default=None,
                        help="Voice-only WAV (dual-bus mode)")
    parser.add_argument("--sfx", required=True, type=Path,
                        help="SFX mix WAV (dual-bus) or voice+SFX mix WAV (legacy)")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--limit", type=float, default=0.75,
                        help="Starting alimiter ceiling (linear)")
    parser.add_argument("--volume", type=float, default=12.9,
                        help="Gain dB on voice bus (after compressor)")
    parser.add_argument("--sfx-trim", type=float, default=0.0,
                        help="Global dB trim on SFX bus (dual-bus only; SFX already group-normalised)")
    parser.add_argument("--max-tp", type=float, default=None,
                        help="True-peak ceiling (dBTP, default: master.peak_db of --episode, else the shared one)")
    parser.add_argument("--episode", default=None, help="Episode id: take its own numbers")
    args = parser.parse_args(argv)
    if args.max_tp is None:
        try:
            numbers = settings.for_episode(ROOT / "episodes" / args.episode) if args.episode else settings.load()
        except ValueError as error:
            parser.error(str(error))
        args.max_tp = numbers["master"]["peak_db"]

    dual = args.voice is not None
    inputs = {args.src, args.sfx}
    if dual:
        inputs.add(args.voice)
    if args.out.resolve() in {p.resolve() for p in inputs}:
        parser.error("--out must differ from the inputs")
    args.out.parent.mkdir(parents=True, exist_ok=True)

    passes, limit = [], args.limit
    while True:
        if dual:
            _run_dual(args.src, args.voice, args.sfx, args.out,
                      limit, args.volume, args.sfx_trim)
        else:
            _run_legacy(args.src, args.sfx, args.out, limit, args.volume)
        m = measure(args.out)
        passes.append({"limit": round(limit, 2), **m})
        if m["dbtp"] <= args.max_tp or limit - STEP < 0.1:
            break
        limit -= STEP

    ok = m["dbtp"] <= args.max_tp
    mode = "dual-bus" if dual else "legacy"
    chain = (DUAL_FILTER.format(volume=args.volume, sfx_trim=args.sfx_trim, limit=limit)
             if dual else LEGACY_CHAIN.format(volume=args.volume, limit=limit))
    report = {
        "mode": mode,
        "in": str(args.src), "voice": str(args.voice) if dual else None,
        "sfx": str(args.sfx), "out": str(args.out),
        "volumeDb": args.volume, "sfxTrimDb": args.sfx_trim if dual else None,
        "maxTp": args.max_tp, "chain": chain, "ok": ok, "passes": passes,
    }
    args.out.with_name(args.out.name + ".master.json").write_text(
        json.dumps(report, indent=1), encoding="utf-8"
    )
    print(
        f"{'OK' if ok else 'FAIL'} [{mode}] {args.out.name}: "
        f"{m['lufs']:.1f} LUFS, {m['dbtp']:.1f} dBTP, "
        f"limit {limit:.2f} ({len(passes)} pass{'es' if len(passes) > 1 else ''})"
    )
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())

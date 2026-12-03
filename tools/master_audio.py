#!/usr/bin/env python3
"""Master the final audio onto a rendered video, keeping true peak <= -1 dBTP.

    python -B -m tools.master_audio --in <render.mp4> --sfx <mix.wav> --out <final.mp4> [--limit 0.75]

Video is copied from --in, audio is --sfx (voice + SFX mix) through the house chain
(compressor, +12.9 dB, alimiter, 48 kHz, AAC 192k). Each pass is measured with ebur128 (peak=true);
while the true peak is above --max-tp the limiter ceiling drops by 0.04 (volume unchanged) and it
re-masters. Prints one line; every pass is logged in <out>.master.json.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CHAIN = ("acompressor=threshold=-22dB:ratio=2.5:attack=15:release=250:makeup=1,volume={volume}dB,"
         "alimiter=limit={limit:.2f}:attack=5:release=60:level=false,aresample=48000")
STEP = 0.04


def master(src: Path, sfx: Path, out: Path, limit: float, volume: float) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(sfx), "-map", "0:v:0", "-map", "1:a:0",
                    "-af", CHAIN.format(volume=volume, limit=limit), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)], check=True)


def measure(path: Path) -> dict[str, float]:
    """Integrated loudness (LUFS), loudness range and true peak (dBTP) from ffmpeg ebur128."""
    err = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-vn", "-af",
                          "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stderr
    summary = err[err.rfind("Summary:"):]
    get = lambda pat: float(re.search(pat, summary, re.S).group(1))  # noqa: E731
    return {"lufs": get(r"I:\s+(-?[\d.]+) LUFS"), "lra": get(r"LRA:\s+(-?[\d.]+) LU"),
            "dbtp": get(r"True peak:.*?Peak:\s+(-?[\d.]+|-inf) dBFS")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--in", dest="src", required=True, type=Path, help="Rendered video (render_scenes output)")
    parser.add_argument("--sfx", required=True, type=Path, help="Voice + SFX mix (wav)")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--limit", type=float, default=0.75, help="Starting alimiter ceiling (linear)")
    parser.add_argument("--volume", type=float, default=12.9, help="Gain in dB after the compressor")
    parser.add_argument("--max-tp", type=float, default=-1.0, help="True-peak ceiling (dBTP)")
    args = parser.parse_args(argv)
    if args.out.resolve() in (args.src.resolve(), args.sfx.resolve()):
        parser.error("--out must differ from the inputs")
    args.out.parent.mkdir(parents=True, exist_ok=True)

    passes, limit = [], args.limit
    while True:
        master(args.src, args.sfx, args.out, limit, args.volume)
        m = measure(args.out)
        passes.append({"limit": round(limit, 2), **m})
        if m["dbtp"] <= args.max_tp or limit - STEP < 0.1:
            break
        limit -= STEP
    ok = m["dbtp"] <= args.max_tp
    report = {"in": str(args.src), "sfx": str(args.sfx), "out": str(args.out), "volumeDb": args.volume,
              "maxTp": args.max_tp, "chain": CHAIN.format(volume=args.volume, limit=limit), "ok": ok,
              "passes": passes}
    args.out.with_name(args.out.name + ".master.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"{'OK' if ok else 'FAIL'} {args.out.name}: {m['lufs']:.1f} LUFS, {m['dbtp']:.1f} dBTP, "
          f"limit {limit:.2f} ({len(passes)} pass{'es' if len(passes) > 1 else ''})")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())

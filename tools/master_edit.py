#!/usr/bin/env python3
"""Dual-bus master for a footage-edit render: split voice/SFX stems from build/props.json, then master.

    python -B -m tools.master_edit --episode <id> --video <render.mp4> --out <draft.mp4> [--sfx-trim 3]

1. Voice stem: Remotion audio-only render of props with ``sfx: []`` (same cut fades as the video).
2. SFX stem: ffmpeg places every cue at its startFrame (startFrom, durationFrames, volume as the engine).
3. tools.master_audio dual-bus; ``--volume`` is found by re-mastering until the result is within
   ``--tol`` LU of ``--target`` (footage voice is already loud, the fixed 12.9 dB default overshoots).
Stems go to build/draft-voice.wav and build/draft-sfx.wav.
``--clean SEC``: de-room the voice stem from SEC on (footage voice; AI voice before it stays as is), Owner G4 19/12/2026.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from tools.master_audio import main as master_main, measure
from videocreator_harness import settings

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engines" / "remotion"
RATE = 48000


def sfx_graph(props: dict) -> tuple[list[str], str, float]:
    """ffmpeg inputs (paths under engines/remotion/public) and filter graph for the SFX-only stem."""
    fps, cues = props["fps"], props.get("sfx") or []
    dur = props["durationInFrames"] / fps
    srcs, parts = [], []
    for i, c in enumerate(cues, 1):
        srcs.append(c["src"])
        trim = f"atrim=start={(c.get('startFrom') or 0) / fps:.4f}"
        if c.get("durationFrames"):
            trim += f":duration={c['durationFrames'] / fps:.4f}"
        delay = round(c["startFrame"] / fps * 1000)
        parts.append(f"[{i}:a]{trim},asetpts=PTS-STARTPTS,aresample={RATE},aformat=channel_layouts=stereo,"
                     f"volume={c.get('volume', 1)},adelay={delay}:all=1[s{i}]")
    mix = "[0:a]" + "".join(f"[s{i}]" for i in range(1, len(cues) + 1))
    parts.append(f"{mix}amix=inputs={len(cues) + 1}:normalize=0:duration=first,atrim=0:{dur:.4f}[o]")
    return srcs, ";".join(parts), dur


def build_sfx(props: dict, out: Path, public: Path = ENGINE / "public") -> int:
    srcs, graph, dur = sfx_graph(props)
    args = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-t", f"{dur:.4f}",
            "-i", f"anullsrc=r={RATE}:cl=stereo"]
    for s in srcs:
        args += ["-i", str(public / s)]
    subprocess.run(args + ["-filter_complex", graph, "-map", "[o]", "-c:a", "pcm_s24le", str(out)], check=True)
    return len(srcs)


def build_voice(props: dict, build: Path, out: Path, serve: str = "src/index.ts") -> None:
    vp = build / "props-voice.json"
    vp.write_text(json.dumps({**props, "sfx": []}, ensure_ascii=False), encoding="utf-8")
    npx = shutil.which("npx") or "npx"
    log = build / "log" / "voice-stem.log"  # Remotion prints thousands of font lines
    log.parent.mkdir(exist_ok=True)
    out.unlink(missing_ok=True)  # Node 24 cannot copy onto an existing file when the path has Vietnamese marks
    with log.open("w", encoding="utf-8") as stream:
        code = subprocess.run([npx, "remotion", "render", serve, "Episode", str(out), f"--props={vp}", "--codec=wav",
                               "--log=error"], cwd=ENGINE, stdout=stream, stderr=subprocess.STDOUT).returncode
    if code:
        raise SystemExit(f"voice stem render failed (exit {code}), see {log}")


# room reverb: hum cut, de-noise, boxy 330 Hz down, 4.5 kHz presence, soft expander on the tails between words
DE_ROOM = ("highpass=f=90,afftdn=nr=14:nf=-40:tn=1,equalizer=f=180:t=q:w=1:g=-1.5,equalizer=f=330:t=q:w=1:g=-4,"
           "equalizer=f=4500:t=q:w=1.2:g=2.5,agate=threshold=0.04:ratio=3:attack=3:release=80:range=0.3:knee=3")


def clean_graph(start: float) -> str:
    """ffmpeg graph: [0:a] unchanged before ``start`` s, DE_ROOM after, joined sample-exact."""
    if start <= 0:
        return f"[0:a]{DE_ROOM}[o]"
    return (f"[0:a]asplit[a][b];[a]atrim=end={start},asetpts=PTS-STARTPTS[x];"
            f"[b]atrim=start={start},asetpts=PTS-STARTPTS,{DE_ROOM}[y];[x][y]concat=n=2:v=0:a=1[o]")


def next_volume(tries: list[tuple[float, float]], target: float) -> float:
    """Secant step on (volume dB, result LUFS); the compressor and limiter flatten the slope as gain rises."""
    (v1, l1), slope = tries[-1], 1.0
    if len(tries) > 1 and tries[-2][0] != v1:
        slope = min(1.0, max(0.2, (l1 - tries[-2][1]) / (v1 - tries[-2][0])))
    return round(v1 + (target - l1) / slope, 1)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--episode", required=True)
    p.add_argument("--video", required=True, type=Path, help="Remotion render (video is copied)")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--sfx-trim", type=float, default=0.0, help="dB on the SFX bus")
    p.add_argument("--volume", type=float, default=None, help="Fixed voice-bus dB (skips the search)")
    p.add_argument("--target", type=float, default=None, help="LUFS (default: master.lufs of the episode)")
    p.add_argument("--tol", type=float, default=0.5)
    p.add_argument("--clean", type=float, default=None, help="De-room the voice from this second on")
    p.add_argument("--bundle", type=Path, default=None, help="Bundle with this episode's media (render_edit); default src + public/")
    p.add_argument("--reuse-stems", action="store_true", help="Keep existing stems (props unchanged)")
    a = p.parse_args(argv)

    episode = ROOT / "episodes" / a.episode
    try:
        master = settings.for_episode(episode)["master"]
    except ValueError as error:
        p.error(str(error))
    target = master["lufs"] if a.target is None else a.target
    build = episode / "build"
    props = json.loads((build / "props.json").read_text(encoding="utf-8"))
    voice, sfx = build / "draft-voice.wav", build / "draft-sfx.wav"
    if not (a.reuse_stems and voice.exists() and sfx.exists()):
        build_voice(props, build, voice, str(a.bundle) if a.bundle else "src/index.ts")
        print(f"SFX stem: {build_sfx(props, sfx, (a.bundle or ENGINE) / 'public')} cues")
    if a.clean is not None:
        clean = build / "draft-voice-clean.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(voice), "-filter_complex", clean_graph(a.clean),
                        "-map", "[o]", "-c:a", "pcm_s24le", str(clean)], check=True)
        voice = clean
    v_lufs = measure(voice)["lufs"]
    print(f"voice stem {v_lufs:.1f} LUFS")

    common = ["--in", str(a.video), "--voice", str(voice), "--sfx", str(sfx), "--out", str(a.out),
              "--sfx-trim", str(a.sfx_trim), "--max-tp", str(master["peak_db"])]
    if a.volume is not None:
        return master_main(common + ["--volume", str(a.volume)])
    volume, code = round(target - v_lufs + 6, 1), 0  # compressor + limiter take ~6–9 LU off a loud voice
    tries: list[tuple[float, float]] = []
    for _ in range(5):
        code = master_main(common + ["--volume", str(volume)])
        tries.append((volume, measure(a.out)["lufs"]))
        if abs(tries[-1][1] - target) <= a.tol:
            break
        volume = next_volume(tries, target)
    print(f"voice bus {volume} dB")
    return code


if __name__ == "__main__":
    sys.exit(main())

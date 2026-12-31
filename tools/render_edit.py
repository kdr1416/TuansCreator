#!/usr/bin/env python3
"""Render a footage-edit episode to a mastered MP4 in one command, then check it against its sources.

    python -B -m tools.render_edit --episode <id> [--out output/draft-g4.mp4] [--sfx-trim 0] [--clean SEC]

build_edit -> own bundle with only this episode's media (byte-compared) -> chunks in parallel -> join ->
master_edit -> check_render. Stops at the first step that fails. Logs: episodes/<id>/build/log/.
An existing --out moves to build/history/, which holds one previous draft (every previous final stays). The temporary folder build/render/ is this tool's own and is removed on success.
"""

from __future__ import annotations

import argparse
import filecmp
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools import build_edit, check_render, clean_episode, machine, master_edit

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engines" / "remotion"
CHUNK, SPARE_GB = 250, 3.0  # more chunks than lanes: a slow one does not run alone at the end
CACHE = 1_000_000_000  # frame cache per lane; the default takes half of the free RAM, for each lane


class RenderError(RuntimeError):
    pass


def split_frames(total: int, size: int = CHUNK) -> list[tuple[int, int]]:
    """Inclusive frame ranges of about `size`, none much shorter than the others."""
    n = max(1, round(total / size))
    edges = [round(total * i / n) for i in range(n + 1)]
    return [(a, b - 1) for a, b in zip(edges, edges[1:])]


def bundle_engine(work: Path, log: Path) -> Path:
    """The Remotion bundle without media, in work/bundle."""
    public, bundle = work / "public", work / "bundle"
    shutil.copytree(ROOT / "brand" / "fonts", public / "brand" / "fonts")
    (public / "brand" / "components").mkdir()
    shutil.copyfile(ROOT / "brand" / "components" / "edopi-tokens.css", public / "brand" / "components" / "edopi-tokens.css")
    if remotion(["bundle", "src/index.ts", f"--out-dir={bundle}", f"--public-dir={public}", "--log=error"], log):
        raise RenderError(f"bundle failed, see {log}")
    return bundle


def put_media(episode: Path, media: dict[str, str], public: Path) -> None:
    """Copy the props media into `public` and prove every byte: a bundle can carry another episode's V1."""
    shutil.rmtree(public / "media", ignore_errors=True)
    for name, rel in media.items():
        target = public / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(episode / rel, target)
        filecmp.clear_cache()  # it trusts size and time, which two copies can share
        if not filecmp.cmp(episode / rel, target, shallow=False):
            raise RenderError(f"{name} differs from {rel}")


def need_space(episode: Path, media: dict[str, str], free: int) -> None:
    need = sum((episode / rel).stat().st_size for rel in media.values()) + SPARE_GB * 1e9
    if free < need:
        raise RenderError(f"disk: {free / 1e9:.1f} GB free, {need / 1e9:.1f} GB needed. Free some space, nothing was deleted.")


def frames_of(video: Path) -> int:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets", "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout
    return int(out.strip().strip(",") or 0)


def remotion(args: list[str], log: Path) -> int:
    with log.open("a", encoding="utf-8") as stream:
        return subprocess.run([shutil.which("npx") or "npx", "remotion", *args], cwd=ENGINE, stdout=stream,
                              stderr=subprocess.STDOUT).returncode


def render_chunk(bundle: Path, props: Path, out: Path, span: tuple[int, int], port: int, log: Path) -> None:
    want = span[1] - span[0] + 1
    # gl=angle draws on the GPU: the software renderer needs about 5 s for one lightleak frame
    for _ in range(2):  # one retry: a browser that dies once should not cost the other chunks
        code = remotion(["render", str(bundle), "Episode", str(out), f"--props={props}", f"--frames={span[0]}-{span[1]}", "--muted",
                         f"--port={port}", "--concurrency=2", "--gl=angle", f"--offthreadvideo-cache-size-in-bytes={CACHE}",
                         "--timeout=90000", "--log=error"], log)
        if code == 0 and out.is_file() and frames_of(out) == want:
            return
    raise RenderError(f"frames {span[0]}-{span[1]} failed twice, see {log}")


def join(parts: list[Path], out: Path) -> None:
    listing = out.with_suffix(".txt")
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", "-an", str(out)],
                   check=True)


def keep_old(out: Path, history: Path) -> None:
    if out.exists():
        history.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(out.stat().st_mtime))
        if not out.stem.startswith("final"):
            clean_episode.delete([p for p in history.iterdir() if re.fullmatch(re.escape(out.stem) + r"-\d{8}-\d{6}" + re.escape(out.suffix), p.name)])
        shutil.move(out, history / f"{out.stem}-{stamp}{out.suffix}")


def keep_stale(edit: Path, out: Path, began: float) -> None:
    """An edit saved while the render ran is not in the video: the video keeps the time the render began."""
    if edit.stat().st_mtime > began:
        os.utime(out, (began, began))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--episode", required=True)
    p.add_argument("--out", default="output/draft-g4.mp4", help="Relative to the episode folder")
    p.add_argument("--sfx-trim", type=float, default=0.0, help="dB on the SFX bus")
    p.add_argument("--clean", type=float, default=None, help="De-room the footage voice from this second on (master_edit)")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    episode = ROOT / "episodes" / a.episode
    build, work, out = episode / "build", episode / "build" / "render", episode / a.out
    log = build / "log" / "render.log"
    began = time.time()
    if code := build_edit.main(["--episode", a.episode]):
        return code
    props_path = build / "props.json"
    props = check_render.load(props_path)
    try:
        shutil.rmtree(work, ignore_errors=True)
        need_space(episode, props["media"], shutil.disk_usage(episode).free)
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("", encoding="utf-8")
        bundle = bundle_engine(work, log)
        put_media(episode, props["media"], bundle / "public")
        spans = split_frames(props["durationInFrames"])
        parts = [work / f"c{i:02d}.mp4" for i in range(len(spans))]
        print(f"rendering {props['durationInFrames']} frames in {len(spans)} chunks", flush=True)
        with ThreadPoolExecutor(int(machine.load()["lanes"])) as pool:
            jobs = [pool.submit(render_chunk, bundle, props_path, part, span, 3611 + 11 * i, log.with_name(f"render-c{i:02d}.log"))
                    for i, (part, span) in enumerate(zip(parts, spans))]
            for job in jobs:
                try:
                    job.result()
                except RenderError:
                    pool.shutdown(cancel_futures=True)
                    raise
        silent = work / "video.mp4"
        join(parts, silent)
        if frames_of(silent) != props["durationInFrames"]:
            raise RenderError("joined chunks do not add up to the timeline")
        out.parent.mkdir(parents=True, exist_ok=True)
        keep_old(out, build / "history")
        extra = ["--clean", str(a.clean)] if a.clean is not None else []
        if code := master_edit.main(["--episode", a.episode, "--video", str(silent), "--out", str(out), "--bundle", str(bundle),
                                     "--sfx-trim", str(a.sfx_trim), *extra]):
            raise RenderError(f"master_edit exit {code}")
        keep_stale(episode / "edit.json", out, began)
    except (RenderError, OSError, subprocess.CalledProcessError) as error:
        print(f"RENDER STOPPED: {error}")
        return 1
    print(f"{out} ({(time.time() - began) / 60:.1f} min)")
    code = check_render.main(["--episode", a.episode, "--video", a.out])
    if not code:
        shutil.rmtree(work, ignore_errors=True)
        clean_episode.delete(clean_episode.stale_temp())
    return code


if __name__ == "__main__":
    sys.exit(main())

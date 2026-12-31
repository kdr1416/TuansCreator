#!/usr/bin/env python3
"""Render explainer scenes (HTML + Kit) to MP4 with Chromium, frame by frame, then mux the voice track.

    pip install playwright && python -m playwright install chromium     # once; ffmpeg must be on PATH
    python -B -m tools.render_scenes --episode <id> [--scenes-dir DIR] [--out output/render-draft.mp4]
                                     [--only S05 [--only S06]] [--crf 12] [--jobs 4]

Scene order and lengths come from voice/segments/timeline.json; each scene is seeked with
window.__edopiSeek(f) + EDOPI.mediaReady(), so the render matches lint/check_seek exactly.
--jobs N renders N scenes at once (one Chromium per worker thread, longest scenes first); output is identical.
Final renders need the Owner's confirmation (core/rules/medical-release.md).
"""

from __future__ import annotations

import argparse
import queue
import functools
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from tools.range_http import RangeHandler

ROOT = Path(__file__).resolve().parents[1]
CHROMIUM_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                 "--autoplay-policy=no-user-gesture-required"]


def load_timeline(episode: Path) -> dict:
    data = json.loads((episode / "voice/segments/timeline.json").read_text(encoding="utf-8-sig"))
    total = sum(int(s["durationFrames"]) for s in data["scenes"])
    if total != int(data["totalFrames"]):
        raise ValueError(f"timeline.json: scenes sum to {total} frames, totalFrames is {data['totalFrames']}")
    return data


def scene_dirs(scenes_dir: Path, scene_ids: list[str]) -> dict[str, Path]:
    """Map S01 -> <scenes_dir>/S01-<name>/ (exactly one folder per scene, with index.html)."""
    found = {}
    for sid in scene_ids:
        matches = [p for p in sorted(scenes_dir.glob(f"{sid}*")) if (p / "index.html").is_file()
                   and (p.name == sid or p.name.startswith(f"{sid}-"))]
        if len(matches) != 1:
            raise FileNotFoundError(f"{sid}: expected one scene folder in {scenes_dir}, found {len(matches)}")
        found[sid] = matches[0]
    return found


class _QuietHandler(RangeHandler):  # Range (206) so <video> can seek
    def log_message(self, *args) -> None:  # no per-request log lines
        pass


class _Server(http.server.ThreadingHTTPServer):
    # Default listen backlog is 5: with --jobs, several Chromium pages loading scripts and seeking video at once
    # overflow it and get ERR_CONNECTION_REFUSED (missing script or video frame).
    request_queue_size = 128
    daemon_threads = True


def serve(root: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(root))
    server = _Server(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def render_scene(browser, url: str, expected: int, out: Path, crf: int) -> dict:
    page = browser.new_page(viewport={"width": 1080, "height": 1920})
    errors, external = [], []
    page.on("pageerror", lambda e: errors.append(str(e)[:200]))
    page.on("console", lambda m: errors.append(m.text[:200]) if m.type == "error" else None)
    page.on("request", lambda r: external.append(r.url) if not r.url.startswith("http://127.0.0.1") else None)
    page.goto(url, wait_until="load")
    try:  # under --jobs load a scene script can land late; fail with the page errors, not a bare TypeError
        page.wait_for_function("typeof window.__edopiSeek === 'function'", timeout=60000)
    except Exception as e:
        page.close()
        raise RuntimeError(f"{url}: scene never became seekable; page errors: {errors[:5]}") from e
    page.evaluate("document.fonts.ready")
    frames = page.evaluate("window.EDOPI_SCENE_TIMING.durationFrames")
    if frames != expected:
        page.close()
        raise ValueError(f"{url}: cues.json has {frames} frames, timeline.json expects {expected}")
    ffmpeg = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", "30", "-c:v", "png",
                               "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
                               "-pix_fmt", "yuv420p", "-r", "30", str(out)], stdin=subprocess.PIPE)
    started = time.time()
    for f in range(frames):
        page.evaluate("""async (f) => { window.__edopiSeek(f); await window.EDOPI.mediaReady();
                         await new Promise((r) => requestAnimationFrame(() => r())); }""", f)
        ffmpeg.stdin.write(page.screenshot(type="png"))
    ffmpeg.stdin.close()
    if ffmpeg.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {out.name}")
    page.close()
    return {"frames": frames, "errors": errors, "external_requests": len(external),
            "seconds": round(time.time() - started, 1)}


def probe(path: Path) -> dict:
    result = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                             "stream=codec_name,width,height,r_frame_rate,nb_read_frames:format=duration",
                             "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode", required=True)
    parser.add_argument("--scenes-dir", type=Path, default=None, help="Default: episodes/<id>/review/kit-v01-trials")
    parser.add_argument("--out", type=Path, default=None, help="Default: episodes/<id>/output/render-draft.mp4")
    parser.add_argument("--only", action="append", default=[], help="Render only these scene IDs (no audio)")
    parser.add_argument("--crf", type=int, default=12)
    parser.add_argument("--jobs", type=int, default=1, help="Scenes rendered in parallel (one Chromium each)")
    parser.add_argument("--keep-parts", action="store_true", help="Keep per-scene MP4s next to the output")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    episode = ROOT / "episodes" / args.episode
    timeline = load_timeline(episode)
    scenes = [s for s in timeline["scenes"] if not args.only or s["sceneId"] in args.only]
    if not scenes:
        parser.error("no scenes selected")
    dirs = scene_dirs(args.scenes_dir or episode / "review/kit-v01-trials", [s["sceneId"] for s in scenes])
    out = (args.out or episode / "output/render-draft.mp4").resolve()
    work = out.parent / f".{out.stem}-parts"
    work.mkdir(parents=True, exist_ok=True)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright is not installed: pip install playwright && python -m playwright install chromium",
              file=sys.stderr)
        return 1
    server, port = serve(ROOT)
    log = {"episode": args.episode, "scenes": {}}
    todo: queue.Queue = queue.Queue()
    for s in sorted(scenes, key=lambda s: -int(s["durationFrames"])):  # longest first balances the workers
        todo.put(s)
    failures: list[BaseException] = []
    lock = threading.Lock()
    started = time.time()

    def worker() -> None:
        try:
            with sync_playwright() as p:  # one Playwright + Chromium per thread (sync API is per-thread)
                browser = p.chromium.launch(args=CHROMIUM_ARGS)
                while not failures:
                    try:
                        s = todo.get_nowait()
                    except queue.Empty:
                        break
                    rel = dirs[s["sceneId"]].relative_to(ROOT).as_posix()
                    part = work / f"{s['sceneId']}.mp4"
                    stats = render_scene(browser, f"http://127.0.0.1:{port}/{rel}/index.html",
                                         int(s["durationFrames"]), part, args.crf)
                    with lock:
                        log["scenes"][s["sceneId"]] = {"dir": rel, **stats}
                        print(f"{s['sceneId']}: {stats['frames']} frames, {len(stats['errors'])} page errors, "
                              f"{stats['external_requests']} external requests, {stats['seconds']}s", flush=True)
                browser.close()
        except BaseException as exc:  # surface in the main thread
            failures.append(exc)

    try:
        threads = [threading.Thread(target=worker) for _ in range(max(1, min(args.jobs, len(scenes))))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        server.shutdown()
    if failures:
        raise failures[0]
    log["wall_seconds"] = round(time.time() - started, 1)
    log["jobs"] = len(threads)
    print(f"Rendered {len(scenes)} scene(s) in {log['wall_seconds']}s with {len(threads)} job(s).")

    if args.only:
        print(f"Preview parts in {work.relative_to(ROOT)} (no audio).")
        return 0
    listing = work / "list.txt"
    listing.write_text("".join(f"file '{s['sceneId']}.mp4'\n" for s in scenes), encoding="utf-8")
    video = work / "video.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(video)], check=True)
    voice = episode / timeline["voiceTrack"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(voice), "-map", "0:v:0",
                    "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    os.utime(out, (started, started))  # a scene saved while this ran is not in the video
    info = probe(out)
    frames = int(info["streams"][0].get("nb_read_frames", 0))
    log.update(output=out.relative_to(ROOT).as_posix(), sha256=sha256(out), probe=info,
               expected_frames=timeline["totalFrames"], frames=frames)
    (out.parent / f"{out.stem}.render-log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1),
                                                           encoding="utf-8")
    problems = sum(len(v["errors"]) + v["external_requests"] for v in log["scenes"].values())
    if not args.keep_parts and not problems:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Wrote {log['output']}: {frames}/{timeline['totalFrames']} frames, "
          f"{float(info['format']['duration']):.2f}s, sha256 {log['sha256'][:12]}…, {problems} page problem(s).")
    return 0 if frames == timeline["totalFrames"] and not problems else 2


if __name__ == "__main__":
    sys.exit(main())

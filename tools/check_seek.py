"""Dynamic seek determinism verifier (tools.check_seek) for programmatic video scenes.

Verifies that a scene's `window.__edopiSeek(frame)` produces identical SHA-256 frame
hashes across forward, backward, and seeded-random (with repeated visits) seek orders,
and reports which optional runtime globals (`paper`, `PIXI`, `THREE`, `p5`) were loaded.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import http.server
import json
import platform
import random
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from tools.range_http import RangeHandler


ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = Path(__file__).resolve().parent / "_check_seek_runner.mjs"
DEFAULT_FRAMES = (0, 25, 60, 95, 120, 149)
DEFAULT_SEED = 20261120


class _QuietHandler(RangeHandler):  # Range (206) so <video> can seek
    """Static file handler rooted at workspaceRoot, with /__scene__/ fallback for external dirs."""

    def __init__(self, *args: Any, workspace_root: Path, scene_dir: Path, **kwargs: Any) -> None:
        self._workspace_root = workspace_root
        self._scene_dir = scene_dir
        super().__init__(*args, directory=str(workspace_root), **kwargs)

    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        if clean.startswith("/__scene__/"):
            rel = clean[len("/__scene__/") :].lstrip("/")
            return str((self._scene_dir / rel).resolve())
        return super().translate_path(path)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


def _start_ephemeral_server(workspace_root: Path, scene_dir: Path) -> tuple[http.server.ThreadingHTTPServer, str]:
    handler = functools.partial(
        _QuietHandler,
        workspace_root=workspace_root,
        scene_dir=scene_dir,
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]

    try:
        rel_scene = scene_dir.resolve().relative_to(workspace_root.resolve())
        rel_url = rel_scene.as_posix().lstrip("/")
        scene_url = f"http://{host}:{port}/{rel_url}/index.html"
    except ValueError:
        scene_url = f"http://{host}:{port}/__scene__/index.html"

    return server, scene_url


def _build_orders(frames: list[int], seed: int) -> dict[str, list[int]]:
    forward = list(frames)
    backward = list(reversed(forward))
    rng = random.Random(seed)
    shuffled = list(forward)
    rng.shuffle(shuffled)
    if len(forward) >= 2:
        repeats = rng.sample(forward, 2)
        random_order = shuffled + repeats
    elif len(forward) == 1:
        random_order = shuffled + [forward[0], forward[0]]
    else:
        random_order = []
    return {
        "forward": forward,
        "backward": backward,
        "random": random_order,
    }


def _aggregate_runs(
    frames: list[int],
    runs: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, dict[str, Any]], list[int]]:
    buckets: dict[str, dict[int, list[str]]] = {
        "forward": {},
        "backward": {},
        "random": {},
    }
    for pass_name in ("forward", "backward", "random"):
        for entry in runs.get(pass_name, []):
            f = int(entry["frame"])
            buckets[pass_name].setdefault(f, []).append(str(entry["hash"]))

    hashes: dict[str, dict[str, Any]] = {}
    mismatched: list[int] = []
    for f in frames:
        fwd_list = buckets["forward"].get(f, [])
        bwd_list = buckets["backward"].get(f, [])
        rnd_list = buckets["random"].get(f, [])
        h_fwd = fwd_list[0] if fwd_list else ""
        h_bwd = bwd_list[0] if bwd_list else ""
        h_rnd = rnd_list[-1] if rnd_list else ""
        all_seen = fwd_list + bwd_list + rnd_list
        is_match = bool(fwd_list and bwd_list and rnd_list and len(set(all_seen)) == 1)
        hashes[str(f)] = {
            "forward": h_fwd,
            "backward": h_bwd,
            "random": h_rnd,
            "match": is_match,
        }
        if not is_match:
            mismatched.append(f)
    return hashes, mismatched


def _run_playwright_engine(
    scene_url: str,
    orders: dict[str, list[int]],
    width: int,
    height: int,
) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright  # type: ignore

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            browser_version = f"chromium-{browser.version}"
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(scene_url, wait_until="load")
            # Chromium reuses a will-change layer rastered at an older scale: same DOM, different edge pixels
            page.add_style_tag(content="*{will-change:auto!important}")

            has_seek = page.evaluate("() => typeof window.__edopiSeek === 'function'")
            if not has_seek:
                raise RuntimeError("WINDOW_EDOPI_SEEK_NOT_DEFINED")

            loaded_globals = page.evaluate(
                """() => ({
                    EDOPI: Boolean(window.EDOPI),
                    paper: Boolean(window.paper),
                    PIXI: Boolean(window.PIXI),
                    THREE: Boolean(window.THREE),
                    p5: Boolean(window.p5),
                })"""
            )

            def run_order(frame_list: list[int]) -> list[dict[str, Any]]:
                out: list[dict[str, Any]] = []
                for f in frame_list:
                    page.evaluate("(frame) => window.__edopiSeek(frame)", int(f))
                    png_bytes = page.screenshot(type="png")
                    digest = hashlib.sha256(png_bytes).hexdigest()
                    out.append({"frame": int(f), "hash": digest})
                return out

            runs = {
                "forward": run_order(orders["forward"]),
                "backward": run_order(orders["backward"]),
                "random": run_order(orders["random"]),
            }
            return {
                "engine": "playwright-chromium",
                "runtimeVersion": browser_version,
                "loadedGlobals": loaded_globals,
                "runs": runs,
            }
        finally:
            browser.close()


def _run_node_engine(
    scene_dir: Path,
    workspace_root: Path,
    orders: dict[str, list[int]],
    width: int,
    height: int,
) -> dict[str, Any]:
    payload = {
        "sceneDir": str(scene_dir.resolve()),
        "workspaceRoot": str(workspace_root.resolve()),
        "width": int(width),
        "height": int(height),
        "orders": orders,
    }
    proc = subprocess.run(
        ["node", str(RUNNER_PATH)],
        input=json.dumps(payload),
        cwd=str(workspace_root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    stdout = (proc.stdout or "").strip()
    if not stdout:
        raise RuntimeError(f"NODE_VERIFIER_NO_OUTPUT: {proc.stderr.strip()}")
    data = json.loads(stdout)
    if not data.get("ok"):
        raise RuntimeError(data.get("error", "NODE_VERIFIER_FAILED"))

    return {
        "engine": "node-dom-canvas-verifier",
        "runtimeVersion": f"node-{data.get('nodeVersion', 'unknown')}",
        "loadedGlobals": data["loadedGlobals"],
        "runs": data["runs"],
    }


def _failure_report(
    scene_dir: Path,
    frames: list[int],
    orders: dict[str, list[int]],
    seed: int,
    engine: str,
    runtime_version: str,
    error: str,
) -> dict[str, Any]:
    return {
        "sceneDir": str(scene_dir),
        "result": "fail",
        "engine": engine,
        "environment": {
            "platform": platform.platform(),
            "pythonVersion": platform.python_version(),
            "browserOrRuntimeVersion": runtime_version,
        },
        "seed": int(seed),
        "frames": frames,
        "orders": orders,
        "hashes": {},
        "mismatchedFrames": list(frames),
        "loadedGlobals": {
            "EDOPI": False,
            "paper": False,
            "PIXI": False,
            "THREE": False,
            "p5": False,
        },
        "error": error,
    }


def check_seek(
    scene_dir: Path | str,
    frames: list[int] | tuple[int, ...] = DEFAULT_FRAMES,
    *,
    seed: int = DEFAULT_SEED,
    width: int = 1080,  # the full stage: a smaller viewport only checks its top-left corner
    height: int = 1920,
    mode: str = "auto",
) -> dict[str, Any]:
    """Verify forward, backward, and seeded-random seek determinism for a scene."""
    resolved_scene = Path(scene_dir).resolve()
    frame_list = [int(f) for f in frames]
    orders = _build_orders(frame_list, int(seed))

    if not resolved_scene.is_dir() or not (resolved_scene / "index.html").is_file():
        return _failure_report(
            resolved_scene,
            frame_list,
            orders,
            seed,
            "node-dom-canvas-verifier",
            "unavailable",
            f"Scene directory or index.html not found: {resolved_scene}",
        )

    engine_result: dict[str, Any] | None = None

    if mode in ("auto", "playwright"):
        playwright_available = False
        try:
            import importlib.util
            playwright_available = importlib.util.find_spec("playwright") is not None
        except Exception:
            playwright_available = False

        if not playwright_available:
            if mode == "playwright":
                return _failure_report(
                    resolved_scene,
                    frame_list,
                    orders,
                    seed,
                    "playwright-chromium",
                    "unavailable",
                    "Playwright Python package is not installed.",
                )
        else:
            server, scene_url = _start_ephemeral_server(ROOT, resolved_scene)
            try:
                engine_result = _run_playwright_engine(scene_url, orders, width, height)
            except (ImportError, OSError) as exc:
                if mode == "playwright":
                    return _failure_report(
                        resolved_scene,
                        frame_list,
                        orders,
                        seed,
                        "playwright-chromium",
                        "unavailable",
                        str(exc),
                    )
                engine_result = None
            except Exception as exc:
                return _failure_report(
                    resolved_scene,
                    frame_list,
                    orders,
                    seed,
                    "playwright-chromium",
                    "error",
                    str(exc),
                )
            finally:
                server.shutdown()
                server.server_close()

    if engine_result is None:
        try:
            engine_result = _run_node_engine(resolved_scene, ROOT, orders, width, height)
        except Exception as exc:
            return _failure_report(
                resolved_scene,
                frame_list,
                orders,
                seed,
                "node-dom-canvas-verifier",
                "error",
                str(exc),
            )

    hashes, mismatched = _aggregate_runs(frame_list, engine_result["runs"])
    passed = bool(frame_list) and len(mismatched) == 0

    return {
        "sceneDir": str(resolved_scene),
        "result": "pass" if passed else "fail",
        "engine": engine_result["engine"],
        "environment": {
            "platform": platform.platform(),
            "pythonVersion": platform.python_version(),
            "browserOrRuntimeVersion": engine_result["runtimeVersion"],
        },
        "seed": int(seed),
        "frames": frame_list,
        "orders": orders,
        "hashes": hashes,
        "mismatchedFrames": mismatched,
        "loadedGlobals": engine_result["loadedGlobals"],
    }


def _parse_frames(raw: str) -> list[int]:
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    return [int(p) for p in parts]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -B -m tools.check_seek",
        description="Verify forward/backward/random seek determinism for an EDOPI HTML scene.",
    )
    parser.add_argument("--scene-dir", required=True, help="Path to scene directory containing index.html")
    parser.add_argument(
        "--frames",
        default=",".join(str(f) for f in DEFAULT_FRAMES),
        help="Comma-separated frame indices to verify (default: 0,25,60,95,120,149)",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="RNG seed for random seek order")
    parser.add_argument("--width", type=int, default=1080, help="Viewport width (default: %(default)s)")
    parser.add_argument("--height", type=int, default=1920, help="Viewport height (default: %(default)s)")
    parser.add_argument(
        "--mode",
        choices=("auto", "playwright", "node"),
        default="auto",
        help="Verification engine mode (default: auto)",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="Print JSON report")
    args = parser.parse_args(argv)

    try:
        frames = _parse_frames(args.frames)
    except ValueError as exc:
        print(f"Invalid --frames value: {exc}", file=sys.stderr)
        return 2

    report = check_seek(
        Path(args.scene_dir),
        frames=frames,
        seed=args.seed,
        width=args.width,
        height=args.height,
        mode=args.mode,
    )

    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        status = report["result"].upper()
        print(
            f"[{status}] {report['sceneDir']} "
            f"(engine={report['engine']}, mismatched={report['mismatchedFrames']})"
        )
        if report.get("error"):
            print(f"  error: {report['error']}", file=sys.stderr)

    return 0 if report["result"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())

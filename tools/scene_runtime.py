"""Runtime scene checks in Chromium, called by tools.lint_scene (skip with --no-runtime).

MOTION_PAST_HOLD   with every <video> hidden (footage may run through the hold, overlays may not):
                   the step HOLD-1 -> HOLD must be eased out (small, or < half of HOLD-2 -> HOLD-1);
                   a move still at speed there is cut by `Math.min(frame, HOLD)`. HOLD and the last
                   frame must match.
FOOTAGE_TOO_SHORT  the time each evidenceVideo is asked for (startSec + elapsed x rate, recorded from
                   el.atFrame) must fit the file (ffprobe) while the clip is on screen; past the end the
                   kit clamps it and the footage freezes. From the first frame past the end, the clip is
                   checked at a few frames: faded out (<5%) or under an opaque footage band is fine.
Frames are seeked like tools.render_scenes: window.__edopiSeek(f) + EDOPI.mediaReady().
"""

from __future__ import annotations

import io
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
PIXEL_TOL = 12      # max channel difference treated as noise (AA, swiftshader)
CHANGED_MAX = 200   # changed pixels allowed between HOLD and the last frame
STEP_MIN = 300      # motion energy (sum of |diff|/255) of the last step that counts as moving
EASE_RATIO = 0.5    # last step >= this x the step before = not easing out = cut

# Wrap EDOPI.blocks.evidenceVideo before the scene runs: record each clip's latest requested time.
_INIT_JS = """(() => {
  const rec = []; window.__edopiVideoLog = rec; let api;
  Object.defineProperty(window, "EDOPI", { configurable: true, get() { return api; }, set(v) {
    api = v; const b = v && v.blocks;
    if (!b || typeof b.evidenceVideo !== "function" || b.evidenceVideo.__logged) return;
    const orig = b.evidenceVideo;
    b.evidenceVideo = function (opts) {
      const el = orig.apply(this, arguments), o = opts || {};
      const r = { assetId: String(o.assetId || ""), startSec: Number(o.startSec || 0),
                  rate: Number(o.playbackRate || 1), fps: Math.max(1, Number(o.fps || 30)), maxT: 0, lastT: 0, el };
      rec.push(r);
      const at = el.atFrame;
      el.atFrame = function (frame, startFrame) {
        const dt = Math.max(0, (Number(frame) || 0) - (Number(startFrame) || 0)) / r.fps;
        r.lastT = r.startSec + dt * r.rate; r.maxT = Math.max(r.maxT, r.lastT);
        return at.apply(this, arguments);
      };
      return el;
    };
    b.evidenceVideo.__logged = true;
  } });
})();"""

_SEEK_JS = """async (f) => { window.__edopiSeek(f); await window.EDOPI.mediaReady();
  await new Promise((r) => requestAnimationFrame(() => r())); }"""

_VIDEOS_JS = """() => (window.__edopiVideoLog || []).map((r) => ({ assetId: r.assetId, maxT: r.maxT,
  fps: r.fps, src: r.el.video ? (r.el.video.currentSrc || r.el.video.getAttribute("src") || "") : "" }))"""

# Is clip i on screen: not faded out, and not under an opaque footage band at 5 sample points.
_VISIBLE_JS = """(i) => {
  const fig = window.__edopiVideoLog[i].el, BAND = ".edopi-evidence-media.is-video, .foot-band, #bg";
  const alpha = (e) => { let o = 1; for (; e && e.nodeType === 1; e = e.parentElement) {
    const cs = getComputedStyle(e); if (cs.display === "none" || cs.visibility === "hidden") return 0;
    o *= Number(cs.opacity); } return o; };
  if (alpha(fig) < 0.05) return false;
  const b = fig.getBoundingClientRect();
  for (const [fx, fy] of [[.5, .5], [.25, .25], [.75, .25], [.25, .75], [.75, .75]]) {
    const x = b.left + b.width * fx, y = b.top + b.height * fy;
    if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
    for (const e of document.elementsFromPoint(x, y)) {
      if (fig.contains(e)) return true;
      const band = e.closest(BAND);
      if (band && !band.contains(fig) && alpha(e) >= 0.99) break;
    }
  }
  return false; }"""


def _ffprobe_seconds(path: Path) -> float | None:
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                              "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
        return float(out.stdout.strip())
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None


def _src_path(src: str, scene_dir: Path) -> Path:
    p = unquote(urlparse(src).path)
    return ROOT / p.lstrip("/") if p.startswith("/") else scene_dir / p


def _diff(a: bytes, b: bytes) -> tuple[int, float, tuple[int, int, int, int] | None]:
    """(changed pixels, motion energy, bounding box) between two PNG frames."""
    import numpy as np
    from PIL import Image

    x = np.asarray(Image.open(io.BytesIO(a)).convert("RGB"), dtype=np.int16)
    y = np.asarray(Image.open(io.BytesIO(b)).convert("RGB"), dtype=np.int16)
    d = np.abs(x - y).max(axis=2)
    d[d <= PIXEL_TOL] = 0
    n = int(np.count_nonzero(d))
    if not n:
        return 0, 0.0, None
    ys, xs = np.nonzero(d)
    return n, float(d.sum()) / 255, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def check_scene(scene_dir: Path, hold: int, duration: int) -> tuple[list[dict], list[dict]]:
    """Return (blockers, warnings) for one scene folder with index.html."""
    scene_dir = Path(scene_dir).resolve()
    try:
        rel = scene_dir.relative_to(ROOT).as_posix()
        from playwright.sync_api import sync_playwright

        from tools.render_scenes import CHROMIUM_ARGS, serve
    except (ValueError, ImportError) as exc:
        return [], [{"code": "RUNTIME_CHECK_SKIPPED", "file": "index.html", "detail": str(exc)}]

    blockers: list[dict] = []
    frames = sorted({max(0, hold - 2), max(0, hold - 1), hold, duration - 1})
    server, port = serve(ROOT)
    server.handle_error = lambda *a: None  # Chromium dropping a video stream on close is not an error
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=CHROMIUM_ARGS)
            page = browser.new_page(viewport={"width": 1080, "height": 1920})
            page.add_init_script(_INIT_JS)
            page.goto(f"http://127.0.0.1:{port}/{rel}/index.html", wait_until="load")
            page.wait_for_function("typeof window.__edopiSeek === 'function'", timeout=30000)
            page.evaluate("document.fonts.ready")
            page.add_style_tag(content="video { visibility: hidden !important; }")
            shots = {}
            for f in frames:
                page.evaluate(_SEEK_JS, f)
                shots[f] = page.screenshot(type="png")
            blockers += _footage(page, scene_dir, duration, hold)
            browser.close()
    except Exception as exc:  # scene load errors belong to check_seek; do not block here
        return [], [{"code": "RUNTIME_CHECK_SKIPPED", "file": "index.html", "detail": str(exc)[:300]}]
    finally:
        server.shutdown()

    if hold >= 2:
        _, e1, _ = _diff(shots[hold - 2], shots[hold - 1])
        _, e2, box = _diff(shots[hold - 1], shots[hold])
        if e2 > STEP_MIN and e2 >= EASE_RATIO * e1:
            blockers.append({"code": "MOTION_PAST_HOLD", "file": "index.html",
                             "detail": f"still moving at full speed into HOLD={hold} (step {e2:.0f} vs {e1:.0f} "
                                       f"before), box {box}: end every move by holdStartFrame (Math.min(end, HOLD))."})
    if duration - 1 > hold:
        n, _, box = _diff(shots[hold], shots[duration - 1])
        if n > CHANGED_MAX:
            blockers.append({"code": "MOTION_PAST_HOLD", "file": "index.html",
                             "detail": f"hold not still: frames {hold} and {duration - 1} differ in {n} px, box {box}."})
    return blockers, []


def _footage(page, scene_dir: Path, duration: int, hold: int) -> list[dict]:
    """FOOTAGE_TOO_SHORT for each clip that runs out while on screen (page seeked to the last frame)."""
    out = []
    for i, v in enumerate(page.evaluate(_VIDEOS_JS)):
        path = _src_path(v["src"], scene_dir)
        dur = _ffprobe_seconds(path)
        if dur is None:
            out.append({"code": "FOOTAGE_TOO_SHORT", "file": "index.html",
                        "detail": f"{v['assetId']}: cannot read duration of {path}."})
            continue
        end = dur - 1 / v["fps"] + 1e-3
        if v["maxT"] <= end:
            continue
        lo, hi = 0, duration - 1  # first frame asking past the end (requested time grows with frame)
        while lo < hi:
            mid = (lo + hi) // 2
            page.evaluate(_SEEK_JS, mid)
            if page.evaluate("(i) => window.__edopiVideoLog[i].lastT", i) > end:
                hi = mid
            else:
                lo = mid + 1
        for f in sorted({lo, (lo + duration - 1) // 2, max(lo, min(hold, duration - 1)), duration - 1}):
            page.evaluate(_SEEK_JS, f)
            if page.evaluate(_VISIBLE_JS, i):
                out.append({"code": "FOOTAGE_TOO_SHORT", "file": "index.html",
                            "detail": f"{v['assetId']}: {path.name} is {dur:.2f}s but the scene asks for up to "
                                      f"{v['maxT']:.2f}s; it freezes from frame {lo} and is on screen at frame {f}. "
                                      f"Lower startSec, slow it, or use a longer clip."})
                break
    return out

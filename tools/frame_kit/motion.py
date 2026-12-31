"""B-roll động từ hình học của frame_kit: mỗi khung là một SVG theo giây t, chụp bằng Chrome, ghép MP4 1080x1920 30 fps.

    from tools.frame_kit.motion import ease, mix, pop, main
    if __name__ == "__main__":
        main({"BR1": (ham_ve_theo_giay, so_giay)}, Path(__file__).parent)

`file.py` dựng mọi clip; `file.py BR1 0.5 3 8` chỉ chụp vài mốc giây vào _still_BR1.jpg.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from tools.frame_kit import CSS, DEFS
from tools.frame_kit.front import FX

FPS, TAIL, WORKERS = 30, 12, 8  # TAIL: khung dư để build không đọc quá cuối clip


def ease(t: float, a: float, b: float) -> float:
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def mix(a, b, u: float):
    return tuple(x + (y - x) * u for x, y in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * u


def fade(o: float, s: str, tr: str = "") -> str:
    return "" if o <= .004 else f'<g opacity="{min(o, 1):.3f}" transform="{tr}">{s}</g>'


def pop(t: float, a: float, x: float, y: float, s: str) -> str:
    """Hiện nảy nhẹ quanh (x, y) từ giây a, xong sau 0,27 s."""
    u = min(1, max(0, (t - a) / .27))
    k = max(1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2, .01)
    return fade(ease(t, a, a + .1), s, f"translate({x} {y}) scale({k:.3f}) translate({-x} {-y})")


def shoot(job) -> None:
    from playwright.sync_api import sync_playwright

    from tools.illustration_steps import CHROME

    draw, items, page, wid = job
    html = page.parent / f"{page.name}_{wid}.html"
    html.write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body class="canvas"><div id="r"></div>', encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        tab = browser.new_page(viewport={"width": 1080, "height": 1920})
        tab.goto(html.as_uri())
        for i, t in items:
            svg = f'<svg class="stage" viewBox="0 0 1080 1200">{DEFS.replace("</defs>", FX + "</defs>")}{draw(t)}</svg>'
            tab.evaluate("s => { document.getElementById('r').innerHTML = s; return document.fonts.load('700 40px BVP', 'ớ') }", svg)
            tab.screenshot(path=str(page.parent / f"{page.name}_{i:04d}.jpg"), type="jpeg", quality=95)
        browser.close()


def main(clips: dict, out: Path, argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    names = [a for a in argv if a in clips] or list(clips)
    seconds = [float(a) for a in argv if a not in clips]
    todo = {n: list(enumerate(seconds or [i / FPS for i in range(round(clips[n][1] * FPS) + TAIL)])) for n in names}
    with tempfile.TemporaryDirectory() as tmp:
        jobs = [(clips[n][0], items[w::WORKERS], Path(tmp) / n, w) for n, items in todo.items() for w in range(WORKERS) if items[w::WORKERS]]
        with ProcessPoolExecutor(WORKERS) as pool:
            list(pool.map(shoot, jobs))
        for n, items in todo.items():
            if seconds:
                from PIL import Image

                board = Image.new("RGB", (270 * len(items), 480), "white")
                for i, _ in items:
                    with Image.open(Path(tmp) / f"{n}_{i:04d}.jpg") as shot:
                        board.paste(shot.resize((270, 480)), (270 * i, 0))
                board.save(out / f"_still_{n}.jpg", quality=88)
                continue
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(Path(tmp) / f"{n}_%04d.jpg"), "-an",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "14", "-g", "15",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-movflags", "+faststart", str(out / f"{n}.mp4")], check=True)
            print(n, len(items), "khung")

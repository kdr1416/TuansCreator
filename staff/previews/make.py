#!/usr/bin/env python3
"""Draw the sample clips of the page: one per effect of the library, two per first-visit question. Runs on the Owner's machine only.

    python -B -m staff.previews.make [--sheet sheet.png]

Everything in them is made here: a drawn person in a drawn room, four drawn pictures, three synthesised sounds. The real Episode
composition plays them, so a clip shows what a video will show.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from desk.library.items import PREVIEWS, SHARED
from desk.onboard.taste import CLIPS, PAIRS
from tools.render_edit import bundle_engine, remotion
from videocreator_harness.profile import STYLE_EFFECTS

ROOT = Path(__file__).resolve().parents[2]
FPS, W, H, LOOP = 30, 540, 960, 120  # the drawn footage repeats every LOOP frames
EFFECT_SEC, LANES, GROUP = 2.6, 5, 400
TEXTS = {"mark": "Chườm *lạnh*", "sparkle": "Tên *sản phẩm*", "burst": "*6 tháng*", "spam": "Sưng", "drop": "Nghỉ *đủ giấc*", "reveal": "Uống *đủ nước*",
         "stamp": "*Đúng giờ*", "snap": "Đi bộ *nhẹ nhàng*", "highlight": "Tái khám *đúng hẹn*", "countup": "85%", "stone": "*Nặng*", "warp": "Bị *lệch*",
         "press": "Đang *căng*", "swell": "Còn *sưng*", "slam": "Ngủ *đủ giấc*", "pop": "Uống *đủ nước*", "mask": "Ăn *đúng bữa*",
         "marker": "Vết sẹo *mờ dần*", "underline": "Da *mềm hơn*", "stack": "Nghỉ *thật đủ*"}
ENTER = {"iris": {"enter": "iris"}, "push": {"enter": "push"}, "enter-pop": {"enter": "pop"}, "split": {"enter": "split"}, "fade": {"fadeIn": True}}


def room(draw: ImageDraw.ImageDraw, s: int) -> None:
    def box(x0, y0, x1, y1, fill, r=0):
        draw.rounded_rectangle([v * s for v in (x0, y0, x1, y1)], r * s, fill)

    box(0, 0, W, H, "#E9DFD0")
    box(0, 760, W, H, "#C9AF8E")
    box(36, 90, 196, 330, "#FFFFFF", 6)
    box(46, 100, 112, 320, "#A9D6EE")
    box(120, 100, 186, 320, "#BFE2F3")
    for x, y, r in ((70, 300, 34), (150, 308, 40)):
        draw.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], "#7DB88A")
    box(46, 320, 186, 330, "#FFFFFF")
    box(372, 200, 520, 210, "#8A6242")
    for x, h, fill in ((384, 62, "#C0563F"), (404, 74, "#2F6F8F"), (424, 56, "#E0A93B"), (446, 68, "#4E7F5B")):
        box(x, 200 - h, x + 16, 200, fill, 2)
    box(430, 640, 500, 770, "#B9583D", 10)
    for angle in range(-60, 61, 24):
        x, y = 465 + 78 * math.sin(math.radians(angle)), 640 - 120 * math.cos(math.radians(angle))
        draw.line([465 * s, 650 * s, x * s, y * s], "#3E7D55", 12 * s)
        draw.ellipse([(x - 17) * s, (y - 26) * s, (x + 17) * s, (y + 26) * s], "#4F9B6B")


def person(draw: ImageDraw.ImageDraw, s: int, t: float) -> None:
    """Head and shoulders of a drawn person who talks; t runs from 0 to 1 over the loop."""
    turn = 2 * math.pi * t
    x, y = 270 + 7 * math.sin(turn), 5 * math.sin(2 * turn)

    def oval(cx, cy, rx, ry, fill):
        draw.ellipse([(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s], fill)

    oval(x, 420 + y, 116, 132, "#33261F")
    draw.rounded_rectangle([(x - 190) * s, (620 + y) * s, (x + 190) * s, (H + 80) * s], 90 * s, "#2C8A62")
    draw.rounded_rectangle([(x - 38) * s, (520 + y) * s, (x + 38) * s, (650 + y) * s], 30 * s, "#E3AD87")
    draw.polygon([(v * s) for v in (x - 62, 620 + y, x + 62, 620 + y, x, 712 + y)], "#F4F4F0")
    oval(x, 440 + y, 88, 112, "#F0BE99")
    draw.pieslice([(x - 98) * s, (308 + y) * s, (x + 98) * s, (500 + y) * s], 180, 360, "#33261F")
    blink = 2 if 0.47 < t < 0.51 else 10
    for side in (-1, 1):
        oval(x + side * 36, 446 + y, 9, blink, "#2A211C")
        draw.line([(x + side * 52) * s, (420 + y) * s, (x + side * 22) * s, (417 + y) * s], "#33261F", 6 * s)
        oval(x + side * 54, 484 + y, 15, 9, "#EBA68B")
    oval(x, 506 + y, 25, 4 + 11 * abs(math.sin(turn * 5) * math.sin(turn * 2 + 1)), "#8E3B38")
    lift = 26 * math.sin(turn * 2)
    for side in (-1, 1):
        draw.line([(x + side * 165) * s, (880 + y) * s, (x + side * 112) * s, (800 + y - side * lift) * s], "#24734F", 56 * s)
        oval(x + side * 104, 786 + y - side * lift, 30, 32, "#F0BE99")


def picture(n: int) -> Image.Image:
    """Four things that need no words: a bed at night, a glass of water, shoes, a calendar."""
    back = ("#23395B", "#F2C14E", "#8CC7A1", "#E98A6D")[n]
    image = Image.new("RGB", (W * 2, H * 2), back)
    draw = ImageDraw.Draw(image)
    if n == 0:
        draw.ellipse([660, 220, 900, 460], "#FFF1C1")
        draw.ellipse([600, 190, 830, 420], back)
        draw.rounded_rectangle([140, 1060, 940, 1340], 60, "#F4F4F0")
        draw.rounded_rectangle([190, 960, 480, 1120], 60, "#FFFFFF")
        draw.rounded_rectangle([420, 1040, 940, 1340], 60, "#5E8FC9")
        draw.rectangle([140, 1320, 180, 1440], "#8A6242")
        draw.rectangle([900, 1320, 940, 1440], "#8A6242")
    elif n == 1:
        draw.polygon([330, 560, 750, 560, 690, 1420, 390, 1420], "#FFFFFF")
        draw.polygon([366, 780, 714, 780, 672, 1390, 408, 1390], "#5DB5E3")
        draw.ellipse([366, 750, 714, 810], "#8FD0F0")
    elif n == 2:
        for x, y in ((180, 760), (380, 1060)):
            draw.rounded_rectangle([x, y, x + 260, y + 190], 70, "#F4F4F0")
            draw.rounded_rectangle([x, y + 90, x + 480, y + 220], 80, "#F4F4F0")
            draw.rounded_rectangle([x, y + 190, x + 480, y + 240], 24, "#D2503C")
    else:
        draw.rounded_rectangle([200, 560, 880, 1300], 50, "#FFFFFF")
        draw.rounded_rectangle([200, 560, 880, 740], 50, "#B23A2E")
        for i in range(12):
            x, y = 270 + i % 4 * 145, 800 + i // 4 * 150
            draw.rounded_rectangle([x, y, x + 100, y + 100], 18, "#1B8556" if i == 6 else "#E6E6E0")
    return image


def bottle() -> Image.Image:
    image = Image.new("RGBA", (600, 900), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([220, 40, 380, 190], 24, "#1B8556")
    draw.rounded_rectangle([130, 180, 470, 860], 80, "#F7F7F2")
    draw.rounded_rectangle([130, 420, 470, 680], 0, "#9AD0B2")
    draw.ellipse([250, 500, 350, 600], "#1B8556")
    return image


def sound(path: Path, kind: str) -> None:
    rate = 48000
    t = np.arange(int(rate * {"pop": 0.16, "whoosh": 0.4, "thud": 0.6}[kind])) / rate
    if kind == "pop":
        x = np.sin(2 * np.pi * np.cumsum(420 + 500 * np.exp(-t / 0.02)) / rate) * np.exp(-t / 0.035)
    elif kind == "thud":
        x = np.tanh(2 * np.sin(2 * np.pi * np.cumsum(48 + 60 * np.exp(-t / 0.05)) / rate) * np.exp(-t / 0.16))
    else:
        noise = np.convolve(np.random.default_rng(3).standard_normal(len(t)), np.ones(12) / 12, "same")
        x = noise * np.sin(np.pi * t / t[-1]) ** 2
    x *= np.minimum(1, t / 0.003) * np.minimum(1, (t[-1] - t) / 0.02)
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes((x / np.abs(x).max() * 0.7 * 32767).astype("<i2").tobytes())


def draw_media(folder: Path) -> None:
    folder.mkdir(parents=True)
    still = Image.new("RGB", (W * 2, H * 2))
    room(ImageDraw.Draw(still), 2)
    encode = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i",
                               "anullsrc=r=48000:cl=stereo", "-shortest", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "12", "-g", "10", "-c:a", "aac", str(folder / "loop.mp4")],
                              stdin=subprocess.PIPE)
    for f in range(LOOP):
        frame = still.copy()
        person(ImageDraw.Draw(frame), 2, f / LOOP)
        encode.stdin.write(frame.resize((W, H), Image.LANCZOS).tobytes())
    encode.stdin.close()
    if encode.wait():
        raise RuntimeError("ffmpeg could not write the drawn footage")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "3", "-i", str(folder / "loop.mp4"), "-c", "copy", str(folder / "V1.mp4")], check=True)
    for n in range(4):
        picture(n).save(folder / f"P{n}.png")
    picture(1).crop((0, 600, W * 2, 600 + W * 9 // 8)).save(folder / "wide.png")
    bottle().save(folder / "bottle.png")
    for kind in ("pop", "whoosh", "thud"):
        sound(folder / f"{kind}.wav", kind)


class Clip:
    """One sample, its times in seconds from its own start."""

    def __init__(self, file: str, sec: float):
        self.file, self.frames, self.overlays, self.sfx, self.cuts, self.trans = file, round(sec * FPS), [], [], [(0.0, 1.0)], None

    def add(self, kind: str, at: float, sec: float, sfx: str | None = None, **more) -> "Clip":
        self.overlays.append({"type": kind, "startFrame": round(at * FPS), "durationFrames": round(sec * FPS), **more})
        if sfx:
            self.sfx.append({"src": f"media/{sfx}.wav", "startFrame": round(at * FPS), "volume": 0.9})
        return self


def effect_clip(name: str) -> Clip:
    clip = Clip(f"{PREVIEWS}/{name}.mp4", EFFECT_SEC)
    if name in ("punch", "whip", "flash"):
        clip.cuts, clip.trans = [(0.0, 1.0), (1.3, 1.15)], name
        return clip
    if name in ENTER:
        return clip.add("broll", 0.7, 1.6, src="media/P1.png", **ENTER[name])
    if name == "circle":
        return clip.add("annotation", 0.4, 1.9, shape="circle", box=[76, 64, 20, 18])
    if name == "arrow":
        return clip.add("annotation", 0.4, 1.9, shape="arrow", path=[60, 42, 82, 60])
    if name == "float":
        return clip.add("broll", 0.4, 1.9, src="media/bottle.png", enter="float")
    if name == "fill-blur":
        return clip.add("broll", 0.4, 1.9, src="media/wide.png", fill="blur")
    if name == "review":
        return clip.add("review", 0.3, 2.1, text="Lời nhận xét của khách hiện ở đây.", name="Tên khách")
    if name == "mark":
        return clip.add("text", 0.3, 1.0, text="Chườm *nóng*", mark="x").add("text", 1.4, 1.0, text="Chườm *lạnh*", mark="check")
    if name in TEXTS:
        text, more = TEXTS[name], {}
        if name in ("stone", "warp", "press", "swell"):
            more["wordAt"] = [0, 8, 14][:len(text.split())]
        if name == "countup":
            more["lead"] = "Số minh hoạ"
        return clip.add("text", 0.3, 1.5 if name == "spam" else 2.1, text=text, motion=name, **more)
    more = {"box": [27, 32, 46, 30]} if name == "spotlight" else {}
    return clip.add("fx", 0.4, 1.9, fx=name, **more)


def choice_clip(pair: str, side: int) -> Clip:
    """Side 0 is the "a" of taste.json; both sides show the same video, played by the two values."""
    value = next(p["ab"[side]] for p in PAIRS if p["id"] == pair)

    def clip(sec: float) -> Clip:
        return Clip(f"{CLIPS}/{pair}-{'ab'[side]}.mp4", sec)

    if pair == "sfx-gap":
        made, last = clip(6), -9.0
        for n, word in enumerate(("Ngủ", "Uống", "Đi bộ", "Ăn đủ", "Nghỉ", "Tái khám")):
            at = 0.3 + n * 0.9
            made.add("text", at, 0.85, "pop" if at - last >= value else None, text=f"*{word}*", motion="pop")
            last = at if at - last >= value else last
        return made
    if pair == "thud":
        made = clip(5)
        for n, word in enumerate(("Nghỉ *đủ giấc*", "Uống *đủ nước*")):
            made.add("text", 0.5 + n * 2.2, 1.8, "thud" if n < value else None, text=word, motion="drop")
        return made
    if pair == "zoom":
        made = clip(5)
        made.cuts = [(0.0, 1.0), (1.4, value), (2.8, 1.0), (4.0, value)]
        return made
    if pair == "text-gap":
        made, at, n = clip(8), 0.4, 0
        while at < 7:
            made.add("text", at, 1.2, text=("*Ngủ đủ*", "*Uống nước*", "*Đi bộ*", "*Tái khám*")[n % 4], motion="pop")
            at, n = at + 1.2 + value, n + 1
        return made
    if pair == "text-length":
        return clip(3.5).add("text", 0.4, 2.7, text=("Ngủ đủ giấc và *uống nhiều nước*", "*Uống nhiều nước*")[side], motion="pop")
    if pair == "broll-hold":
        made = clip(6)
        for n in range(4 // value):
            made.add("broll", 1 + n * value, value, src=f"media/P{n}.png")
        return made
    if pair == "broll-gap":
        made, at, n = clip(9), 0.5, 0
        while at < 8.5:
            made.add("broll", at, 1.2, src=f"media/P{n}.png")
            at, n = at + 1.2 + value, n + 1
        return made
    if pair == "fx-gap":
        return clip(6.5).add("broll", 0.5, 1.4, src="media/P3.png").add("fx", 1.9 + value, 1.2, fx="punchzoom")
    raise KeyError(pair)


def props(clips: list[Clip]) -> dict:
    start, segments, overlays, sfx = 0, [], [], []
    for n, clip in enumerate(clips):
        edges = [round(at * FPS) for at, _ in clip.cuts] + [clip.frames]
        for k, (_, zoom) in enumerate(clip.cuts):
            segments.append({"id": f"E{n}-{k}", "clip": "V1", "src": "media/V1.mp4", "startFrame": start + edges[k], "durationFrames": edges[k + 1] - edges[k],
                             "sourceStartFrame": edges[k], "sourceEndFrame": edges[k + 1], "zoom": zoom, "zoomOrigin": "50% 42%",
                             **({"transIn": clip.trans} if k and clip.trans else {})})
        for kind, rows, into in (("O", clip.overlays, overlays), ("S", clip.sfx, sfx)):
            into += [{**row, "id": f"{kind}{n}-{k}", "startFrame": start + row["startFrame"]} for k, row in enumerate(rows)]
        start += clip.frames
    return {"episodeId": "mau", "revision": None, "fps": FPS, "width": W * 2, "height": H * 2, "durationInFrames": start, "segments": segments,
            "overlays": overlays, "captions": [], "media": {}, "sfx": sfx, "style": "footage-edit-punchy"}


def groups(clips: list[Clip]) -> list[list[Clip]]:
    """Clips rendered in one go, about GROUP frames each."""
    made: list[list[Clip]] = [[]]
    for clip in clips:
        if sum(one.frames for one in made[-1]) + clip.frames > GROUP:
            made.append([])
        made[-1].append(clip)
    return made


def render(n: int, clips: list[Clip], bundle: Path, work: Path) -> None:
    video, given, log = work / f"{n}.mp4", work / f"{n}.json", work / f"{n}.log"
    given.write_text(json.dumps(props(clips), ensure_ascii=False), encoding="utf-8")
    if remotion(["render", str(bundle), "Episode", str(video), f"--props={given}", "--scale=0.5", "--crf=16", f"--port={3711 + 11 * n}", "--concurrency=2", "--gl=angle",
                 "--timeout=90000", "--log=error"], log):
        raise RuntimeError(log.read_text(encoding="utf-8")[-2000:])
    at = 0
    for clip in clips:
        out = ROOT / clip.file
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at / FPS:.6f}", "-i", str(video), "-frames:v", str(clip.frames), "-t", f"{clip.frames / FPS:.6f}",
                        "-vf", "scale=360:640", "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p", *(["-c:a", "aac", "-b:a", "96k"] if clip.sfx else ["-an"]),
                        "-map_metadata", "-1", "-movflags", "+faststart", str(out)], check=True)
        at += clip.frames


def sheet(clips: list[Clip], out: Path) -> None:
    """Three moments of every clip, six clips a row."""
    small, each = (108, 192), 3
    image = Image.new("RGB", ((small[0] * each + 12) * 6, (small[1] + 20) * math.ceil(len(clips) / 6)), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    with tempfile.TemporaryDirectory() as folder:
        for n, clip in enumerate(clips):
            x, y = n % 6 * (small[0] * each + 12), n // 6 * (small[1] + 20)
            draw.text((x, y + 4), Path(clip.file).stem, "#000000")
            for k in range(each):
                shot = Path(folder) / f"{n}-{k}.png"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{clip.frames / FPS * (k * 2 + 1.4) / 7:.3f}", "-i", str(ROOT / clip.file), "-frames:v", "1",
                                "-vf", f"scale={small[0]}:{small[1]}", str(shot)], check=True)
                with Image.open(shot) as one:
                    image.paste(one, (x + k * small[0], y + 20))
    image.save(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sheet", type=Path, help="Also save three moments of every clip here")
    parser.add_argument("--only", nargs="*", default=[], help="Names of the clips to draw again, e.g. shake zoom-b")
    a = parser.parse_args(argv)
    clips = [effect_clip(name) for name in [*SHARED, *sorted(STYLE_EFFECTS)]] + [choice_clip(pair["id"], side) for pair in PAIRS for side in (0, 1)]
    todo = [clip for clip in clips if not a.only or Path(clip.file).stem in a.only]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        work = Path(folder)
        bundle = bundle_engine(work, work / "bundle.log")
        draw_media(bundle / "public" / "media")
        with ThreadPoolExecutor(LANES) as pool:
            list(pool.map(lambda job: render(job[0], job[1], bundle, work), enumerate(groups(todo))))
    if a.sheet:
        sheet(todo, a.sheet)
    print(f"{len(todo)} clips, {sum((ROOT / clip.file).stat().st_size for clip in todo) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Khung hình minh hoạ 1080x1920 (HTML/SVG) dùng chung cho mọi tập; chép từ _base.py của ba tập đã duyệt.

    from tools.frame_kit import Frames, callout, stage
    F = Frames(Path(__file__).parent)
    F.page("P1", "foot", '<div class="acc" style="top:170px">12 NĂM</div>', bg="f77.jpg")
    F.br("V1", ("BAO XƠ", 150), stage(...), "lời đang nói", "A2 · mô tả bước")
    F.shoot(["P1", "V1"], sheet="../G2-frames.jpg")      # chụp, báo chữ đè/tràn, ghép ảnh tổng

Hình học riêng của từng ca nằm ở tập; phần dùng từ hai tập trở lên thì đưa về đây.
"""

from __future__ import annotations

from pathlib import Path

from videocreator_harness import settings

ROOT = Path(__file__).resolve().parents[2]
# the family is called Bebas whatever the chosen font: frames of old episodes name it
CAPTION_FONT = settings.caption_font()
B = (ROOT / "brand").as_uri()


def _css(size: int) -> str:
    return f"""
@import url("{B}/components/edopi-tokens.css");
@font-face {{ font-family: Mont; font-weight: 100 900; src: url("{B}/fonts/montserrat/Montserrat-wght.ttf"); }}
@font-face {{ font-family: Bebas; font-weight: 100 900; src: url("{ROOT.as_uri()}/{CAPTION_FONT["file"]}"); }}
@font-face {{ font-family: BVP; font-weight: 700; src: url("{B}/fonts/be-vietnam-pro/ttf/BeVietnamPro-Bold.ttf"); }}
@font-face {{ font-family: BVP; font-weight: 500; src: url("{B}/fonts/be-vietnam-pro/ttf/BeVietnamPro-Medium.ttf"); }}
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; position: relative; }}
body.foot {{ background: #000 center/cover no-repeat; }}
body.canvas {{ background-color: #F1F8F4; background-size: 108px 108px; background-position: -1px -1px;  /* = GridCanvas (rules/illustration) */
  background-image: linear-gradient(rgba(27,133,86,.10) 2px, transparent 2px), linear-gradient(90deg, rgba(27,133,86,.10) 2px, transparent 2px);
  box-shadow: inset 0 0 220px rgba(15,40,30,.16); }}
.acc {{ position: absolute; z-index: 2; left: 40px; right: 40px; text-align: center; font: 900 92px/1.08 Mont; color: var(--primary);
  text-transform: uppercase; -webkit-text-stroke: 16px #fff; paint-order: stroke fill; filter: drop-shadow(0 4px 10px rgba(0,0,0,.25)); }}
.acc b {{ color: var(--focus); font-weight: 900; }}
.cap {{ position: absolute; left: 60px; right: 60px; bottom: 300px; text-align: center; font: {CAPTION_FONT.get("weight", 400)} {size}px/1.0 Bebas; color: var(--primary);
  -webkit-text-stroke: 14px #fff; paint-order: stroke fill; filter: drop-shadow(0 3px 6px rgba(0,0,0,.3)); }}
.tag {{ position: absolute; font: 700 30px BVP; color: #fff; background: rgba(15,59,43,.86); border-radius: 14px; padding: 8px 20px; }}
.badge {{ position: absolute; bottom: 236px; left: 0; right: 0; text-align: center; font: 500 28px BVP; color: #6B7B72; }}
.pid {{ position: absolute; right: 20px; bottom: 20px; font: 700 34px BVP; color: #fff; background: #D7261E; padding: 4px 16px; border-radius: 10px; }}
svg.stage {{ position: absolute; left: 0; top: 385px; width: 1080px; height: 1200px; overflow: visible; }}
svg text {{ font-family: BVP; font-weight: 700; }}
/* chữ hiệu ứng: khối 3D + viền trắng, lớp gradient bóng, vệt sáng quét */
.hero {{ position: absolute; left: 0; right: 0; display: flex; justify-content: center; align-items: center; gap: 18px;
  font: 900 128px/1 Mont; letter-spacing: -1px; white-space: nowrap; }}
.hero .t {{ position: relative; }}
.hero .t span {{ position: absolute; left: 0; top: 0; }}
.hero .t span.ext {{ position: relative; }}
.hero .ext {{ -webkit-text-stroke: 22px #fff; paint-order: stroke fill; }}
.hero .face {{ background-clip: text; -webkit-background-clip: text; color: transparent; }}
.hero .shine {{ background: linear-gradient(105deg, transparent 38%, rgba(255,255,255,.95) 47%, rgba(255,255,255,.95) 51%, transparent 60%);
  background-clip: text; -webkit-background-clip: text; color: transparent; }}
"""


CSS = _css(settings.load()["caption"]["size"])  # pages that belong to no episode


def step_note(text: str) -> str:
    return f'<div class="tag" style="left:40px;right:40px;top:36px;font-size:26px">{text}</div>'


# ---------- mặt cắt nghiêng, chú thích theo lời ----------
DEFS = """<defs>
<linearGradient id="fat" x1="0" x2="1"><stop offset="0" stop-color="#FBE3C4"/><stop offset="1" stop-color="#FFF2DE"/></linearGradient>
<radialGradient id="imp" cx=".38" cy=".35" r=".75"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".45" stop-color="#DDEBF3"/><stop offset="1" stop-color="#A9C3D3"/></radialGradient>
<radialGradient id="gel" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#FFF8C8"/><stop offset=".6" stop-color="#F4D85A"/><stop offset="1" stop-color="#C9A93A"/></radialGradient>
<linearGradient id="musc" x1="0" x2="1"><stop offset="0" stop-color="#B9584A"/><stop offset="1" stop-color="#D98272"/></linearGradient>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-color="#5A3B2E" flood-opacity=".22"/></filter>
<filter id="hot" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="14"/></filter>
<marker id="ar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0 L10 5 L0 10 Z" fill="#D7261E"/></marker>
<pattern id="tex" width="18" height="18" patternUnits="userSpaceOnUse"><rect width="18" height="18" fill="#DDEBF3"/><circle cx="5" cy="5" r="3.2" fill="#8FA7B5"/><circle cx="14" cy="13" r="2.6" fill="#A9C3D3"/></pattern>
<pattern id="fib" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="22" height="22" fill="#E8862A"/><rect width="7" height="22" fill="#C55A14"/></pattern>
</defs>"""

# toạ độ trong khung 1080x1200 của svg.stage; thành ngực bên trái, ngực nhô sang phải
BREAST = "M250 170 C470 190 760 360 800 560 C830 720 690 900 250 960 Z"
BREAST_TIGHT = "M250 200 C450 200 690 330 720 520 C744 680 620 820 250 880 Z"
IMP = "M268 330 C470 330 650 450 660 590 C668 720 500 820 268 820 Z"
IMP_TIGHT = "M268 360 C420 348 560 430 568 540 C576 650 440 730 268 736 Z"
NIP = lambda x, y: f'<path d="M{x} {y-22} q34 4 34 22 q0 18 -34 22" fill="#C98F7E" stroke="#9E6650" stroke-width="4"/>'


def chest(h=1200):
    ribs = "".join(f'<ellipse cx="120" cy="{y}" rx="34" ry="52" fill="#F1E7D6" stroke="#A89878" stroke-width="4"/>' for y in range(120, h, 150))
    fibres = "".join(f'<path d="M196 {y} q40 30 58 80" stroke="#A44A3E" stroke-width="3" fill="none" opacity=".45"/>' for y in range(150, 921, 55))
    return (f'<rect x="0" y="0" width="190" height="{h}" fill="#E6D8C1"/>{ribs}'
            f'<path d="M186 60 C246 140 262 500 256 1000 L186 1000 Z" fill="url(#musc)"/>{fibres}')


def gland(tight=False):
    k = .86 if tight else 1
    lobes = [(560, 470, 70, 40, -20), (620, 560, 64, 36, 0), (560, 660, 70, 40, 20), (680, 500, 46, 28, -30), (690, 640, 46, 28, 30)]
    return "".join(f'<ellipse cx="{x*k + (30 if tight else 0)}" cy="{y*k + (40 if tight else 0)}" rx="{rx}" ry="{ry}" transform="rotate({r} {x*k + (30 if tight else 0)} {y*k + (40 if tight else 0)})" '
                   f'fill="#F4CFC6" stroke="#D59C8E" stroke-width="3" opacity=".9"/>' for x, y, rx, ry, r in lobes)


def breast(tight=False, implant=True, cap="thin", extra=""):
    shape, imp = (BREAST_TIGHT, IMP_TIGHT) if tight else (BREAST, IMP)
    caps = {"thin": f'<path d="{imp}" fill="none" stroke="#3FAE74" stroke-width="7"/>',
            "fib": f'<path d="{imp}" fill="none" stroke="url(#fib)" stroke-width="30"/><path d="{imp}" fill="none" stroke="#A8470F" stroke-width="3" transform="translate(0 0)"/>',
            "hot": f'<path d="{imp}" fill="none" stroke="#FF3B2F" stroke-width="60" opacity=".55" filter="url(#hot)"/>'
                   f'<path d="{imp}" fill="none" stroke="url(#fib)" stroke-width="34"/>',
            "none": ""}[cap]
    body = f'<path d="{imp}" fill="url(#imp)" stroke="#7E9BAD" stroke-width="4"/>' if implant else \
        f'<path d="{imp}" fill="#FFF7EC" stroke="#B9A58A" stroke-width="4" stroke-dasharray="16 12"/>'
    nip = NIP(724, 540) if tight else NIP(806, 580)
    return (f'<g filter="url(#soft)"><path d="{shape}" fill="url(#fat)" stroke="#E2A98F" stroke-width="12"/></g>'
            f'{gland(tight)}{body}{caps}{extra}{nip}')


def callout(px, py, lx, ly, text, color="#0F4D36", fs=40, pulse=True):
    w = len(text) * fs * .62 + 48
    ring = (f'<circle cx="{px}" cy="{py}" r="34" fill="none" stroke="{color}" stroke-width="5" opacity=".35"/>'
            f'<circle cx="{px}" cy="{py}" r="22" fill="none" stroke="{color}" stroke-width="5" opacity=".6"/>') if pulse else ""
    x0 = lx - w / 2
    return (f'{ring}<circle cx="{px}" cy="{py}" r="11" fill="{color}" stroke="#fff" stroke-width="4"/>'
            f'<path d="M{px} {py} L{lx} {ly}" stroke="{color}" stroke-width="5"/>'
            f'<rect x="{x0}" y="{ly-fs*.85}" width="{w}" height="{fs*1.6}" rx="{fs*.8}" fill="{color}" stroke="#fff" stroke-width="5"/>'
            f'<text x="{lx}" y="{ly+fs*.32}" text-anchor="middle" fill="#fff" font-size="{fs}">{text}</text>')


def squeeze():
    return "".join(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="#D7261E" stroke-width="12" stroke-linecap="round" marker-end="url(#ar)"/>'
                   for x1, y1, x2, y2 in ((420, 230, 412, 312), (690, 420, 618, 456), (700, 680, 622, 640), (430, 850, 420, 766)))


def stage(c, scale=1.0, dx=0, dy=0):
    return f'<svg class="stage" viewBox="0 0 1080 1200">{DEFS}<g transform="translate({dx} {dy}) scale({scale})">{c}</g></svg>'


class Frames:
    """Pages of one folder: <name>.html -> <name>.png -> contact sheet."""

    def __init__(self, directory: Path):
        self.dir = Path(directory).resolve()
        episode = next((p for p in (self.dir, *self.dir.parents) if (p / "episode.json").is_file()), None)
        self.css = _css(settings.for_episode(episode)["caption"]["size"]) if episode else CSS

    def page(self, name: str, cls: str, inner: str, bg: str | None = None) -> None:
        style = f' style="background-image:url({bg})"' if bg else ""
        (self.dir / f"{name}.html").write_text(
            f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><style>{self.css}</style></head>'
            f'<body class="{cls}"{style}>{inner}<div class="pid">{name}</div></body></html>', encoding="utf-8")

    def br(self, name: str, title: tuple[str, int] | None, inner: str, cap: str, step: str) -> None:
        head = f'<div class="acc" style="top:190px;font-size:{title[1]}px">{title[0]}</div>' if title else ""
        self.page(name, "canvas", f'{head}{inner}<div class="cap">{cap}</div>{step_note(step)}')

    def shoot(self, names: list[str], sheet: str | None = None, cols: int = 4, width: int = 300) -> list[str]:
        from tools.frame_kit.check import check_pages

        found = check_pages([self.dir / f"{name}.html" for name in names], shoot=True)
        for line in found:
            print(line)
        if sheet:
            self.sheet(names, self.dir / sheet, width, cols)
        return found

    def sheet(self, names: list[str], out: Path, width: int = 300, cols: int = 4) -> None:
        from PIL import Image

        height, rows = width * 16 // 9, -(-len(names) // cols)
        board = Image.new("RGB", (cols * (width + 10) + 10, rows * (height + 10) + 10), "white")
        for i, name in enumerate(names):
            with Image.open(self.dir / f"{name}.png") as shot:
                board.paste(shot.convert("RGB").resize((width, height)), (10 + i % cols * (width + 10), 10 + i // cols * (height + 10)))
        board.save(out, quality=88)

"""Hình học ngực nhìn thẳng (Owner duyệt 23/12/2026), chép từ kit.py của tập túi phải bao xơ."""
from tools.frame_kit import DEFS, callout

G, R, K = "#1B8556", "#D7261E", "#5F7480"
CX, CY = 540, 565
IRX, IRY = 138, 134            # túi: cỡ cố định; ngực cup D+ tới E (Owner 23/12/2026)
IN, OUT_OK, OUT_TIGHT = 27, 337, 286  # mép khoang tính từ đường giữa: trong / ngoài đủ / ngoài thiếu
LIFT = 28                      # ngực lệch: bên trái hình cao hơn, da và túi lệch cùng nhau
SKIN = "#C98A6E"

def spline(p, closed=False):
    n = len(p); at = lambda i: p[i % n] if closed else p[max(0, min(n - 1, i))]
    d = f"M{p[0][0]:.1f} {p[0][1]:.1f}"
    for i in range(n if closed else n - 1):
        a, b, c, e = at(i - 1), at(i), at(i + 1), at(i + 2)
        d += f" C{b[0]+(c[0]-a[0])/6:.1f} {b[1]+(c[1]-a[1])/6:.1f} {c[0]-(e[0]-b[0])/6:.1f} {c[1]-(e[1]-b[1])/6:.1f} {c[0]:.1f} {c[1]:.1f}"
    return d + (" Z" if closed else "")

FX = ('<linearGradient id="fd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".1" stop-color="#fff"/><stop offset=".76" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
      '<mask id="mk" maskUnits="userSpaceOnUse" x="-200" y="-60" width="1480" height="1140"><rect x="-200" y="-60" width="1480" height="1140" fill="url(#fd)"/></mask>'
      '<linearGradient id="bt" gradientUnits="userSpaceOnUse" x1="0" y1="400" x2="0" y2="560"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>'
      '<mask id="bm" maskUnits="userSpaceOnUse" x="100" y="370" width="880" height="460"><rect x="100" y="370" width="880" height="460" fill="url(#bt)"/></mask>'
      '<linearGradient id="skin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBE0CB"/><stop offset="1" stop-color="#F3CBAF"/></linearGradient>'
      '<radialGradient id="mound" cx=".5" cy=".4" r=".62"><stop offset="0" stop-color="#FFF3E8"/><stop offset=".55" stop-color="#FBDDC7"/><stop offset="1" stop-color="#E9B294"/></radialGradient>'
      '<filter id="bl" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="11"/></filter>'
      '<marker id="ag" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0 L10 5 L0 10 Z" fill="#1B8556"/></marker>')
TORSO = [(462, -60), (456, 60), (400, 118), (250, 156), (130, 200), (76, 320), (62, 520), (50, 760), (44, 1080)]
def body():
    out = spline(TORSO) + " L" + spline([(1080 - x, y) for x, y in reversed(TORSO)])[1:] + " Z"
    arm = "".join(f'<path d="{spline([(540+s*a, y) for a, y in ((372, 372), (346, 450), (338, 560), (306, 780), (280, 920), (272, 1080))])}" fill="none" stroke="{SKIN}" stroke-width="6" stroke-linecap="round"/>' for s in (-1, 1))
    clav = "".join(f'<path d="M{540+s*34} 212 Q{540+s*170} 176 {540+s*318} 192" fill="none" stroke="{SKIN}" stroke-width="6" stroke-linecap="round" opacity=".55"/>' for s in (-1, 1))
    return f'<g mask="url(#mk)"><path d="{out}" fill="url(#skin)" stroke="{SKIN}" stroke-width="7"/>{arm}{clav}<path d="M524 206 Q540 226 556 206" fill="none" stroke="{SKIN}" stroke-width="6" stroke-linecap="round" opacity=".6"/></g>'

# (khoảng cách tới đường giữa, y): đỉnh mờ dần, viền chỉ ở nửa dưới như ngực thật
GOOD = [(66, 440), (180, 396), (306, 432), (358, 556), (340, 672), (270, 746), (186, 762), (100, 736), (42, 664), (20, 570)]
BAD = [(0, 446), (124, 394), (250, 428), (314, 548), (304, 676), (228, 748), (104, 758), (0, 696)]
def skin_breasts(good, veil=False):
    """veil: chỉ viền ngực, để lộ túi bên dưới khi da mờ đi."""
    fill = line = ""
    for s in (-1, 1):
        dy = 0 if good or s > 0 else -LIFT        # ngực lệch: bên trái hình cao hơn
        p = [(540 + s * a, y + dy * min(1, a / 80)) for a, y in (GOOD if good else BAD)]
        low = p[3:]
        fill += f'<path d="{spline(p)} Z" fill="url(#mound)" mask="url(#bm)"/>'
        line += (f'<path d="{spline(low)}" fill="none" stroke="#B9775C" stroke-width="22" opacity=".3" filter="url(#bl)" transform="translate(0 10)"/>'
                 f'<path d="{spline(low)}" fill="none" stroke="#B87A62" stroke-width="7" stroke-linecap="round"/>')
    mid = (f'<path d="M540 520 V640" stroke="#B9775C" stroke-width="26" stroke-linecap="round" opacity=".22" filter="url(#bl)"/>' if good
           else '<ellipse cx="540" cy="570" rx="74" ry="86" fill="#FFEBDC" opacity=".8" filter="url(#bl)"/>')
    return line if veil else fill + mid + line

def ribs():
    r = "".join(f'<path d="M{540+s*16} {y} C{540+s*110} {y-26} {540+s*230} {y-10} {540+s*300} {y+46}" fill="none" stroke="#FFF8EC" stroke-width="16" stroke-linecap="round" opacity=".6"/>' for y in range(330, 900, 78) for s in (-1, 1))
    return f'<g mask="url(#mk)">{r}<rect x="522" y="232" width="36" height="560" rx="18" fill="#FFF8EC" opacity=".85"/></g>'

def pockets(out=OUT_OK, joined=False, color="#C98A3C"):
    rx = (out - IN) / 2; c = IN + rx
    e = "".join(f'<ellipse cx="{540+s*c}" cy="{CY - (LIFT if joined and s < 0 else 0)}" rx="{rx}" ry="152"/>' for s in (-1, 1))
    if joined: e += f'<path d="M{540-c} {424-LIFT} Q540 500 {540+c} 424 L{540+c} 706 Q540 614 {540-c} {706-LIFT} Z"/>'
    return f'<g fill="{color}" stroke="{color}" stroke-width="10" stroke-linejoin="round">{e}</g><g fill="#FFF4E6">{e}</g>'

def implants(c, new=False, lift=0):
    out = ""
    for s in (-1, 1):
        x, y = 540 + s * c, CY + 6 - (lift if s < 0 else 0)
        out += (f'<ellipse cx="{x}" cy="{y}" rx="{IRX}" ry="{IRY}" fill="url(#imp)" stroke="{G if new else "#7E9BAD"}" stroke-width="{6 if new else 4}"/>'
                f'<path d="M{x-74} {y-40} q20 -46 66 -54" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" opacity=".9"/>')
    return out

def seam(color=G, gap=0):
    """gap = 0: hai mép áp vào nhau; gap > 0: chỉ còn đó nhưng hai mép hở ra (không dính)."""
    ys = range(CY - 104, CY + 112, 26)
    lips = "".join(f'<path d="M540 {CY-124} Q{540+s*gap*2} {CY} 540 {CY+124}" fill="none" stroke="{color}" stroke-width="5" stroke-linecap="round"/>' for s in ((-1, 1) if gap else (0,)))
    hole = f'<path d="M540 {CY-124} Q{540-gap*2} {CY} 540 {CY+124} Q{540+gap*2} {CY} 540 {CY-124} Z" fill="#FFF4E6"/>' if gap else ""
    return hole + lips + "".join(f'<path d="M{540-15-gap*.5} {y+6} L{540+15+gap*.5} {y-6}" stroke="{color}" stroke-width="5.5" stroke-linecap="round"/>' for y in ys)

HOT = lambda o, w=44: f'<ellipse cx="540" cy="{CY}" rx="{w}" ry="120" fill="#FF3B2F" opacity="{o}" filter="url(#hot)"/>'
def wall(color, x, dash=""):
    return "".join(f'<path d="M{540+s*(x-34)} {CY-96} Q{540+s*(x+34)} {CY} {540+s*(x-34)} {CY+96}" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" {dash}/>' for s in (-1, 1))
def arr(a, b, color, y=CY):
    m = "ar" if color == R else "ag"
    return "".join(f'<path d="M{540+s*a} {y} L{540+s*b} {y}" stroke="{color}" stroke-width="10" stroke-linecap="round" marker-end="url(#{m})"/>' for s in (-1, 1))

def shot_svg(k, inner, notes=()):
    """notes: (x, y trong hình, x, y nhãn trên khung, chữ, màu)"""
    m = lambda x, y: (540 + (x - 540) * k, CY + (y - CY) * k)
    c = "".join(callout(*m(x, y), lx, ly, t, col) for x, y, lx, ly, t, col in notes)
    return (f'<svg class="stage" viewBox="0 0 1080 1200">{DEFS.replace("</defs>", FX + "</defs>")}'
            f'<g transform="translate(540 {CY}) scale({k}) translate(-540 {-CY})">{inner}</g>{c}</svg>')


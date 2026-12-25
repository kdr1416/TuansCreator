// Chest scenes for a concave chest with breast implants. Card-local 940 × 930,
// deterministic (no Math.random). Two scenes:
//   "torso":  front view of the chest, implants seen through the skin. Problem (dồn giữa, tụt thấp, to nhỏ) then the fix
//             (khâu khoang dưới từ góc trong, tách khoang trên, túi đi lên).
//   "pectus": cross-section of the chest seen from above, front up. Sternum sinks (lõm), one side deeper, two equal
//             implants on the uneven wall → one side projects, the other falls flat.

export type TorsoParams = {
  show: number; // 0–1 implants fade in through the skin
  mid: number; // 0–1 implants slide to the midline and meet (thông khe)
  low: number; // 0–1 implants and folds drop (tụt khoang)
  uneven: number; // 0–1 one implant bigger than the other (một to một nhỏ)
  pulseLow: number; // 0–1 the low pocket glows red ("toàn nằm dưới đây")
  empty: number; // 0–1 the empty upper pole circled red ("ở đây đâu có túi")
  seam: number; // 0–1 suture runs from the inner corner along the bottom of the pocket (khâu khoang dưới)
  open: number; // 0–1 the upper pocket released, green dashed arc + up arrows (tách phía trên)
  fix: number; // 0–1 implants outlined green, ✔ (tạo lại khoang)
};
export const TORSO_DEFAULT: TorsoParams = { show: 1, mid: 0, low: 0, uneven: 0, pulseLow: 0, empty: 0, seam: 0, open: 0, fix: 0 };

export type PectusParams = {
  sink: number; // 0–1 sternum and the front of the rib cage sink (lồng ngực lõm)
  deep: number; // 0–1 the patient's right side (picture left) sinks deeper (bên này lõm hơn)
  implants: number; // 0–1 two equal implants set on the wall (đặt hai túi như nhau)
  level: number; // 0–1 level line: one side projects, the other falls flat (một bên nhô, một bên xẹp)
  hint: number; // 0–1 red arrows into the dip
};
export const PECTUS_DEFAULT: PectusParams = { sink: 0, deep: 0, implants: 0, level: 0, hint: 0 };

type V = [number, number];
const W = 940, H = 930, CX = W / 2;
const GREEN = "#1B8556", INK = "#0F4D36", RED = "#D7261E", FONT = `Montserrat, sans-serif`;
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp = (t: number) => Math.min(1, Math.max(0, t));
const P = (p: V) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`;
const back = (t: number) => (t <= 0 ? 0 : 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2);

const spline = (pts: V[], closed = false) => {
  const n = pts.length, at = (i: number) => pts[closed ? (i + n) % n : Math.max(0, Math.min(n - 1, i))];
  let d = `M${P(pts[0])}`;
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const [p0, p1, p2, p3] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    d += ` C${P([p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6])} ${P([p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6])} ${P(p2)}`;
  }
  return closed ? d + " Z" : d;
};
const poly = (pts: V[]) => "M" + pts.map(P).join(" L");
const len = (pts: V[]) => pts.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);

const pill = (x: number, y: number, text: string, color: string, t: number, size = 44) => {
  if (t <= 0.01) return "";
  const w = text.length * size * 0.62 + 56, h = size + 30;
  return `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(${back(clamp(t)).toFixed(4)})">
    <rect x="${(-w / 2).toFixed(1)}" y="${-h / 2}" width="${w.toFixed(1)}" height="${h}" rx="${h / 2}" fill="${color}" stroke="#fff" stroke-width="5"/>
    <text x="0" y="${(size * 0.36).toFixed(1)}" text-anchor="middle" font-family="${FONT}" font-weight="800" font-size="${size}" fill="#fff" letter-spacing="1">${text}</text></g>`;
};

// arrow along a polyline, drawn on by t (white halo under a coloured stroke, filled head)
const arrow = (pts: V[], color: string, t: number, w = 10, o = 1) => {
  if (t <= 0.01 || o <= 0.01) return "";
  const L = len(pts), k = clamp(t), d = poly(pts);
  const [a, b] = [pts[pts.length - 2], pts[pts.length - 1]];
  const ang = Math.atan2(b[1] - a[1], b[0] - a[0]), s = w * 2.6;
  const head = k >= 0.98 ? `<path d="M${P(b)} L${P([b[0] - s * Math.cos(ang - 0.5), b[1] - s * Math.sin(ang - 0.5)])} L${P([b[0] - s * Math.cos(ang + 0.5), b[1] - s * Math.sin(ang + 0.5)])} Z" fill="${color}" stroke="#fff" stroke-width="3" stroke-linejoin="round"/>` : "";
  const dash = `stroke-dasharray="${L.toFixed(1)}" stroke-dashoffset="${(L * (1 - k)).toFixed(1)}"`;
  return `<g opacity="${clamp(o).toFixed(3)}"><path d="${d}" fill="none" stroke="#fff" stroke-width="${w + 8}" stroke-linecap="round" stroke-linejoin="round" ${dash} opacity=".9"/>
    <path d="${d}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${dash}/>${head}</g>`;
};

export const chestDefs = (id: string) => `
<linearGradient id="${id}skin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F9DCC6"/><stop offset="1" stop-color="#F1C7A9"/></linearGradient>
<radialGradient id="${id}mound" cx=".5" cy=".42" r=".6"><stop offset="0" stop-color="#FFF1E4" stop-opacity=".9"/><stop offset=".7" stop-color="#F8D8C0" stop-opacity=".35"/><stop offset="1" stop-color="#F1C7A9" stop-opacity="0"/></radialGradient>
<radialGradient id="${id}gel" cx=".62" cy=".36" r=".75"><stop offset="0" stop-color="#F4FAFE"/><stop offset=".55" stop-color="#CFE3F2"/><stop offset="1" stop-color="#9DC0DA"/></radialGradient>
<radialGradient id="${id}cav" cx=".5" cy=".45" r=".6"><stop offset="0" stop-color="#F3F7F8"/><stop offset="1" stop-color="#DDE8EC"/></radialGradient>
<linearGradient id="${id}fat" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FDEBD3"/><stop offset="1" stop-color="#F7D9A8"/></linearGradient>
<linearGradient id="${id}musc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E39A8B"/><stop offset="1" stop-color="#C4645A"/></linearGradient>
<filter id="${id}blur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>
<filter id="${id}glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>
<filter id="${id}sh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#2F4A3E" flood-opacity=".22"/></filter>`;

// ── front view ─────────────────────────────────────────────────────────────────────────────────────────────────
// torso silhouette on the cream card; implants show through the skin (x-ray), the breast contour follows them
const T = { cy: 500, off: 172, rx: 118, ry: 110, drop: 96, slide: 62 };
const TORSO: V[] = [[CX - 78, -20], [CX - 84, 70], [CX - 210, 118], [CX - 360, 160], [CX - 410, 250], [CX - 392, 380], [CX - 330, 560],
  [CX - 300, 760], [CX - 300, 960], [CX + 300, 960], [CX + 300, 760], [CX + 330, 560], [CX + 392, 380], [CX + 410, 250], [CX + 360, 160],
  [CX + 210, 118], [CX + 84, 70], [CX + 78, -20]];

const implantAt = (s: number, p: TorsoParams) => {
  const k = 1 + s * 0.13 * p.uneven; // picture right (patient's left) bigger
  return { cx: CX + s * (T.off - T.slide * p.mid), cy: T.cy + T.drop * p.low + 8 * s * p.uneven, rx: T.rx * k, ry: T.ry * k };
};

const torsoSide = (id: string, s: number, p: TorsoParams, f: number) => {
  const m = implantAt(s, p), base = { cx: CX + s * T.off, cy: T.cy };
  const pulse = 0.55 + 0.45 * Math.sin(f / 5);
  // breast: soft mound + lower contour hugging the implant
  // thông khe: the breast stays in place, only the implant slides in, so the inner contour follows it to the midline
  const bx = CX + s * (T.off - 0.25 * T.slide * p.mid), brx = T.rx * (1 + s * 0.13 * p.uneven);
  const bottom = m.cy + m.ry + 34;
  const contour: V[] = [[m.cx - s * (m.rx + 18), m.cy - 40], [m.cx - s * (m.rx * 0.84), m.cy + m.ry * 0.74 + 18],
    [mix(m.cx, bx, 0.5), bottom], [bx + s * brx * 0.86, m.cy + m.ry * 0.7 + 22], [bx + s * (brx + 40), m.cy - 50]];
  const d = spline(contour);
  const mound = `<ellipse cx="${mix(m.cx, bx, 0.5).toFixed(1)}" cy="${(m.cy + 14).toFixed(1)}" rx="${(m.rx + 46).toFixed(1)}" ry="${(m.ry + 50).toFixed(1)}" fill="url(#${id}mound)"/>
    <path d="${d}" fill="none" stroke="#B9775C" stroke-width="18" stroke-linecap="round" opacity=".25" filter="url(#${id}blur)" transform="translate(0 12)"/>
    <path d="${d}" fill="none" stroke="#B87A62" stroke-width="5" stroke-linecap="round"/>`;
  // where the fold belongs: grey dashes once the implant has dropped
  const oldFold = p.low > 0.05 ? `<path d="${spline([[base.cx - s * 104, base.cy + T.ry + 8], [base.cx, base.cy + T.ry + 34], [base.cx + s * 110, base.cy + T.ry + 6]])}" fill="none" stroke="#7D6A60" stroke-width="4" stroke-dasharray="10 10" opacity="${(0.7 * clamp(p.low) * (1 - clamp(p.fix))).toFixed(3)}"/>` : "";
  const lowGlow = p.pulseLow > 0.01 ? `<ellipse cx="${m.cx.toFixed(1)}" cy="${(m.cy + m.ry * 0.4).toFixed(1)}" rx="${(m.rx * 0.95).toFixed(1)}" ry="${(m.ry * 0.62).toFixed(1)}" fill="${RED}" opacity="${(0.34 * p.pulseLow * pulse).toFixed(3)}" filter="url(#${id}glow)"/>` : "";
  const gel = `<g opacity="${clamp(p.show).toFixed(3)}">
    <ellipse cx="${m.cx.toFixed(1)}" cy="${m.cy.toFixed(1)}" rx="${m.rx.toFixed(1)}" ry="${m.ry.toFixed(1)}" fill="url(#${id}gel)" fill-opacity=".78"/>
    <ellipse cx="${m.cx.toFixed(1)}" cy="${m.cy.toFixed(1)}" rx="${m.rx.toFixed(1)}" ry="${m.ry.toFixed(1)}" fill="none" stroke="${p.fix > 0.5 ? GREEN : "#5F8FB4"}" stroke-width="${(4 + 3 * p.fix).toFixed(1)}" stroke-dasharray="${p.fix > 0.5 ? "none" : "14 9"}"/>
    <ellipse cx="${(m.cx + 30).toFixed(1)}" cy="${(m.cy - 44).toFixed(1)}" rx="${(m.rx * 0.32).toFixed(1)}" ry="${(m.ry * 0.17).toFixed(1)}" fill="#fff" opacity=".6" transform="rotate(-24 ${(m.cx + 30).toFixed(1)} ${(m.cy - 44).toFixed(1)})"/></g>`;
  const emptyRing = p.empty > 0.01 ? `<ellipse cx="${base.cx.toFixed(1)}" cy="${(base.cy - 40).toFixed(1)}" rx="${(100 + 5 * pulse).toFixed(1)}" ry="${(62 + 4 * pulse).toFixed(1)}" fill="${RED}" fill-opacity="${(0.1 * p.empty).toFixed(3)}" stroke="${RED}" stroke-width="6" stroke-dasharray="14 10" opacity="${clamp(p.empty).toFixed(3)}"/>` : "";
  // suture: from the inner corner along the bottom of the pocket where the implant belongs (khâu khoang dưới)
  let seam = "";
  if (p.seam > 0.01) {
    const pts: V[] = [], N = 36, rx = T.rx + 14, ry = T.ry + 18;
    for (let i = 0; i <= N; i++) {
      const phi = mix(Math.PI * 0.96, Math.PI * 0.12, i / N); // inner corner → bottom → outer side
      pts.push([base.cx + s * rx * Math.cos(phi), base.cy + 10 + ry * Math.sin(phi)]);
    }
    const k = clamp(p.seam), L = len(pts), dash = `stroke-dasharray="${L.toFixed(1)}" stroke-dashoffset="${(L * (1 - k)).toFixed(1)}"`;
    const ticks = pts.map((q, i) => {
      if (i % 3 !== 1 || i / N > k) return "";
      const a = pts[i - 1], b = pts[Math.min(N, i + 1)], ang = Math.atan2(b[1] - a[1], b[0] - a[0]) + Math.PI / 2, r = 15;
      return `<path d="M${P([q[0] - r * Math.cos(ang), q[1] - r * Math.sin(ang)])} L${P([q[0] + r * Math.cos(ang), q[1] + r * Math.sin(ang)])}"/>`;
    }).join("");
    const tip = pts[Math.min(N, Math.round(k * N))];
    seam = `<path d="${poly(pts)}" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round" ${dash} opacity=".9"/>
      <path d="${poly(pts)}" fill="none" stroke="${INK}" stroke-width="5" stroke-linecap="round" ${dash}/>
      <g stroke="${INK}" stroke-width="5" stroke-linecap="round">${ticks}</g>
      ${k < 0.99 ? `<circle cx="${tip[0].toFixed(1)}" cy="${tip[1].toFixed(1)}" r="12" fill="${GREEN}" stroke="#fff" stroke-width="5"/>` : ""}`;
  }
  // upper pocket released: dashed green arc over the empty upper pole + up arrow
  let open = "";
  if (p.open > 0.01) {
    const pts: V[] = [], N = 30, rx = T.rx + 20, ry = T.ry + 36;
    for (let i = 0; i <= N; i++) {
      const phi = mix(Math.PI * 1.06, Math.PI * 1.94, i / N);
      pts.push([base.cx + rx * Math.cos(phi), base.cy - 10 + ry * Math.sin(phi)]);
    }
    const L = len(pts), k = clamp(p.open);
    open = `<path d="${poly(pts)}" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" stroke-dasharray="${L.toFixed(1)}" stroke-dashoffset="${(L * (1 - k)).toFixed(1)}" opacity=".85"/>
      <path d="${poly(pts)}" fill="none" stroke="${GREEN}" stroke-width="6" stroke-dasharray="16 11" stroke-linecap="round" opacity="${k.toFixed(3)}"/>
      ${arrow([[base.cx, base.cy + 90], [base.cx, base.cy - 96]], GREEN, clamp((p.open - 0.25) / 0.6), 11, 1 - clamp(p.fix * 2))}`;
  }
  const dropArrow = arrow([[base.cx + s * (T.rx + 62), base.cy - 50], [base.cx + s * (T.rx + 62), base.cy + 40 + 90 * clamp(p.low)]], RED,
    clamp(p.low * 1.6), 10, 1 - clamp(p.pulseLow * 2 + p.seam * 2));
  return { back: mound + oldFold + lowGlow, front: gel + emptyRing + seam + open + dropArrow, m };
};

export const torsoScene = (id: string, p: TorsoParams, f: number) => {
  const body = spline(TORSO);
  const clav = [-1, 1].map((s) => `<path d="M${CX + s * 40},150 C${CX + s * 130},140 ${CX + s * 220},118 ${CX + s * 320},134" fill="none" stroke="#C98F74" stroke-width="7" stroke-linecap="round" opacity=".45"/>`).join("");
  const L = torsoSide(id, -1, p, f), R = torsoSide(id, 1, p, f);
  const gap = R.m.cx - R.m.rx - (L.m.cx + L.m.rx); // < 0 when the implants overlap at the midline
  const meet = clamp((24 - gap) / 50) * clamp(p.mid * 1.5);
  const pulse = 0.55 + 0.45 * Math.sin(f / 5);
  const cleft = `<path d="M${CX},${T.cy - 40} C${CX - 5},${T.cy + 10} ${CX + 5},${T.cy + 50} ${CX},${T.cy + 96 + 70 * p.low}" fill="none" stroke="#B9775C" stroke-width="4.5" stroke-linecap="round" opacity="${(0.55 * (1 - meet)).toFixed(3)}"/>`;
  const bridge = meet > 0.01 ? `<ellipse cx="${CX}" cy="${((L.m.cy + R.m.cy) / 2).toFixed(1)}" rx="${(46 + 8 * pulse).toFixed(1)}" ry="${(L.m.ry * 0.85).toFixed(1)}" fill="${RED}" opacity="${(0.5 * meet * (1 - clamp(p.seam * 1.5)) * pulse).toFixed(3)}" filter="url(#${id}glow)"/>` : "";
  const inO = 1 - clamp((p.low - 0.2) * 2.5);
  const inward = [-1, 1].map((s) => arrow([[CX + s * 270, T.cy - 175], [CX + s * 95, T.cy - 175]], RED, clamp(p.mid * 1.6), 10, inO)).join("");
  const check = p.fix > 0.01 ? `<g transform="translate(${CX} ${T.cy - 230}) scale(${back(clamp(p.fix)).toFixed(4)})"><circle r="46" fill="${GREEN}" stroke="#fff" stroke-width="6"/>
    <path d="M-20,2 L-6,16 L22,-14" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/></g>` : "";
  const art = `<rect x="-200" y="-200" width="${W + 400}" height="${H + 400}" fill="#FFFDF8"/>
    <path d="${body}" fill="#2F4A3E" opacity=".10" filter="url(#${id}blur)" transform="translate(0 14)"/>
    <path d="${body}" fill="url(#${id}skin)" stroke="#E0A98A" stroke-width="5"/>
    ${clav}
    <path d="M${CX},170 V${T.cy - 60}" stroke="#C98F74" stroke-width="16" stroke-linecap="round" opacity=".12"/>
    ${L.back}${R.back}${cleft}${bridge}${L.front}${R.front}${inward}${check}`;
  const corner = (k: number): V => [CX + k * (T.off - T.rx - 4), T.cy + 30]; // inner lower corner of each pocket
  const top = (k: number): V => [CX + k * T.off, T.cy - T.ry - 20];
  return { art, anchors: { left: [L.m.cx, L.m.cy] as V, right: [R.m.cx, R.m.cy] as V, mid: [CX, T.cy] as V,
    cornerL: corner(-1), cornerR: corner(1), topL: top(-1), topR: top(1) } };
};

// ── cross-section from above (front up) ────────────────────────────────────────────────────────────────────────
const X0 = 130, X1 = 810, BACK = { cy: 600, rx: 340, ry: 215 };
const archY = (x: number) => 330 + 262 * ((x - CX) / 380) ** 2; // normal front wall
const wallY = (x: number, p: PectusParams) =>
  archY(x) + 78 * p.sink * Math.exp(-(((x - CX + 14 * p.deep) / 140) ** 2)) + 40 * p.deep * Math.exp(-(((x - (CX - 150)) / 120) ** 2));
const xs = (a: number, b: number, n: number) => Array.from({ length: n + 1 }, (_, i) => mix(a, b, i / n));

export const pectusScene = (id: string, p: PectusParams, f: number) => {
  const front = xs(X0, X1, 60).map((x) => [x, wallY(x, p)] as V);
  const backArc: V[] = xs(0, Math.PI, 40).map((a) => [CX + BACK.rx * Math.cos(a), BACK.cy + BACK.ry * Math.sin(a)]);
  // implants: equal domes sitting on the muscle; the base follows the wall, so the deeper side sits lower and tilts
  const domes = [-1, 1].map((s) => {
    const c = CX + s * 178, half = 124, hgt = 92 * p.implants;
    const pts = xs(c - half, c + half, 40).map((x) => { // dome raised along the wall normal, so it sits flush on a curved wall
      const u = (x - c) / half, y0 = wallY(x, p) - 26, dy = (wallY(x + 2, p) - wallY(x - 2, p)) / 4, n = Math.hypot(1, dy);
      const h = hgt * Math.pow(Math.max(0, 1 - u * u), 0.62);
      return [x + (dy / n) * h, y0 - h / n] as V;
    });
    const baseLine = xs(c + half, c - half, 16).map((x) => [x, wallY(x, p) - 26] as V);
    const apex = pts.reduce((a, b) => (b[1] < a[1] ? b : a));
    return { s, c, pts, baseLine, apex, hgt };
  });
  const domeTop = (x: number) => {
    let y = Infinity;
    for (const d of domes) {
      if (d.hgt < 1) continue;
      for (let i = 1; i < d.pts.length; i++) if (x >= d.pts[i - 1][0] && x <= d.pts[i][0]) {
        const t = (x - d.pts[i - 1][0]) / (d.pts[i][0] - d.pts[i - 1][0]);
        y = Math.min(y, mix(d.pts[i - 1][1], d.pts[i][1], t));
      }
    }
    return y;
  };
  // skin: fat over the wall, lifted by the implants
  const skin = xs(70, 870, 80).map((x) => {
    const wx = Math.min(X1, Math.max(X0, x));
    const edge = x < X0 || x > X1 ? Math.min(1, Math.abs(x - wx) / 60) : 0;
    return [x, Math.min(wallY(wx, p) - 62 + 40 * edge * edge, domeTop(x) - 30)] as V;
  });
  const smooth = skin.map((q, i) => [q[0], (skin[Math.max(0, i - 1)][1] + 2 * q[1] + skin[Math.min(skin.length - 1, i + 1)][1]) / 4] as V);
  const outerBack: V[] = xs(0, Math.PI, 40).map((a) => [CX + 400 * Math.cos(a), BACK.cy + 4 + 262 * Math.sin(a)]);
  const body = spline([...smooth, ...outerBack.filter((q) => q[0] < 868 && q[0] > 72)], true);
  const cavity = poly([...front, ...backArc]) + " Z";
  const rib = poly([...front, ...backArc]) + " Z";
  const muscle = (s: number) => {
    const a = s < 0 ? X0 + 50 : CX + 70, b = s < 0 ? CX - 70 : X1 - 50;
    const top = xs(a, b, 24).map((x) => [x, wallY(x, p) - 30] as V), bot = xs(b, a, 24).map((x) => [x, wallY(x, p) - 4] as V);
    return `<path d="${spline([...top, ...bot], true)}" fill="url(#${id}musc)" opacity=".95"/>`;
  };
  const sy = wallY(CX, p);
  const sternum = `<rect x="${CX - 52}" y="${(sy - 14).toFixed(1)}" width="104" height="30" rx="15" fill="#F6EEDF" stroke="#B89A72" stroke-width="5"/>`;
  const spine = `<g transform="translate(${CX} ${BACK.cy + BACK.ry - 70})"><path d="M-14,40 L-10,120 L10,120 L14,40 Z" fill="#F6EEDF" stroke="#B89A72" stroke-width="5"/>
    <ellipse cx="0" cy="0" rx="58" ry="46" fill="#F6EEDF" stroke="#B89A72" stroke-width="6"/><circle cx="0" cy="62" r="16" fill="#E3ECF0" stroke="#B89A72" stroke-width="4"/></g>`;
  const heart = `<path d="${spline([[CX - 150, 470 + 60 * p.sink], [CX - 60, 420 + 70 * p.sink], [CX + 60, 450 + 40 * p.sink], [CX + 90, 560], [CX - 20, 640], [CX - 150, 600]], true)}" fill="#F2B7AB" opacity=".55"/>`;
  const lungs = [-1, 1].map((s) => `<ellipse cx="${CX + s * 205}" cy="${560 + 20 * p.sink * (s < 0 ? 1 : 0.4)}" rx="118" ry="128" fill="#E6EEF2" stroke="#C9D8DF" stroke-width="4"/>`).join("");
  const gel = domes.map((d) => d.hgt < 1 ? "" : `<g filter="url(#${id}sh)"><path d="${poly([...d.pts, ...d.baseLine])} Z" fill="url(#${id}gel)" stroke="#6E9CBF" stroke-width="5" stroke-linejoin="round"/>
    <ellipse cx="${(d.apex[0] + 30).toFixed(1)}" cy="${(d.apex[1] + 30).toFixed(1)}" rx="40" ry="16" fill="#fff" opacity=".55"/></g>`).join("");
  // dip highlight + arrows into the dip
  const pulse = 0.55 + 0.45 * Math.sin(f / 5);
  const dipX = CX - 60 * p.deep;
  const glow = p.hint > 0.01 ? `<ellipse cx="${dipX.toFixed(1)}" cy="${(wallY(dipX, p) - 10).toFixed(1)}" rx="${(150 + 40 * p.deep).toFixed(1)}" ry="60" fill="${RED}" opacity="${(0.3 * p.hint * pulse).toFixed(3)}" filter="url(#${id}glow)"/>` : "";
  // normal wall as a dashed green ghost: the eye compares the real wall against it
  const ghostO = clamp(p.sink * 1.5) * clamp(1 - p.implants * 1.5);
  const ghost = ghostO > 0.01 ? `<path d="${poly(xs(X0, X1, 60).map((x) => [x, archY(x) - 4] as V))}" fill="none" stroke="${GREEN}" stroke-width="6" stroke-dasharray="14 11" stroke-linecap="round" opacity="${ghostO.toFixed(3)}"/>
    <text x="${CX + 200}" y="${(archY(CX + 200) - 92).toFixed(1)}" text-anchor="middle" font-family="${FONT}" font-weight="800" font-size="34" fill="${GREEN}" opacity="${ghostO.toFixed(3)}">BÌNH THƯỜNG</text>` : "";
  const fade = clamp(1 - p.implants * 1.5);
  const dipArrow = arrow([[CX, archY(CX) - 70], [CX, sy - 36]], RED, clamp(p.hint) * fade, 10);
  const deepArrow = arrow([[CX - 150, archY(CX - 150) - 70], [CX - 150, wallY(CX - 150, p) - 40]], RED, clamp(p.deep * 1.3) * fade, 10);
  // where the slice is: a small torso icon with the cut line across the chest
  const inset = `<g transform="translate(66 46) scale(0.15)" opacity=".9"><path d="${spline(TORSO.map(([x, y]) => [x, Math.min(y, 900)] as V))}" fill="#F4D2BA" stroke="#C98F74" stroke-width="26"/>
    <path d="M${CX - 470},500 H${CX + 470}" stroke="${RED}" stroke-width="36" stroke-dasharray="70 40" stroke-linecap="round"/></g>
    <text x="226" y="96" font-family="${FONT}" font-weight="700" font-size="30" fill="#5C6F66">Mặt cắt ngang ngực</text>
    <text x="226" y="134" font-family="${FONT}" font-weight="600" font-size="26" fill="#8A9A92">nhìn từ trên xuống</text>`;
  // level: dashed line at the higher apex; red bracket down to the lower one
  let level = "";
  if (p.level > 0.01) {
    const [hi, lo] = domes[0].apex[1] < domes[1].apex[1] ? [domes[0], domes[1]] : [domes[1], domes[0]];
    const k = clamp(p.level), y = hi.apex[1] - 14, x0 = 90, x1 = 850, L = x1 - x0;
    level = `<path d="M${x0},${y.toFixed(1)} H${x1}" stroke="${INK}" stroke-width="5" stroke-dasharray="16 12" stroke-dashoffset="${(L * (1 - k)).toFixed(1)}" opacity="${k.toFixed(3)}"/>
      ${arrow([[lo.apex[0], y + 6], [lo.apex[0], lo.apex[1] - 22]], RED, clamp((p.level - 0.3) / 0.5), 10)}
      ${pill(hi.apex[0], y - 64, "NHÔ", GREEN, clamp((p.level - 0.35) / 0.4))}${pill(lo.apex[0] + lo.s * 10, y - 64, "XẸP", RED, clamp((p.level - 0.5) / 0.4))}`;
  }
  const art = `<rect x="-200" y="-200" width="${W + 400}" height="${H + 400}" fill="#FFFDF8"/>
    ${inset}
    <path d="${body}" fill="url(#${id}fat)" stroke="#E2AE84" stroke-width="6" filter="url(#${id}sh)"/>
    <path d="${cavity}" fill="url(#${id}cav)"/>${lungs}${heart}
    <path d="${rib}" fill="none" stroke="#B89A72" stroke-width="30" stroke-linejoin="round"/>
    <path d="${rib}" fill="none" stroke="#F6EEDF" stroke-width="19" stroke-linejoin="round"/>
    ${sternum}${spine}${muscle(-1)}${muscle(1)}${ghost}${glow}${gel}${dipArrow}${deepArrow}${level}`;
  return { art, anchors: { sternum: [CX, sy] as V, left: domes[0].apex, right: domes[1].apex } };
};

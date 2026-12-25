// Parametric front-view eye (port of an episode's anat.js eyeFront, Owner G2 14/12/2026): returns an SVG string, so
// every parameter can be interpolated per frame. Deterministic (hash noise, no Math.random).
// Unlike anat.js the iris stays put while the lid moves: `open` lifts/lowers the upper lid over a fixed iris.

export type EyeParams = {
  open: number; // upper-lid height (px): 62 normal, higher = sclera shows above the iris (trợn), lower = droop (đờ)
  fold: number; // crease height above the lid (mí)
  hood: number; // skin hanging over the outer corner (px)
  tilt: number; // outer corner up (+) / down (−) in px (đuôi mắt)
  w: number; // eye width
  brow: number; // brow height above the eye centre
  hollow: number; // 0–1 shadow under the brow (mắt hốc)
  blink: number; // 0–1 lid closing (blinks)
};

export const EYE_DEFAULT: EyeParams = { open: 62, fold: 30, hood: 0, tilt: 0, w: 290, brow: 160, hollow: 0.3, blink: 0 };

type V = [number, number];
const rnd = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const P = (p: V) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`;
const bz = (p: V[], t: number): V => { const u = 1 - t; return [0, 1].map((k) => u * u * u * p[0][k] + 3 * u * u * t * p[1][k] + 3 * u * t * t * p[2][k] + t * t * t * p[3][k]) as V; };
const bzd = (p: V[], t: number): V => { const u = 1 - t; return [0, 1].map((k) => 3 * u * u * (p[1][k] - p[0][k]) + 6 * u * t * (p[2][k] - p[1][k]) + 3 * t * t * (p[3][k] - p[2][k])) as V; };
const cp = (p: V[]) => `M${P(p[0])} C${P(p[1])} ${P(p[2])} ${P(p[3])}`;
const rev = (p: V[]) => `C${P(p[2])} ${P(p[1])} ${P(p[0])}`;
const unit = (v: V): V => { const m = Math.hypot(v[0], v[1]) || 1; return [v[0] / m, v[1] / m]; };
const shift = (p: V[], dy: number) => p.map((q) => [q[0], q[1] + dy] as V);

export const eyeDefs = (id: string) => `
<filter id="${id}b3"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="${id}b8" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>
<filter id="${id}b18" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="18"/></filter>
<filter id="${id}lift" x="-10%" y="-10%" width="120%" height="125%"><feDropShadow dx="0" dy="18" stdDeviation="20" flood-color="#6B3B26" flood-opacity=".22"/></filter>
<radialGradient id="${id}face" cx=".5" cy=".42" r=".75"><stop offset="0" stop-color="#FBE7DA"/><stop offset=".7" stop-color="#F1CDB8"/><stop offset="1" stop-color="#E2B097"/></radialGradient>
<linearGradient id="${id}lid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F3D2C0"/><stop offset=".65" stop-color="#F8E0D2"/><stop offset="1" stop-color="#E8B9A4"/></linearGradient>
<linearGradient id="${id}fold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F6D8C7"/><stop offset="1" stop-color="#E2AC94"/></linearGradient>
<radialGradient id="${id}hollow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#9C5E47" stop-opacity=".55"/><stop offset="1" stop-color="#9C5E47" stop-opacity="0"/></radialGradient>
<radialGradient id="${id}scl" cx=".5" cy=".45" r=".62"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".72" stop-color="#F3F1EE"/><stop offset="1" stop-color="#D9CFC8"/></radialGradient>
<radialGradient id="${id}iris" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#4A2A1C"/><stop offset=".42" stop-color="#7E4D33"/><stop offset=".7" stop-color="#A36B49"/><stop offset=".92" stop-color="#6E4129"/><stop offset="1" stop-color="#2E1A10"/></radialGradient>`;

export type EyeMarks = { crease: V; browLow: V; outer: V; iris: V };

// One eye. side "R": outer corner on the right of the picture, "L": on the left.
export const eyeSvg = (id: string, cx: number, cy: number, side: "L" | "R", e: EyeParams): { svg: string; marks: EyeMarks } => {
  const s = side === "R" ? 1 : -1, w = e.w, lo = 40, r = 0.2 * w;
  const ix = cx - (s * w) / 2, ox = cx + (s * w) / 2, iy = cy + 6, oy = cy - e.tilt;
  const closed = -lo * 0.95, up = e.open + (closed - e.open) * e.blink;
  const lidUp = (h: number): V[] => [[ix, iy], [ix + s * w * 0.2, cy - h * 1.3], [ox - s * w * 0.32, oy - h * 1.2], [ox, oy]];
  const Up = lidUp(up);
  const Lo: V[] = [[ox, oy], [ox - s * w * 0.22, oy + lo * 1.15], [ix + s * w * 0.3, iy + lo * 1.3], [ix, iy]];
  const fold = e.fold, crTop = Math.max(up, 20); // the crease sits on the lid but does not fall into the blink
  const Cr: V[] = [[ix + s * w * 0.1, iy - 18], [ix + s * w * 0.2, cy - crTop * 1.3 - fold * 1.55],
    [ox - s * w * 0.3, oy - crTop * 1.2 - fold * 1.4], [ox + s * 10, oy - 16 - fold * 0.5]];
  // iris fixed: placed as under a normal lid (open 62, 12 px covered)
  const apexRef = bz([[ix, iy], [ix + s * w * 0.2, cy - 62 * 1.3], [ox - s * w * 0.32, cy - 62 * 1.2], [ox, cy]], 0.45);
  const apex = bz(Up, 0.45), icx = cx - s * w * 0.02, icy = apexRef[1] + r - 12;
  const eyeD = `${cp(Up)} C${P(Lo[1])} ${P(Lo[2])} ${P(Lo[3])} Z`;
  const k = w / 300;
  // brow, hair by hair
  const B: V[] = [[ix - s * 34, cy - e.brow + 22], [cx - s * w * 0.05, cy - e.brow - 34], [ox + s * 26, cy - e.brow + 40]];
  const qb = (t: number): V => { const u = 1 - t; return [0, 1].map((j) => u * u * B[0][j] + 2 * u * t * B[1][j] + t * t * B[2][j]) as V; };
  const qd = (t: number): V => [0, 1].map((j) => 2 * (1 - t) * (B[1][j] - B[0][j]) + 2 * t * (B[2][j] - B[1][j])) as V;
  let hair = "";
  for (let i = 0; i < 130; i++) {
    const t = Math.min(1, Math.max(0, i / 129 + (rnd(i + 7) - 0.5) * 0.02)), b = qb(t), tg = unit(qd(t));
    let n: V = [-tg[1], tg[0]]; if (n[1] > 0) n = [-n[0], -n[1]];
    const th = 30 * k * (1 - 0.6 * t) * Math.min(1, t / 0.06 + 0.35), off = (rnd(i * 3 + 1) - 0.5) * th;
    const p: V = [b[0] + n[0] * off, b[1] + n[1] * off], a = (1 - t) * 1.0 + 0.18 + (rnd(i) - 0.5) * 0.2;
    const d: V = [tg[0] * Math.cos(a) + n[0] * Math.sin(a), tg[1] * Math.cos(a) + n[1] * Math.sin(a)], L = (20 + 10 * rnd(i * 5)) * k;
    const end: V = [p[0] + d[0] * L, p[1] + d[1] * L], m: V = [p[0] + d[0] * L * 0.5 + tg[0] * 4, p[1] + d[1] * L * 0.5 + tg[1] * 4];
    hair += `<path d="M${P(p)} Q${P(m)} ${P(end)}" stroke="${rnd(i * 11) > 0.45 ? "#4A3326" : "#6E5040"}"/>`;
  }
  let fib = "";
  for (let j = 0; j < 48; j++) {
    const a = (j / 48) * Math.PI * 2 + rnd(j) * 0.05, r0 = r * 0.42, r1 = r * (0.86 + 0.08 * rnd(j + 3));
    fib += `<line x1="${(icx + Math.cos(a) * r0).toFixed(1)}" y1="${(icy + Math.sin(a) * r0).toFixed(1)}" x2="${(icx + Math.cos(a) * r1).toFixed(1)}" y2="${(icy + Math.sin(a) * r1).toFixed(1)}" stroke="${j % 2 ? "#D8A47C" : "#3C2216"}" stroke-width="${j % 2 ? 2 : 1.6}" opacity=".45"/>`;
  }
  let lash = "";
  for (let i = 0; i < 24; i++) {
    const t = 0.16 + 0.82 * ((i + 0.6 * rnd(i + 40)) / 24), p = bz(Up, t), tg = unit(bzd(Up, t));
    let n: V = [-tg[1], tg[0]]; if (n[1] > 0) n = [-n[0], -n[1]];
    const L = (12 + 22 * t ** 1.3) * (0.75 + 0.5 * rnd(i + 9)) * k, lean = s * (0.35 + 1.2 * t);
    const m: V = [p[0] + n[0] * L * 0.6, p[1] + n[1] * L * 0.6];
    const end: V = [p[0] + (n[0] * 0.6 + lean * 0.8) * L, p[1] + (n[1] * 0.75 - 0.15) * L];
    lash += `<path d="M${P(p)} Q${P(m)} ${P(end)}" stroke-width="${((2.2 + 1.4 * rnd(i + 3)) * k).toFixed(2)}"/>`;
  }
  let lowLash = "";
  for (let i = 0; i < 9; i++) {
    const t = 0.25 + 0.6 * (i / 8), p = bz(Lo, t), tg = unit(bzd(Lo, t));
    let n: V = [-tg[1], tg[0]]; if (n[1] < 0) n = [-n[0], -n[1]];
    const L = (6 + 6 * t) * k;
    lowLash += `<path d="M${P(p)} L${P([p[0] + n[0] * L + s * 3, p[1] + n[1] * L])}"/>`;
  }
  const hood = e.hood;
  const hoodD = hood > 0.5 ? `M${P(bz(Cr, 0.42))} C${P([cx + s * w * 0.3, Cr[1][1] + fold * 0.6])} ${P([ox + s * 46, oy - 52])} ${P([ox + s * 40, oy + hood])}
    C${P([ox - s * 16, oy + hood * 0.35])} ${P([cx + s * w * 0.22, apex[1] + 4])} ${P(bz(Up, 0.52))} Z` : "";
  const hollowY = (cy - up - fold * 1.2 + cy - e.brow) / 2;
  const svg = `<g>
    <ellipse cx="${cx}" cy="${hollowY.toFixed(1)}" rx="${w * 0.56}" ry="${Math.max(20, (e.brow - up - fold) * 0.55 + 14).toFixed(1)}" fill="url(#${id}hollow)" opacity="${e.hollow.toFixed(3)}" filter="url(#${id}b18)"/>
    <ellipse cx="${cx}" cy="${cy + lo + 30}" rx="${w * 0.45}" ry="26" fill="url(#${id}hollow)" opacity=".22" filter="url(#${id}b18)"/>
    <path d="M${P(qb(0))} Q${P(B[1])} ${P(qb(1))}" fill="none" stroke="#7A5A47" stroke-width="22" stroke-linecap="round" opacity=".28" filter="url(#${id}b3)"/>
    <g fill="none" stroke-width="${(2.6 * k).toFixed(2)}" stroke-linecap="round" opacity=".85">${hair}</g>
    <path d="${cp(Up)} L${P(Cr[3])} ${rev(Cr)} Z" fill="url(#${id}lid)"/>
    <path d="${cp(shift(Cr, 5))}" fill="none" stroke="#7E4A39" stroke-width="12" opacity=".2" filter="url(#${id}b3)"/>
    <path d="${cp(Cr)}" fill="none" stroke="#A86A55" stroke-width="5" stroke-linecap="round"/>
    <clipPath id="${id}ce${side}"><path d="${eyeD}"/></clipPath>
    <path d="${eyeD}" fill="url(#${id}scl)"/>
    <g clip-path="url(#${id}ce${side})">
      <ellipse cx="${ix + s * 16}" cy="${iy}" rx="40" ry="30" fill="#E7B3A8" opacity=".45" filter="url(#${id}b8)"/>
      <ellipse cx="${ox - s * 14}" cy="${oy}" rx="34" ry="26" fill="#DDB3A6" opacity=".35" filter="url(#${id}b8)"/>
      <circle cx="${icx}" cy="${icy}" r="${r}" fill="url(#${id}iris)"/>${fib}
      <circle cx="${icx}" cy="${icy}" r="${r * 0.6}" fill="none" stroke="#C99167" stroke-width="3" opacity=".45"/>
      <circle cx="${icx}" cy="${icy}" r="${r * 0.97}" fill="none" stroke="#24140C" stroke-width="${r * 0.09}" opacity=".55"/>
      <circle cx="${icx}" cy="${icy}" r="${r * 0.38}" fill="#120B08"/>
      <ellipse cx="${icx + r * 0.3}" cy="${icy - r * 0.34}" rx="${r * 0.18}" ry="${r * 0.13}" fill="#fff" opacity=".92"/>
      <circle cx="${icx - r * 0.34}" cy="${icy + r * 0.3}" r="${r * 0.06}" fill="#fff" opacity=".6"/>
      <path d="${cp(shift(Up, 10))}" fill="none" stroke="#3B2418" stroke-width="30" opacity=".28" filter="url(#${id}b8)"/>
    </g>
    <ellipse cx="${ix + s * 13}" cy="${iy + 1}" rx="13" ry="10" fill="#E08A82"/><ellipse cx="${ix + s * 10}" cy="${iy - 2}" rx="4" ry="3" fill="#fff" opacity=".7"/>
    <path d="${cp(shift(Up, -9))}" fill="none" stroke="#DDAA94" stroke-width="5" opacity=".75"/>
    <path d="${cp(Up)}" fill="none" stroke="#2B1D16" stroke-width="${6 * k}" stroke-linecap="round"/>
    <path d="${cp(Lo)}" fill="none" stroke="#9A6553" stroke-width="4"/>
    <path d="${cp(shift(Lo, 24))}" fill="none" stroke="#C48C76" stroke-width="3" opacity=".45"/>
    <g fill="none" stroke="#2B1D16" stroke-linecap="round" opacity=".92">${lash}</g>
    <g fill="none" stroke="#4A3326" stroke-width="2.4" stroke-linecap="round" opacity=".8">${lowLash}</g>
    ${hoodD ? `<path d="M${P(bz(Up, 0.52))} C${P([cx + s * w * 0.22, apex[1] + 14])} ${P([ox - s * 16, oy + hood * 0.4 + 12])} ${P([ox + s * 40, oy + hood + 10])}" fill="none" stroke="#6B3B26" stroke-width="18" opacity=".3" filter="url(#${id}b8)"/>
      <path d="${hoodD}" fill="url(#${id}fold)"/><path d="${hoodD}" fill="none" stroke="#B57A64" stroke-width="4"/>` : ""}
  </g>`;
  // brow lower edge straight above the crease apex (for the crease–brow distance mark)
  const crease = bz(Cr, 0.5), tb = Math.min(1, Math.max(0, (crease[0] - B[0][0]) / (B[2][0] - B[0][0])));
  const browLine = qb(tb);
  return { svg, marks: { crease, browLow: [crease[0], browLine[1] + 14 * k], outer: [ox, oy], iris: [icx, icy] } };
};

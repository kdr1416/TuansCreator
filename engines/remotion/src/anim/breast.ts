// Parametric side-view (sagittal) breast cut for implant stories (Owner 15/12/2026). Returns SVG strings in card-local space (940 × 930, patient
// faces right) so every parameter can be interpolated per frame. Deterministic: no Math.random.

export type BreastParams = {
  capsule: number; // 0 soft thin shell → 1 thick fibrous capsule (bao xơ)
  contract: number; // 0–1 capsule tightens and wrinkles (co rút)
  squeeze: number; // 0–1 implant squeezed round and high, breast hard and lifted (bóp chặt, méo)
  arrows: number; // 0–1 inward squeeze arrows
  fold: number; // 0–1 new fold drawn and lowered (đi lại chân ngực); old fold stays dashed
  pocket: number; // 0–1 new pocket outline drawn (tạo khoang mới)
  out: number; // 0–1 old implant with its capsule lifted out (bỏ túi ra)
  fresh: number; // 0–1 new implant lowered into the new pocket (đặt túi mới)
  check: number; // 0–1 green ✔ badge (vừa)
  clear: number; // 0–1 the lifted-out old implant fades away
  // Oversized implant, pseudo-capsule, inflamed pocket
  big: number; // 0–1 implant grows too big for the chest (túi quá to)
  room: number; // 0–1 the natural pocket drawn red-dashed: the implant overflows it (khoang không đủ chỗ)
  sag: number; // 0–1 implant and fold pushed down; red low fold + arrow, old fold dashed (đè tụt chân ngực)
  inflame: number; // 0–1 the implant bed turns red and swollen (sung huyết, phù nề)
  // Compare against a right-size ghost
  fit: number; // 0–1 green dashed right-size implant drawn, tagged "VỪA" (cỡ vừa khung ngực)
  huge: number; // 0–1 extra growth on top of `big` (túi quá to, rõ ràng)
  frame: number; // 0–1 bracket on the chest wall = base width of the chest; red extensions where the implant overruns
  over: number; // 0–1 the implant part outside the right-size ghost tinted red, pulsing (phần dư, không đủ chỗ)
  press: number; // 0–1 the tissue squeezes the implant in a beat (bó chặt)
  // Ruptured implant
  crack: number; // 0–1 red zigzag crack drawn across the implant front (túi vỡ)
  leak: number; // 0–1 gel beads ooze out of the crack into the space round the implant (gel thoát ra)
  side: number; // 0–1 card flips to the other breast (mirror); switch state with an "ease":"snap" key at the half-way point
  peel: number; // 0–1 the capsule shell alone lifts off the implant to the upper right (bóc bao xơ)
  half: number; // 0–1 the lifted shell trims to its middle half (bóc bán phần)
  jar: number; // 0–1 specimen jar "XÉT NGHIỆM" appears and the lifted shell drops into it (thử mô học)
  // Empty pocket closes; implant sizes S → M → L
  shrink: number; // 0–1 the empty pocket sticks together and the breast gets smaller (dính lại, co lại)
  sml: number; // 0–1 S/M/L chips show and the pocket follows `cup`
  cup: number; // 0 S · 0.5 M · 1 L (only while sml > 0)
};

export const BREAST_DEFAULT: BreastParams = { capsule: 0, contract: 0, squeeze: 0, arrows: 0, fold: 0, pocket: 0, out: 0, fresh: 0, check: 0, clear: 0, big: 0, room: 0, sag: 0, inflame: 0, fit: 0, huge: 0, frame: 0, over: 0, press: 0, crack: 0, leak: 0, side: 0, peel: 0, half: 0, jar: 0, shrink: 0, sml: 0, cup: 0 };

export const CARD_W = 940, CARD_H = 930;
type V = [number, number];
const P = (p: V) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`;
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp = (t: number) => Math.min(1, Math.max(0, t));
const hex = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
const mixC = (a: string, b: string, t: number) => {
  const [x, y] = [hex(a), hex(b)];
  return "#" + x.map((v, i) => Math.round(mix(v, y[i], t)).toString(16).padStart(2, "0")).join("");
};
const smooth = (t: number) => t * t * (3 - 2 * t);

// closed Catmull-Rom spline through points → cubic Béziers
const spline = (pts: V[], closed = true) => {
  const n = pts.length, at = (i: number) => pts[closed ? (i + n) % n : Math.max(0, Math.min(n - 1, i))];
  let d = `M${P(pts[0])}`;
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const [p0, p1, p2, p3] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    d += ` C${P([p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6])} ${P([p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6])} ${P(p2)}`;
  }
  return closed ? d + " Z" : d;
};

// geometry ----------------------------------------------------------------------------------------------------
const RIB_X = 108, MUSCLE_X = 214, SKIN_X = 236, BX = 222; // implant back sits on the muscle
const CY0 = 440, H0 = 180, P0 = 218; // natural implant: centre height, half base, projection
const FOLD0 = CY0 + H0 + 82; // natural fold (chân ngực)
const FOLD_DROP = 78; // new fold, lower
const BIG_CY = 50, BIG_H = 40, BIG_P = 50, SAG_CY = 70; // oversized implant: lower, taller, deeper; sag pushes it down
const NATURAL: Shape = { cy: CY0, h: H0, p: P0, e: 0.52, a: 0.16, wr: 0, ph: 0 };

type Shape = { cy: number; h: number; p: number; e: number; a: number; wr: number; ph: number };

const HUGE_CY = 22, HUGE_H = 46, HUGE_P = 66;
const implantShape = (s: BreastParams, f = 0): Shape => {
  const q = smooth(s.squeeze), b = smooth(s.big), g = smooth(s.sag), u = s.huge;
  const beat = s.press * Math.pow(Math.abs(Math.sin((f * Math.PI) / 15)), 3); // in step with the squeeze arrows
  return { cy: mix(CY0, CY0 - 40, q) + BIG_CY * b + SAG_CY * g + HUGE_CY * u, h: mix(H0, H0 - 38, q) + BIG_H * b + HUGE_H * u + 8 * beat,
    p: mix(P0, P0 - 8, q) + BIG_P * b + HUGE_P * u - 22 * beat,
    e: mix(0.52, 0.66, q), a: mix(0.16, 0, q) + 0.1 * g, wr: 3.2 * s.contract * q, ph: 0.6 };
};

// outline of a teardrop implant lying on the chest wall: t ∈ [−1, 1] top → bottom; `grow` offsets it outward
const outline = (sh: Shape, grow = 0, wr = sh.wr, n = 56): V[] => {
  const pts: V[] = [];
  for (let i = 0; i <= n; i++) {
    const t = -1 + (2 * i) / n;
    const body = Math.pow(Math.max(0, 1 - t * t), sh.e) * (1 + sh.a * t);
    const wav = wr * Math.sin(t * Math.PI * 4.5 + sh.ph) * Math.pow(Math.max(0, 1 - t * t), 1.4) * (t < 0 ? 1 : 0.5);
    pts.push([BX + (sh.p + grow) * body + wav, sh.cy + (sh.h + grow) * t]);
  }
  // flat back on the muscle with soft corners
  pts.push([BX - 2 - grow * 0.15, sh.cy + (sh.h + grow) * 0.96], [BX - 4 - grow * 0.15, sh.cy], [BX - 2 - grow * 0.15, sh.cy - (sh.h + grow) * 0.96]);
  return pts;
};

const pointAt = (sh: Shape, t: number, grow = 0): V => {
  const body = Math.pow(Math.max(0, 1 - t * t), sh.e) * (1 + sh.a * t);
  return [BX + (sh.p + grow) * body, sh.cy + (sh.h + grow) * t];
};

// skin contour from the chest above to the chest below, wrapping the implant
const lerpShape = (a: Shape, b: Shape, t: number): Shape =>
  ({ cy: mix(a.cy, b.cy, t), h: mix(a.h, b.h, t), p: mix(a.p, b.p, t), e: mix(a.e, b.e, t), a: mix(a.a, b.a, t), wr: mix(a.wr, b.wr, t), ph: a.ph });

// skin wraps the old implant; once it is out the breast relaxes to the new pocket (a little empty until the new one is in)
const skin = (sh: Shape, s: BreastParams) => {
  const o = smooth(s.out), q = smooth(s.squeeze) * (1 - o), ps = pocketShape(s);
  const bed = lerpShape(sh, ps, o * (1 - 0.75 * smooth(s.inflame))); // swollen bed stays full when inflamed
  sh = lerpShape(sh, { ...ps, p: ps.p * (1 - 0.12 * (1 - smooth(s.fresh))) }, o * (1 - 0.75 * smooth(s.inflame)));
  const low = (BIG_CY + BIG_H) * smooth(s.big) + SAG_CY * smooth(s.sag);
  const foldY = FOLD0 + FOLD_DROP * smooth(s.fold) - 26 * q + low * (1 - o * (1 - 0.75 * smooth(s.inflame)));
  const apex: V = [BX + sh.p + mix(80, 64, q), sh.cy + sh.h * mix(0.2, 0.06, q)];
  const top: V = [SKIN_X, CY0 - H0 - 140];
  const d = `M${SKIN_X},-40 L${P(top)} C${P([SKIN_X + mix(28, 70, q), top[1] + mix(110, 70, q)])} ${P([apex[0] - mix(40, 18, q), apex[1] - sh.h * mix(1.0, 0.95, q)])} ${P(apex)}`
    + ` C${P([apex[0] + mix(10, 4, q), apex[1] + sh.h * mix(0.95, 0.72, q)])} ${P([apex[0] - mix(150, 105, q), foldY + mix(30, 12, q)])} ${P([SKIN_X, foldY])} L${SKIN_X},${CARD_H + 40}`;
  return { d, apex, foldY, bed };
};

// art ---------------------------------------------------------------------------------------------------------
export const breastDefs = (id: string) => `
<linearGradient id="${id}fat" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#F7D9A8"/><stop offset=".55" stop-color="#FBE6C3"/><stop offset="1" stop-color="#FDF0DA"/></linearGradient>
<linearGradient id="${id}musc" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#B8574D"/><stop offset=".6" stop-color="#D67A6C"/><stop offset="1" stop-color="#E39A8B"/></linearGradient>
<radialGradient id="${id}gel" cx=".62" cy=".38" r=".75"><stop offset="0" stop-color="#F4FAFE"/><stop offset=".55" stop-color="#D3E6F3"/><stop offset="1" stop-color="#A9C8DE"/></radialGradient>
<radialGradient id="${id}gelNew" cx=".62" cy=".38" r=".75"><stop offset="0" stop-color="#F6FCF9"/><stop offset=".55" stop-color="#D5EEE2"/><stop offset="1" stop-color="#A6D3BC"/></radialGradient>
<radialGradient id="${id}lung" cx="0" cy=".5" r="1"><stop offset="0" stop-color="#E3ECF0"/><stop offset="1" stop-color="#F3F7F8"/></radialGradient>
<filter id="${id}soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="${id}sh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#2F4A3E" flood-opacity=".22"/></filter>
<filter id="${id}glow" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="10"/></filter>
<marker id="${id}ar" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.2" markerHeight="3.2" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="#D7261E"/></marker>
<marker id="${id}ag" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.4" markerHeight="3.4" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="#1B8556"/></marker>`;

const chestWall = (id: string) => {
  const ribs = Array.from({ length: 11 }, (_, i) => {
    const y = -30 + i * 96;
    return `<ellipse cx="${RIB_X}" cy="${y}" rx="34" ry="40" fill="#F6EEDF" stroke="#C4A981" stroke-width="4"/>
      <ellipse cx="${RIB_X + 3}" cy="${y + 2}" rx="18" ry="24" fill="#EADBC0" opacity=".8"/>`;
  }).join("");
  const fibres = Array.from({ length: 9 }, (_, i) => {
    const y0 = -20 + i * 100;
    return `<path d="M${MUSCLE_X - 52},${y0} C${MUSCLE_X - 30},${y0 + 60} ${MUSCLE_X - 14},${y0 + 120} ${MUSCLE_X - 6},${y0 + 190}" stroke="#A9463D" stroke-width="2.5" fill="none" opacity=".35"/>`;
  }).join("");
  return `<rect x="-60" y="-60" width="${RIB_X + 10}" height="${CARD_H + 120}" fill="url(#${id}lung)"/>
    <rect x="${RIB_X - 40}" y="-60" width="80" height="${CARD_H + 120}" fill="#E9C9B4"/>
    ${ribs}
    <path d="M${MUSCLE_X - 64},-60 L${MUSCLE_X},-60 L${MUSCLE_X},${CARD_H + 60} L${MUSCLE_X - 64},${CARD_H + 60} Z" fill="url(#${id}musc)"/>
    ${fibres}
    <path d="M${MUSCLE_X},-60 V${CARD_H + 60}" stroke="#9E4A40" stroke-width="3" opacity=".55"/>`;
};

const tissue = (id: string, sk: ReturnType<typeof skin>, f: number) => {
  const area = `${sk.d} L${MUSCLE_X},${CARD_H + 40} L${MUSCLE_X},-40 Z`;
  // glandular lobules: soft blobs fixed in the tissue (deterministic)
  const lobes = Array.from({ length: 9 }, (_, i) => {
    const t = i / 8, a = -1.1 + 2.2 * t;
    const x = sk.apex[0] - 70 - 30 * Math.cos(a * 1.3), y = sk.apex[1] + 190 * Math.sin(a);
    return `<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="${(26 + 8 * Math.sin(i * 2.1)).toFixed(1)}" ry="${(16 + 5 * Math.cos(i * 1.7)).toFixed(1)}" transform="rotate(${(a * 50).toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)})" fill="#F3CF9C" stroke="#E2B27A" stroke-width="2" opacity=".55"/>`;
  }).join("");
  const nip = `<g transform="translate(${P(sk.apex)})">
    <path d="M-4,-24 C10,-24 14,-12 14,0 C14,12 10,24 -4,24" fill="#D9937F" stroke="#A8604F" stroke-width="3"/>
    <path d="M12,-9 C24,-9 26,9 12,9" fill="#C97E69" stroke="#A8604F" stroke-width="3"/></g>`;
  return `<path d="${area}" fill="url(#${id}fat)"/>
    <g clip-path="url(#${id}tis)">${lobes}<path d="${sk.d}" fill="none" stroke="#E8B98A" stroke-width="26" opacity=".45" filter="url(#${id}soft)"/></g>
    <path d="${sk.d}" fill="none" stroke="#9C5B45" stroke-width="5" stroke-linejoin="round"/>${nip}
    <clipPath id="${id}tis"><path d="${area}"/></clipPath>`;
};

const implantArt = (id: string, sh: Shape, s: BreastParams, f: number, gel = "gel", capsuleOn = true) => {
  const body = spline(outline(sh));
  const hi = pointAt(sh, -0.38), shimmer = 6 * Math.sin(f / 23);
  const c = capsuleOn ? s.capsule : 0, k = s.contract;
  const capGrow = mix(7, 12, c) - 4 * k;
  const capColor = mixC(mixC("#5FB58A", "#E58A2B", clamp(c * 1.2)), "#C8371F", k * 0.8);
  const cap = spline(outline(sh, capGrow, sh.wr + 3 * k * c));
  const fibres = c > 0.02 ? [0.55, 0.85].map((g, i) =>
    `<path d="${spline(outline({ ...sh, ph: i * 1.7 + f / 40 }, capGrow + (g - 0.7) * mix(4, 18, c), sh.wr + 3 * k * c + 1.5 * c))}" fill="none" stroke="#FFF3E6" stroke-width="2.4" stroke-dasharray="14 9" opacity="${(0.75 * c).toFixed(3)}"/>`).join("") : "";
  return `<path d="${body}" fill="url(#${id}${gel})" stroke="${gel === "gel" ? "#7EA6C2" : "#5DAA84"}" stroke-width="3.5"/>
    <ellipse cx="${(hi[0] - 30 + shimmer).toFixed(1)}" cy="${(hi[1] + 18).toFixed(1)}" rx="${(sh.p * 0.2).toFixed(1)}" ry="${(sh.h * 0.13).toFixed(1)}" fill="#fff" opacity=".7" transform="rotate(-28 ${(hi[0] - 30).toFixed(1)} ${(hi[1] + 18).toFixed(1)})"/>
    <path d="${spline(outline(sh, -18))}" fill="none" stroke="#fff" stroke-width="3" opacity=".35"/>
    ${capsuleOn ? `<path d="${cap}" fill="none" stroke="${capColor}" stroke-width="${mix(4, 22, c).toFixed(2)}" stroke-linejoin="round" opacity="${mix(0.85, 1, c).toFixed(3)}"/>${fibres}` : ""}`;
};

const arrowsArt = (id: string, sh: Shape, s: BreastParams, f: number) => {
  if (s.arrows <= 0.01) return "";
  const beat = Math.pow(Math.abs(Math.sin((f * Math.PI) / 15)), 3);
  return [-0.82, -0.3, 0.3, 0.82].map((t) => {
    const a = pointAt(sh, t, 20), b = pointAt(sh, t + 0.01, 20);
    let nx = b[1] - a[1], ny = -(b[0] - a[0]);
    const m = Math.hypot(nx, ny) || 1; nx /= m; ny /= m; // outward normal
    const r0 = 78 - 16 * beat, r1 = 30 - 10 * beat;
    const p0: V = [a[0] + nx * r0, a[1] + ny * r0], p1: V = [a[0] + nx * r1, a[1] + ny * r1];
    return `<path d="M${P(p0)} L${P(p1)}" stroke="#fff" stroke-width="16" stroke-linecap="round"/>
      <path d="M${P(p0)} L${P(p1)}" stroke="#D7261E" stroke-width="8" stroke-linecap="round" marker-end="url(#${id}ar)"/>`;
  }).join("").replace(/^/, `<g opacity="${s.arrows.toFixed(3)}">`) + "</g>";
};

const foldArt = (id: string, s: BreastParams, foldY: number) => {
  if (s.fold <= 0.01) return "";
  const o = clamp(s.fold * 5), x0 = SKIN_X - 30, x1 = SKIN_X + 330;
  return `<g opacity="${o.toFixed(3)}">
    <path d="M${x0},${FOLD0 - 26 * smooth(s.squeeze)} H${x1}" stroke="#8C8C8C" stroke-width="5" stroke-dasharray="16 12" opacity="${(1 - s.fresh).toFixed(3)}"/>
    <path d="M${x0},${foldY} H${x1}" stroke="#fff" stroke-width="13" stroke-linecap="round"/>
    <path d="M${x0},${foldY} H${x1}" stroke="#1B8556" stroke-width="7" stroke-linecap="round"/>
    ${foldY - FOLD0 > 22 && s.fresh < 0.5 ? `<path d="M${x1 - 40},${FOLD0 - 26 * smooth(s.squeeze) + 10} V${foldY - 12}" stroke="#1B8556" stroke-width="6" marker-end="url(#${id}ag)"/>` : ""}</g>`;
};

// crack across the implant front: zigzag drawn along its length, red with a white halo
const CRACK_T = [-0.34, -0.22, -0.12, 0.0, 0.1, 0.22];
const crackArt = (id: string, sh: Shape, s: BreastParams) => {
  if (s.crack <= 0.01) return "";
  const pts = CRACK_T.map((t, i) => pointAt(sh, t, -6 - (i % 2 ? 26 : 4)));
  const d = `M${pts.map(P).join(" L")}`;
  const dash = `pathLength="1" stroke-dasharray="${clamp(s.crack * 1.2).toFixed(4)} 2"`;
  return `<path d="${d}" fill="none" stroke="#fff" stroke-width="15" stroke-linejoin="round" stroke-linecap="round" ${dash}/>
    <path d="${d}" fill="none" stroke="#D7261E" stroke-width="7" stroke-linejoin="round" stroke-linecap="round" ${dash}/>`;
};

// gel beads seep out of the crack and spread along the implant surface, under the capsule (deterministic)
const leakArt = (id: string, sh: Shape, s: BreastParams, f: number) => {
  if (s.leak <= 0.01) return "";
  const v = smooth(clamp(s.leak));
  const beads = Array.from({ length: 9 }, (_, i) => {
    const side = i % 2 ? 1 : -1, reach = (0.08 + 0.09 * Math.floor(i / 2)) * side;
    const p = pointAt(sh, -0.1 + reach * v, 4 + 10 * v + 3 * Math.sin(f / 9 + i));
    const r = (9 + (i % 3) * 4) * clamp(v * 1.6 - i * 0.06);
    return r <= 0.5 ? "" : `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${r.toFixed(1)}" fill="#F6CF4E" stroke="#C9962B" stroke-width="3"/>
      <circle cx="${(p[0] - r * 0.3).toFixed(1)}" cy="${(p[1] - r * 0.3).toFixed(1)}" r="${(r * 0.32).toFixed(1)}" fill="#fff" opacity=".75"/>`;
  }).join("");
  return `<g opacity="${clamp(s.leak * 3).toFixed(3)}">${beads}</g>`;
};

// lifted capsule shell: thick fibrous ring flies out to the upper right, may trim to its middle half, then drops in the jar
const JAR: V = [700, 700];
const mir = (x: number, s: BreastParams) => CARD_W / 2 + (x - CARD_W / 2) * Math.cos(Math.PI * clamp(s.side)); // shell and jar sit outside the flip, so follow it by hand
const shellPos = (sh: Shape, s: BreastParams): { p: V; k: number } => {
  const c0: V = [mir(BX + sh.p * 0.45, s), sh.cy], up: V = [mir(640, s), 300], u = smooth(clamp(s.peel)), j = smooth(clamp((s.jar - 0.3) / 0.7));
  const lift: V = [mix(c0[0], up[0], u), mix(c0[1], up[1], u) - 120 * Math.sin(Math.PI * u) * 0.5];
  return { p: [mix(lift[0], mir(JAR[0], s), j), mix(lift[1], JAR[1] - 10, j)], k: mix(mix(1, 0.62, u), 0.34, j) };
};
const shellArt = (id: string, sh: Shape, s: BreastParams, f: number) => {
  if (s.peel <= 0.01) return "";
  const c = s.capsule, capGrow = mix(7, 12, c) - 4 * s.contract, cap = spline(outline(sh, capGrow, sh.wr + 3 * s.contract * c), false);
  const capColor = mixC(mixC("#5FB58A", "#E58A2B", clamp(c * 1.2)), "#C8371F", s.contract * 0.8);
  const keep = 1 - 0.5 * smooth(clamp(s.half)), dash = `pathLength="1" stroke-dasharray="${keep.toFixed(4)} 2" stroke-dashoffset="${(-(1 - keep) / 2).toFixed(4)}"`;
  const { p, k } = shellPos(sh, s), c0: V = [BX + sh.p * 0.45, sh.cy];
  return `<g transform="translate(${P(p)}) scale(${(k * Math.sign(Math.cos(Math.PI * clamp(s.side)) || 1)).toFixed(4)} ${k.toFixed(4)}) translate(${(-c0[0]).toFixed(1)} ${(-c0[1]).toFixed(1)})" filter="url(#${id}sh)">
    <path d="${cap}" fill="none" stroke="#fff" stroke-width="${(mix(4, 22, c) + 12).toFixed(1)}" stroke-linecap="round" ${dash}/>
    <path d="${cap}" fill="none" stroke="${capColor}" stroke-width="${mix(4, 22, c).toFixed(1)}" stroke-linecap="round" ${dash}/>
    <path d="${cap}" fill="none" stroke="#FFF3E6" stroke-width="2.6" stroke-dasharray="14 9" opacity="${(0.8 * c).toFixed(3)}" stroke-linecap="round"/></g>`;
};
const jarArt = (id: string, s: BreastParams, front: boolean) => {
  if (s.jar <= 0.01) return "";
  const a = clamp(s.jar / 0.3), k = 1 + 1.7 * (a - 1) ** 3 + 0.7 * (a - 1) ** 2, x = mir(JAR[0], s), y = JAR[1];
  const g = (body: string) => `<g transform="translate(${x} ${y}) scale(${k.toFixed(4)})" opacity="${clamp(a * 2).toFixed(3)}">${body}</g>`;
  return front
    ? g(`<rect x="-120" y="-70" width="240" height="230" rx="34" fill="#DCEFF6" opacity=".55" stroke="#7EA6C2" stroke-width="6"/>
      <rect x="-134" y="-112" width="268" height="54" rx="16" fill="#1B8556" stroke="#fff" stroke-width="5"/>
      <rect x="-108" y="40" width="216" height="62" rx="14" fill="#fff" stroke="#1B8556" stroke-width="5"/>
      <text x="0" y="83" text-anchor="middle" font-family="Montserrat, sans-serif" font-weight="800" font-size="30" fill="#1B8556">XÉT NGHIỆM</text>`)
    : g(`<rect x="-120" y="-70" width="240" height="230" rx="34" fill="#EEF7FB" filter="url(#${id}sh)"/>`);
};

// natural pocket red-dashed: the oversized implant overflows it
const roomArt = (id: string, s: BreastParams, f: number) => {
  const v = s.room * (1 - smooth(s.out));
  if (v <= 0.01) return "";
  const d = spline(outline(NATURAL, 8));
  const pulse = 0.55 + 0.25 * Math.sin(f / 6);
  return `<g opacity="${clamp(v).toFixed(3)}"><mask id="${id}rm"><path d="${d}" fill="none" stroke="#fff" stroke-width="16" pathLength="1" stroke-dasharray="${clamp(s.room).toFixed(4)} 2"/></mask>
    <path d="${d}" fill="none" stroke="#fff" stroke-width="12" mask="url(#${id}rm)"/>
    <path d="${d}" fill="none" stroke="#D7261E" stroke-width="6" stroke-dasharray="16 11" mask="url(#${id}rm)"/>
    <path d="${spline(outline(NATURAL, 8))}" fill="#D7261E" opacity="${(0.08 * pulse).toFixed(3)}"/></g>`;
};

// fold pushed down: old fold dashed gray, low fold red, red arrow down
const sagArt = (id: string, s: BreastParams, foldY: number) => {
  const v = smooth(s.sag) * (1 - smooth(s.out));
  if (v <= 0.01 || foldY - FOLD0 < 12) return "";
  const x0 = SKIN_X - 30, x1 = SKIN_X + 330;
  return `<g opacity="${clamp(v * 1.5).toFixed(3)}">
    <path d="M${x0},${FOLD0} H${x1}" stroke="#8C8C8C" stroke-width="5" stroke-dasharray="16 12"/>
    <path d="M${x0},${foldY.toFixed(1)} H${x1}" stroke="#fff" stroke-width="13" stroke-linecap="round"/>
    <path d="M${x0},${foldY.toFixed(1)} H${x1}" stroke="#D7261E" stroke-width="7" stroke-linecap="round"/>
    ${foldY - FOLD0 > 34 ? `<path d="M${x1 - 40},${FOLD0 + 8} V${(foldY - 14).toFixed(1)}" stroke="#fff" stroke-width="14" stroke-linecap="round"/><path d="M${x1 - 40},${FOLD0 + 8} V${(foldY - 14).toFixed(1)}" stroke="#D7261E" stroke-width="7" marker-end="url(#${id}ar)"/>` : ""}</g>`;
};

// implant bed red and swollen: a red halo shows round the implant, the whole bed once it is out (deterministic dots)
const inflameArt = (id: string, s: BreastParams, bed: Shape, f: number) => {
  if (s.inflame <= 0.01) return "";
  const pulse = 0.8 + 0.2 * Math.sin(f / 5);
  const dots = Array.from({ length: 26 }, (_, i) => {
    const t = -0.9 + 1.8 * ((i * 7) % 26) / 25, g = -30 + 56 * ((i * 11) % 13) / 12;
    const a = pointAt(bed, t, g);
    return `<circle cx="${a[0].toFixed(1)}" cy="${a[1].toFixed(1)}" r="${(4 + (i % 4) * 2).toFixed(1)}" fill="#A3161B" opacity=".6"/>`;
  }).join("");
  return `<g opacity="${clamp(s.inflame).toFixed(3)}"><path d="${spline(outline(bed, 34))}" fill="#E0464A" opacity="${(0.6 * pulse).toFixed(3)}" filter="url(#${id}glow)"/>
    <path d="${spline(outline(bed, 4))}" fill="#F07A72" opacity=".7"/>${dots}
    <path d="${spline(outline(bed, 4))}" fill="none" stroke="#C0262B" stroke-width="5"/></g>`;
};

// right-size ghost: green dashed outline drawn along its length, tag "VỪA"
const FIT_GROW = 4;
const fitArt = (id: string, s: BreastParams) => {
  const v = s.fit * (1 - smooth(s.out));
  if (v <= 0.01) return "";
  const d = spline(outline(NATURAL, FIT_GROW)), tag = pointAt(NATURAL, -0.86, FIT_GROW);
  return `<g opacity="${clamp(v * 2).toFixed(3)}"><mask id="${id}fm"><path d="${d}" fill="none" stroke="#fff" stroke-width="18" pathLength="1" stroke-dasharray="${clamp(v).toFixed(4)} 2"/></mask>
    <path d="${d}" fill="none" stroke="#fff" stroke-width="13" mask="url(#${id}fm)"/>
    <path d="${d}" fill="none" stroke="#1B8556" stroke-width="7" stroke-dasharray="20 12" mask="url(#${id}fm)"/>
    <g transform="translate(${(tag[0] + 16).toFixed(1)} ${(tag[1] + 8).toFixed(1)})" opacity="${clamp(v * 3 - 2).toFixed(3)}">
      <rect x="0" y="-26" width="104" height="52" rx="26" fill="#1B8556" stroke="#fff" stroke-width="5"/>
      <text x="52" y="12" text-anchor="middle" font-family="Montserrat, sans-serif" font-weight="800" font-size="32" fill="#fff">VỪA</text></g></g>`;
};

// part of the implant outside the right-size ghost: red, pulsing
const overArt = (id: string, s: BreastParams, sh: Shape, f: number) => {
  const v = s.over * (1 - smooth(s.out));
  if (v <= 0.01) return "";
  const pulse = 0.7 + 0.3 * Math.sin(f / 4);
  return `<mask id="${id}om"><path d="${spline(outline(sh))}" fill="#fff"/><path d="${spline(outline(NATURAL, FIT_GROW))}" fill="#000"/></mask>
    <g mask="url(#${id}om)" opacity="${clamp(v).toFixed(3)}"><rect x="-60" y="-60" width="${CARD_W + 120}" height="${CARD_H + 120}" fill="#E23A36" opacity="${(0.62 * pulse).toFixed(3)}"/>
    ${Array.from({ length: 40 }, (_, i) => `<path d="M${-200 + i * 34},-60 l600,1100" stroke="#fff" stroke-width="5" opacity=".35"/>`).join("")}</g>
    <path d="${spline(outline(sh))}" fill="none" stroke="#C0262B" stroke-width="5" opacity="${clamp(v).toFixed(3)}"/>`;
};

// chest base width: green bracket at the natural implant base, red extensions up/down to the oversized implant
const FRAME_X = 44;
const frameArt = (id: string, s: BreastParams, sh: Shape) => {
  const v = s.frame * (1 - smooth(s.out));
  if (v <= 0.01) return "";
  const t0 = CY0 - H0 * 0.96, t1 = CY0 + H0 * 0.96, len = (t1 - t0) * clamp(v * 1.4);
  const y0 = CY0 - len / 2, y1 = CY0 + len / 2, x = FRAME_X;
  const a0 = sh.cy - sh.h * 0.96, a1 = sh.cy + sh.h * 0.96, r = clamp(v * 2 - 1);
  const tick = (y: number, c: string) => `<path d="M${x - 22},${y.toFixed(1)} H${BX}" stroke="#fff" stroke-width="12" stroke-linecap="round"/><path d="M${x - 22},${y.toFixed(1)} H${BX}" stroke="${c}" stroke-width="5" stroke-linecap="round"/>`;
  const ext = (ya: number, yb: number) => Math.abs(yb - ya) < 8 ? "" : `<path d="M${x},${ya.toFixed(1)} V${(ya + (yb - ya) * r).toFixed(1)}" stroke="#fff" stroke-width="16" stroke-linecap="round"/>
    <path d="M${x},${ya.toFixed(1)} V${(ya + (yb - ya) * r).toFixed(1)}" stroke="#D7261E" stroke-width="8" stroke-dasharray="14 9"/>${r > 0.95 ? tick(yb, "#D7261E") : ""}`;
  return `<g opacity="${clamp(v * 3).toFixed(3)}">
    <path d="M${x},${y0.toFixed(1)} V${y1.toFixed(1)}" stroke="#fff" stroke-width="18" stroke-linecap="round"/>
    <path d="M${x},${y0.toFixed(1)} V${y1.toFixed(1)}" stroke="#1B8556" stroke-width="9" stroke-linecap="round"/>
    ${v > 0.7 ? tick(t0, "#1B8556") + tick(t1, "#1B8556") : ""}${r > 0 ? ext(t0, a0) + ext(t1, a1) : ""}
    <g transform="translate(${x + 40} ${CY0}) rotate(-90)" opacity="${clamp(v * 2 - 0.6).toFixed(3)}"><rect x="-120" y="-24" width="240" height="48" rx="24" fill="#1B8556" stroke="#fff" stroke-width="5"/>
      <text x="0" y="11" text-anchor="middle" font-family="Montserrat, sans-serif" font-weight="800" font-size="29" fill="#fff">KHUNG NGỰC</text></g></g>`;
};

const pocketShape = (s: BreastParams): Shape => {
  const z = smooth(clamp(s.sml)), k = (1 - 0.38 * smooth(s.shrink) * (1 - z)) * mix(1, mix(0.66, 1.3, s.cup), z);
  return { cy: CY0 + FOLD_DROP * 0.45 * smooth(s.fold), h: (H0 + 18) * (1 + 0.35 * (k - 1)), p: (P0 + 10) * k, e: 0.52, a: 0.16, wr: 0, ph: 0 };
};

// S/M/L chips: a column on the right, S low → L high (callout pills sit top right): the one nearest `cup` is filled and lifted
const smlArt = (id: string, s: BreastParams) => {
  if (s.sml <= 0.01) return "";
  const chips = ["S", "M", "L"].map((t, i) => {
    const w = clamp(1 - Math.abs(s.cup * 2 - i)), x = 800 - 14 * w, y = 640 - i * 125, r = 44 + 10 * w;
    return `<g transform="translate(${x} ${y.toFixed(1)})"><circle r="${r.toFixed(1)}" fill="${mixC("#FFFFFF", "#1B8556", w)}" stroke="${mixC("#9DB8AA", "#FFFFFF", w)}" stroke-width="6" ${w > 0.5 ? `filter="url(#${id}sh)"` : ""}/>
      <text y="${(15 + 4 * w).toFixed(1)}" text-anchor="middle" font-family="Montserrat, sans-serif" font-weight="800" font-size="${(40 + 12 * w).toFixed(1)}" fill="${mixC("#5E7D6E", "#FFFFFF", w)}">${t}</text></g>`;
  }).join("");
  return `<g opacity="${clamp(s.sml * 2).toFixed(3)}">${chips}</g>`;
};

const pocketArt = (id: string, s: BreastParams, f: number) => {
  if (s.pocket <= 0.01) return "";
  const d = spline(outline(pocketShape(s), 6));
  const glow = (0.25 + 0.1 * Math.sin(f / 9)) * (1 - 0.8 * s.fresh);
  return `<mask id="${id}pm"><path d="${d}" fill="none" stroke="#fff" stroke-width="14" pathLength="1" stroke-dasharray="${s.pocket.toFixed(4)} 2"/></mask>
    <path d="${d}" fill="#CFEFDF" opacity="${(clamp(s.pocket * 1.5 - 0.5) * glow * 2).toFixed(3)}"/>
    <path d="${d}" fill="none" stroke="#1B8556" stroke-width="6" stroke-dasharray="18 12" mask="url(#${id}pm)" opacity="${(1 - 0.85 * s.fresh).toFixed(3)}"/>`;
};

export type BreastAnchors = Record<"capsule" | "implant" | "fold" | "pocket" | "old" | "fresh" | "room" | "sag" | "bed" | "fit" | "over" | "frame" | "crack" | "gel" | "shell" | "jar", V>;

// whole scene in card-local space; returns the art and anchor points for callouts
export const breastScene = (id: string, s: BreastParams, f: number) => {
  const sh = implantShape(s, f);
  const sk = skin(sh, s);
  // old implant lifted out along an arc to the upper right, shrinking
  const o = smooth(s.out), c0: V = [BX + sh.p * 0.45, sh.cy], c2: V = [660, 430], c1: V = [c0[0] + 120, c0[1] - 300];
  const u = 1 - o, pos: V = [u * u * c0[0] + 2 * u * o * c1[0] + o * o * c2[0], u * u * c0[1] + 2 * u * o * c1[1] + o * o * c2[1]];
  const sc = 1 - 0.5 * o;
  const old = s.clear >= 0.99 ? "" : `<g opacity="${(1 - s.clear).toFixed(3)}"><g transform="translate(${P(pos)}) scale(${sc.toFixed(4)}) translate(${(-c0[0]).toFixed(1)} ${(-c0[1]).toFixed(1)})" ${o > 0.01 ? `filter="url(#${id}sh)"` : ""}>${implantArt(id, sh, s, f)}</g></g>`;
  // new implant lowered into the pocket with a soft settle
  const ps = pocketShape(s), fr = s.fresh;
  const drop = fr <= 0 ? 0 : (1 - fr) * -260 + Math.sin(fr * Math.PI * 2.2) * (1 - fr) * 18;
  const fresh = fr > 0.01 ? `<g transform="translate(0 ${drop.toFixed(1)})" opacity="${clamp(fr * 3).toFixed(3)}">${implantArt(id, { ...ps, h: ps.h - 14, p: ps.p - 12 }, s, f, "gelNew", false)}</g>` : "";
  const ck = s.check, ckS = ck <= 0 ? 0 : 1 + 2.2 * (ck - 1) ** 3 + 1.2 * (ck - 1) ** 2;
  const check = ck > 0.01 ? `<g transform="translate(${BX + ps.p + 150} ${ps.cy - ps.h - 10}) scale(${ckS.toFixed(4)})"><circle r="70" fill="#1B8556" stroke="#fff" stroke-width="8" filter="url(#${id}sh)"/>
    <path d="M-32,2 L-8,26 L36,-22" stroke="#fff" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>` : "";
  const lifted = s.peel > 0.01 ? implantArt(id, sh, s, f, "gel", false) : "";
  const body = `${chestWall(id)}${tissue(id, sk, f)}${inflameArt(id, s, sk.bed, f)}${pocketArt(id, s, f)}${foldArt(id, s, sk.foldY)}${sagArt(id, s, sk.foldY)}${fresh}${lifted || old}${crackArt(id, sh, s)}${leakArt(id, sh, s, f)}${overArt(id, s, sh, f)}${fitArt(id, s)}${roomArt(id, s, f)}${frameArt(id, s, sh)}${arrowsArt(id, sh, s, f)}${check}${smlArt(id, s)}`;
  // flip to the other breast: the card turns edge-on half-way (state switches there), mirrored after
  const flip = Math.cos(Math.PI * clamp(s.side)), FX = CARD_W / 2;
  const art = (s.side > 0.001 ? `<g transform="translate(${FX} 0) scale(${flip.toFixed(4)} 1) translate(${-FX} 0)">${body}</g>` : body)
    + `${jarArt(id, s, false)}${shellArt(id, sh, s, f)}${jarArt(id, s, true)}`;
  const mx = (q: V): V => [FX + (q[0] - FX) * flip, q[1]];
  const anchors: BreastAnchors = {
    capsule: pointAt(sh, -0.5, mix(7, 12, s.capsule)),
    implant: [BX + sh.p * 0.55, sh.cy + 20],
    fold: [SKIN_X + 250, sk.foldY],
    pocket: pointAt(ps, 0.55, 6),
    old: [pos[0] + 40 * sc, pos[1] - 60 * sc],
    fresh: [BX + ps.p * 0.6, ps.cy],
    room: pointAt(NATURAL, -0.55, 8),
    sag: [SKIN_X + 250, sk.foldY],
    bed: [BX + sk.bed.p * 0.55, sk.bed.cy],
    fit: pointAt(NATURAL, -0.55, FIT_GROW),
    over: pointAt(sh, 0.55, -22),
    frame: [FRAME_X, CY0 - H0 * 0.5],
    crack: pointAt(sh, -0.12, -10),
    gel: pointAt(sh, -0.1 + 0.26 * smooth(clamp(s.leak)), 14),
    shell: (({ p, k }) => [p[0] + 40 * k, p[1] - sh.h * 0.8 * k] as V)(shellPos(sh, s)),
    jar: [mir(JAR[0], s), JAR[1] - 100],
  };
  for (const n of ["capsule", "implant", "fold", "pocket", "old", "fresh", "room", "sag", "bed", "fit", "over", "frame", "crack", "gel"] as const) anchors[n] = mx(anchors[n]);
  return { art, anchors };
};

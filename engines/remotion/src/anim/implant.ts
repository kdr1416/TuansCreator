// Implant size comparison (Owner 15/12/2026): one implant seen from the side, lying on
// its base. The doctor's numbers (cm) appear as fixed labels when said (no count-up). The old implant becomes a
// dashed ghost and the new one morphs out of it: base wider, projection lower. Card-local space 940 × 930.

export type ImplantParams = {
  draw: number; // 0–1 old implant outline draws on, then fills
  base: number; // 0–1 base arrow grows, label "10,3"
  proj: number; // 0–1 projection arrow grows, label "5,0"
  ghost: number; // 0–1 the old implant steps back to a dashed ghost, the new one takes over
  wide: number; // 0–1 new base 10,3 → 11,5
  low: number; // 0–1 new projection 5,0 → 4
  diff: number; // 0–1 differences glow: ĐÁY RỘNG HƠN / NHÔ THẤP HƠN
};

export const IMPLANT_DEFAULT: ImplantParams = { draw: 0, base: 0, proj: 0, ghost: 0, wide: 0, low: 0, diff: 0 };

const W = 940, CX = W / 2, BASE_Y = 650, PX = 54; // px per cm
const OLD = { b: 10.3, p: 5.0 }, NEW = { b: 11.5, p: 4.0 };
const GREY = "#6B7A73", GREEN = "#1B8556", INK = "#0F4D36", RED = "#D7261E";
const FONT = `Montserrat, sans-serif`;
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp = (t: number) => Math.min(1, Math.max(0, t));
const back = (t: number) => (t <= 0 ? 0 : 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2);

// dome profile: flat base on BASE_Y, soft rounded edge, apex at the centre
const dome = (bCm: number, pCm: number) => {
  const r = (bCm * PX) / 2, h = pCm * PX, n = 48;
  let d = `M${(CX - r).toFixed(1)},${BASE_Y}`;
  for (let i = 0; i <= n; i++) {
    const u = -1 + (2 * i) / n, y = BASE_Y - h * Math.pow(Math.max(0, 1 - u * u), 0.5) * (1 + 0.06 * (1 - u * u));
    d += ` L${(CX + r * u).toFixed(1)},${y.toFixed(1)}`;
  }
  return d + ` L${(CX + r).toFixed(1)},${BASE_Y} Z`;
};

const label = (x: number, y: number, text: string, color: string, t: number, size = 52, anchor = "middle") => t <= 0.01 ? "" :
  `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(${back(clamp(t)).toFixed(4)})"><text x="0" y="${size * 0.35}" text-anchor="${anchor}" font-family="${FONT}" font-weight="800" font-size="${size}" fill="${color}" stroke="#fff" stroke-width="10" paint-order="stroke" stroke-linejoin="round">${text}</text></g>`;

const pill = (x: number, y: number, text: string, color: string, t: number) => {
  if (t <= 0.01) return "";
  const w = text.length * 50 * 0.6 + 60;
  return `<g transform="translate(${x} ${y}) scale(${back(clamp(t)).toFixed(4)})"><rect x="${-w / 2}" y="-38" width="${w}" height="76" rx="38" fill="${color}"/>
    <text x="0" y="17" text-anchor="middle" font-family="${FONT}" font-weight="800" font-size="46" fill="#fff">${text}</text></g>`;
};

// double arrow along a line, grown from its middle by t
const arrow = (id: string, a: [number, number], b: [number, number], color: string, t: number) => {
  if (t <= 0.01) return "";
  const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], k = clamp(t);
  const p = (q: [number, number]) => `${mix(m[0], q[0], k).toFixed(1)},${mix(m[1], q[1], k).toFixed(1)}`;
  const mk = color === GREY ? "ig" : "ia";
  return `<path d="M${p(a)} L${p(b)}" stroke="#fff" stroke-width="13" stroke-linecap="round"/>
    <path d="M${p(a)} L${p(b)}" stroke="${color}" stroke-width="6" marker-start="url(#${id}${mk})" marker-end="url(#${id}${mk})"/>`;
};

export const implantDefs = (id: string) => `
<radialGradient id="${id}gel" cx=".55" cy=".25" r=".85"><stop offset="0" stop-color="#F6FBFE"/><stop offset=".6" stop-color="#D3E6F3"/><stop offset="1" stop-color="#AFCBDF"/></radialGradient>
<radialGradient id="${id}gelNew" cx=".55" cy=".25" r=".85"><stop offset="0" stop-color="#F5FCF8"/><stop offset=".6" stop-color="#D2EEDF"/><stop offset="1" stop-color="#9FD0B6"/></radialGradient>
<filter id="${id}sh" x="-20%" y="-30%" width="140%" height="170%"><feDropShadow dx="0" dy="14" stdDeviation="14" flood-color="#2F4A3E" flood-opacity=".22"/></filter>
<filter id="${id}glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>
<marker id="${id}ia" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="3.6" markerHeight="3.6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="${GREEN}"/></marker>
<marker id="${id}ig" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="3.6" markerHeight="3.6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 Z" fill="${GREY}"/></marker>
<marker id="${id}ir" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.4" markerHeight="3.4" orient="auto"><path d="M0,0 L10,5 L0,10 Z" fill="${RED}"/></marker>`;

export const implantScene = (id: string, s: ImplantParams, f: number) => {
  const g = s.ghost;
  const nb = mix(OLD.b, NEW.b, s.wide), np = mix(OLD.p, NEW.p, s.low);
  const oldD = dome(OLD.b, OLD.p), newD = dome(nb, np);
  const fillIn = clamp((s.draw - 0.55) / 0.45), line = clamp(s.draw / 0.7);
  const shimmer = 8 * Math.sin(f / 21);
  // table line the implant rests on
  let art = `<path d="M60,${BASE_Y} H${W - 60}" stroke="#CFE3D8" stroke-width="6" stroke-linecap="round"/>`;
  // old implant: solid → dashed ghost
  art += `<g opacity="${mix(1, 0.75, g).toFixed(3)}">
    <path d="${oldD}" fill="url(#${id}gel)" opacity="${(fillIn * (1 - g)).toFixed(3)}" filter="url(#${id}sh)"/>
    <path d="${oldD}" fill="none" stroke="${GREY}" stroke-width="${mix(6, 5, g)}" pathLength="1" stroke-dasharray="${g > 0.01 ? "0.018 0.012" : `${line.toFixed(4)} 2`}" stroke-linejoin="round"/>
    <ellipse cx="${(CX - 90 + shimmer).toFixed(1)}" cy="${BASE_Y - OLD.p * PX * 0.7}" rx="90" ry="26" fill="#fff" opacity="${(0.65 * fillIn * (1 - g)).toFixed(3)}" transform="rotate(-12 ${CX - 90} ${BASE_Y - OLD.p * PX * 0.7})"/></g>`;
  // new implant grows out of the old one
  if (g > 0.01) {
    art += `<g opacity="${g.toFixed(3)}"><path d="${newD}" fill="url(#${id}gelNew)" stroke="${GREEN}" stroke-width="6" stroke-linejoin="round" filter="url(#${id}sh)"/>
      <ellipse cx="${(CX - 100 + shimmer).toFixed(1)}" cy="${(BASE_Y - np * PX * 0.7).toFixed(1)}" rx="100" ry="24" fill="#fff" opacity=".6" transform="rotate(-10 ${CX - 100} ${(BASE_Y - np * PX * 0.7).toFixed(1)})"/></g>`;
  }
  // differences (E08): wider base at both ends, lower top
  if (s.diff > 0.01) {
    const pulse = 0.55 + 0.45 * Math.sin(f / 5) ** 2, ro = (OLD.b * PX) / 2, rn = (NEW.b * PX) / 2, d = clamp(s.diff);
    const yTop = BASE_Y - OLD.p * PX, yNew = BASE_Y - NEW.p * PX;
    art += `<g opacity="${d.toFixed(3)}">
      ${[-1, 1].map((sd) => `<path d="M${CX + sd * ro},${BASE_Y - 40} L${CX + sd * (rn + 6)},${BASE_Y - 40}" stroke="${RED}" stroke-width="8" stroke-linecap="round" marker-end="url(#${id}ir)"/>
        <circle cx="${CX + sd * (ro + rn) / 2}" cy="${BASE_Y}" r="${(26 * pulse).toFixed(1)}" fill="${RED}" opacity=".25" filter="url(#${id}glow)"/>`).join("")}
      <path d="M${CX},${yTop + 6} L${CX},${yNew - 14}" stroke="${RED}" stroke-width="8" stroke-linecap="round" marker-end="url(#${id}ir)"/>
      <circle cx="${CX}" cy="${(yTop + yNew) / 2}" r="${(34 * pulse).toFixed(1)}" fill="${RED}" opacity=".22" filter="url(#${id}glow)"/></g>`;
  }
  // dimensions: old (grey) while it is alone, new (green) after the ghost step
  const r = (mix(OLD.b, nb, g) * PX) / 2, h = mix(OLD.p, np, g) * PX, c = g > 0.5 ? GREEN : GREY;
  const yA = BASE_Y + 56, xP = CX + r + 52;
  art += arrow(id, [CX - r, yA], [CX + r, yA], c, s.base);
  art += arrow(id, [xP, BASE_Y - 4], [xP, BASE_Y - h + 4], c, s.proj);
  const lab = (step: number, base: number) => (g <= 0.5 ? base : step > 0.05 ? clamp(step * 3) : 0); // new numbers pop when said
  art += label(CX, yA + 64, g > 0.5 ? "11,5" : "10,3", c, lab(s.wide, s.base), 58);
  art += label(xP, BASE_Y - h - 46, g > 0.5 ? "4" : "5,0", c, lab(s.low, s.proj), 58);
  // titles
  art += label(CX, 150, "TÚI ĐANG DÙNG", GREY, clamp(s.draw * 3) * (1 - g) * (1 - s.diff), 50);
  art += label(CX, 150, "TÚI MỚI", GREEN, g * (1 - s.diff), 56);
  art += pill(CX, 110, "ĐÁY RỘNG HƠN", RED, s.diff * 1.6 - 0.1);
  art += pill(CX, 205, "NHÔ THẤP HƠN", RED, s.diff * 1.6 - 0.4);
  return art;
};

export const IMPLANT_INK = INK;

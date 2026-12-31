import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { EYE_DEFAULT, eyeDefs, eyeSvg, type EyeParams } from "./eye";
import { BREAST_DEFAULT, CARD_W, CARD_H, breastDefs, breastScene, type BreastParams } from "./breast";
import { IMPLANT_DEFAULT, implantDefs, implantScene, type ImplantParams } from "./implant";
import { PECTUS_DEFAULT, TORSO_DEFAULT, chestDefs, pectusScene, torsoScene, type PectusParams, type TorsoParams } from "./chest";
import { GridCanvas } from "../layers/ARoll";
import type { AnimIcon, AnimKey, AnimNote, Overlay } from "../types";

// "anim" overlay (Owner 14/12/2026): a self-drawn scene whose parameters move
// with the doctor's words. edit.json `keys` (seconds on the segment, like start/end) become frames from the overlay
// start (build_edit.py); each value eases from the previous key that sets it. Scene "eyes": a pair of eyes on a skin
// card in the middle band (accents above, captions below). `left` / `right` = the patient's eyes (left = picture right).

const STAGE = { top: 450, w: 1080, h: 900 }; // middle band of the 1080 × 1920 frame
const CARD = { x: 40, y: 110, w: 1000, h: 700, r: 64 };
const EYE_Y = 470, EYE_X = { right: 295, left: 785 }; // patient's right eye on the picture left
const BLINK = 8; // frames of one blink (close + open)

const ease = (kind: AnimKey["ease"], t: number) => {
  if (kind === "linear") return t;
  if (kind === "out") return 1 - (1 - t) ** 3;
  if (kind === "in") return t ** 3;
  if (kind === "snap") return 1 - (1 - t) ** 5; // fast, settles hard (trợn)
  if (kind === "back") return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2; // overshoot then settle (phình ra)
  return t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;
};

// value of one parameter at frame f: hold before the first key / after the last, ease between keys
const valueAt = (keys: AnimKey[], pick: (k: AnimKey) => number | undefined, f: number, base: number) => {
  let prev: [number, number] = [0, base]; // before its first key a value rests at the scene default
  for (const k of keys) {
    const v = pick(k);
    if (v === undefined) continue;
    if (k.f >= f) {
      const span = Math.max(1, Math.min(k.f - prev[0], k.dur ?? Infinity));
      const t = Math.min(1, Math.max(0, (f - (k.f - span)) / span));
      return prev[1] + (v - prev[1]) * ease(k.ease, t);
    }
    prev = [k.f, v];
  }
  return prev[1];
};

const eyeAt = (keys: AnimKey[], who: "left" | "right", f: number): EyeParams => {
  const out = { ...EYE_DEFAULT };
  for (const name of Object.keys(EYE_DEFAULT) as (keyof EyeParams)[]) {
    out[name] = valueAt(keys, (k) => k[who]?.[name] ?? k.both?.[name], f, EYE_DEFAULT[name]);
  }
  return out;
};

const blinkAt = (blinks: number[] | undefined, f: number) => {
  for (const b of blinks ?? []) {
    const d = f - b;
    if (d >= 0 && d <= BLINK) return Math.sin((Math.PI * d) / BLINK);
  }
  return 0;
};

// crease–brow distance: a slim double arrow with end ticks (no label; the doctor says it)
const measure = (a: [number, number], b: [number, number], o: number) => {
  if (o <= 0.01) return "";
  const x = a[0] + 150, c = "#1B8556";
  return `<g opacity="${o.toFixed(3)}" stroke="${c}" stroke-width="6" stroke-linecap="round" fill="none">
    <path d="M${a[0] + 40},${a[1]} H${x + 26}" stroke-width="3" stroke-dasharray="6 8"/><path d="M${b[0] + 40},${b[1]} H${x + 26}" stroke-width="3" stroke-dasharray="6 8"/>
    <path d="M${x},${b[1] + 4} V${a[1] - 4}"/>
    <path d="M${x - 14},${b[1] + 20} L${x},${b[1] + 4} L${x + 14},${b[1] + 20}"/><path d="M${x - 14},${a[1] - 20} L${x},${a[1] - 4} L${x + 14},${a[1] - 20}"/>
  </g>`;
};

// enter/leave progress of a timed item: 0 → 1 over `inF` frames from f0, back to 0 over the last `outF` frames
const life = (f: number, f0: number, end: number, inF = 8, outF = 6) =>
  f < f0 || f > end ? 0 : Math.min(1, (f - f0) / inF, (end - f) / outF);
const back = (t: number) => 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2; // overshoot pop
const GREEN = "#1B8556", INK = "#0F4D36", 
  FONT = `var(--caption-face, 'Bebas Neue Pro Bold'), sans-serif`; // the caption font (Episode.tsx)
const NOTE_Y = CARD.y - 66; // pill centre: in the gap between the accent zone and the card

// callout in the doctor's words: pill above the card, leader drawn down to the eye part, pulsing dot
const note = (id: string, n: AnimNote, f: number, p: [number, number]) => {
  const t = life(f, n.f, n.end, 10, 6);
  if (t <= 0) return "";
  const size = 60, w = n.text.length * size * 0.43 + 70, h = 78;
  const x = Math.min(STAGE.w - w / 2 - 50, Math.max(w / 2 + 50, p[0]));
  const y0 = NOTE_Y + h / 2, len = Math.hypot(p[0] - x, p[1] - y0);
  const draw = Math.min(1, Math.max(0, (f - n.f - 3) / 9)), pop = back(Math.min(1, (f - n.f) / 8));
  const ring = ((f - n.f) % 36) / 36, o = Math.min(1, (n.end - f) / 6);
  return `<g opacity="${o.toFixed(3)}">
    <path d="M${x.toFixed(1)},${y0} L${p[0].toFixed(1)},${p[1].toFixed(1)}" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-dasharray="${len.toFixed(1)}" stroke-dashoffset="${(len * (1 - draw)).toFixed(1)}" opacity=".9"/>
    <path d="M${x.toFixed(1)},${y0} L${p[0].toFixed(1)},${p[1].toFixed(1)}" stroke="${GREEN}" stroke-width="4" stroke-linecap="round" stroke-dasharray="${len.toFixed(1)}" stroke-dashoffset="${(len * (1 - draw)).toFixed(1)}"/>
    ${draw >= 1 ? `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(12 + 26 * ring).toFixed(1)}" fill="none" stroke="${GREEN}" stroke-width="4" opacity="${(0.8 * (1 - ring)).toFixed(3)}"/>
    <circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="11" fill="${GREEN}" stroke="#fff" stroke-width="4"/>` : ""}
    <g transform="translate(${x.toFixed(1)} ${NOTE_Y}) scale(${pop.toFixed(4)})" filter="url(#${id}pill)">
      <rect x="${(-w / 2).toFixed(1)}" y="${-h / 2}" width="${w.toFixed(1)}" height="${h}" rx="${h / 2}" fill="#fff" stroke="${GREEN}" stroke-width="5"/>
      <text x="0" y="0" dy="0.35em" text-anchor="middle" font-family="${FONT}" font-weight="var(--caption-weight, 400)" style="font-size: calc(${size}px / var(--caption-wide, 1))" fill="${INK}" letter-spacing="1">${n.text}</text>
    </g>
  </g>`;
};

// badge on the card's top-left corner: a clock whose hand runs ("một ngày … liên tục"), a battery that drains ("mỏi")
const badge = (ic: AnimIcon, f: number, slot: number, energy: number) => {
  const t = life(f, ic.f, ic.end, 9, 6);
  if (t <= 0) return "";
  const s = back(Math.min(1, (f - ic.f) / 9)) * Math.min(1, (ic.end - f) / 6), x = CARD.x + 120 + slot * 170, y = CARD.y;
  let art = "";
  if (ic.kind === "clock") {
    const a = (f - ic.f) * 21, sweep = Math.min(0.999, (f - ic.f) / Math.max(1, ic.end - ic.f));
    const end = [Math.sin(2 * Math.PI * sweep) * 44, -Math.cos(2 * Math.PI * sweep) * 44];
    const ticks = Array.from({ length: 12 }, (_, i) => `<path d="M0,-44 V-36" transform="rotate(${i * 30})"/>`).join("");
    art = `<path d="M0,0 L0,-44 A44,44 0 ${sweep > 0.5 ? 1 : 0} 1 ${end[0].toFixed(1)},${end[1].toFixed(1)} Z" fill="${GREEN}" opacity=".18"/>
      <circle r="46" fill="none" stroke="${INK}" stroke-width="6"/><g stroke="${INK}" stroke-width="4" stroke-linecap="round">${ticks}</g>
      <path d="M0,0 V-34" stroke="${GREEN}" stroke-width="6" stroke-linecap="round" transform="rotate(${a.toFixed(1)})"/>
      <path d="M0,0 V-22" stroke="${INK}" stroke-width="7" stroke-linecap="round" transform="rotate(${(a / 12).toFixed(1)})"/><circle r="6" fill="${INK}"/>`;
  } else {
    const c = energy > 0.6 ? GREEN : energy > 0.3 ? "#E8A33A" : "#D93A2B";
    const on = energy < 0.2 && Math.floor(f / 8) % 2 === 1 ? 0.35 : 1;
    art = `<rect x="-46" y="-26" width="86" height="52" rx="12" fill="none" stroke="${INK}" stroke-width="6"/><rect x="42" y="-11" width="9" height="22" rx="3" fill="${INK}"/>
      <rect x="-38" y="-18" width="${(70 * Math.max(0.04, energy)).toFixed(1)}" height="36" rx="6" fill="${c}" opacity="${on}"/>`;
  }
  return `<g transform="translate(${x} ${y}) scale(${s.toFixed(4)})"><circle r="74" fill="#fff" filter="url(#pillShade)"/><circle r="74" fill="none" stroke="${GREEN}" stroke-width="5"/>${art}</g>`;
};

const EyesScene: React.FC<{ ov: Overlay; f: number }> = ({ ov, f }) => {
  const keys = ov.keys ?? [];
  const id = `a${ov.id.replace(/[^A-Za-z0-9]/g, "")}`;
  const blink = blinkAt(ov.blinks, f);
  const R = eyeAt(keys, "right", f), L = eyeAt(keys, "left", f);
  R.blink = Math.max(R.blink, blink); L.blink = Math.max(L.blink, blink);
  const er = eyeSvg(id, EYE_X.right, EYE_Y, "L", R), el = eyeSvg(id, EYE_X.left, EYE_Y, "R", L);
  const cx = valueAt(keys, (k) => k.cam?.x, f, 540) + 5 * Math.sin(f / 47), cy = valueAt(keys, (k) => k.cam?.y, f, 460) + 4 * Math.sin(f / 31 + 1);
  const z = valueAt(keys, (k) => k.cam?.z, f, 1) * (1 + 0.006 * Math.sin(f / 53));
  const m = valueAt(keys, (k) => k.measure, f, 0);
  const toCard = (q: [number, number]): [number, number] => [
    Math.min(CARD.x + CARD.w - 40, Math.max(CARD.x + 40, CARD.x + CARD.w / 2 + z * (q[0] - cx))),
    Math.min(CARD.y + CARD.h - 40, Math.max(CARD.y + 40, CARD.y + CARD.h / 2 + z * (q[1] - cy))),
  ];
  const parts = (e: typeof el) => ({ crease: e.marks.crease, iris: e.marks.iris, outer: e.marks.outer, brow: e.marks.browLow,
    lid: [e.marks.iris[0], (e.marks.iris[1] + e.marks.crease[1]) / 2] as [number, number] });
  const anchors: Record<string, Record<string, [number, number]>> = { left: parts(el), right: parts(er) };
  const notes = (ov.notes ?? []).map((n) => {
    const [who, part] = n.at.split(".");
    return note(id, n, f, toCard(anchors[who]?.[part] ?? anchors.left.iris));
  }).join("");
  const energy = valueAt(keys, (k) => k.energy, f, 1);
  const badges = (ov.icons ?? []).filter((ic) => f >= ic.f && f <= ic.end).map((ic, i) => badge(ic, f, i, energy)).join("");
  const cam = `translate(${CARD.x + CARD.w / 2} ${CARD.y + CARD.h / 2}) scale(${z.toFixed(4)}) translate(${(-cx).toFixed(2)} ${(-cy).toFixed(2)})`;
  const svg = `<defs>${eyeDefs(id)}<filter id="${id}pill" x="-30%" y="-60%" width="160%" height="220%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0F4D36" flood-opacity=".22"/></filter>
      <filter id="pillShade" x="-40%" y="-40%" width="180%" height="180%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0F4D36" flood-opacity=".22"/></filter><clipPath id="${id}card"><rect x="${CARD.x}" y="${CARD.y}" width="${CARD.w}" height="${CARD.h}" rx="${CARD.r}"/></clipPath></defs>
    <g filter="url(#${id}lift)"><rect x="${CARD.x}" y="${CARD.y}" width="${CARD.w}" height="${CARD.h}" rx="${CARD.r}" fill="url(#${id}face)"/></g>
    <g clip-path="url(#${id}card)"><g transform="${cam}">
      <path d="M500,${CARD.y + CARD.h + 200} C506,640 524,560 540,520 C556,560 574,640 580,${CARD.y + CARD.h + 200}" fill="#D9A189" opacity=".35" filter="url(#${id}b18)"/>
      ${er.svg}${el.svg}${measure(el.marks.crease, el.marks.browLow, m)}
    </g></g>${notes}${badges}`;
  return <svg width={STAGE.w} height={STAGE.h} viewBox={`0 0 ${STAGE.w} ${STAGE.h}`} style={{ position: "absolute", left: 0, top: STAGE.top }}
    dangerouslySetInnerHTML={{ __html: svg }} />;
};

// Scene "breast" (Owner 15/12/2026): full-frame B-roll. A side-view cut of the breast on a card
// in the middle band (accents above, captions low); parameters in anim/breast.ts move with the doctor's words.
const BC = { x: 70, y: 430, r: 56 }; // ends at 1360: low captions sit below // card origin on the 1080 × 1920 frame (size CARD_W × CARD_H)
const BNOTE = { x: 650, y: 92 }; // callout pill, card-local: top right, clear of the anatomy

const bnote = (id: string, n: AnimNote, f: number, p: [number, number]) => {
  const t = life(f, n.f, n.end, 10, 6);
  if (t <= 0) return "";
  const size = 54, w = n.text.length * size * 0.42 + 64, h = 74;
  const x = Math.min(CARD_W - w / 2 - 24, BNOTE.x), y0 = BNOTE.y + h / 2, len = Math.hypot(p[0] - x, p[1] - y0);
  const draw = Math.min(1, Math.max(0, (f - n.f - 3) / 9)), pop = back(Math.min(1, (f - n.f) / 8));
  const ring = ((f - n.f) % 36) / 36, o = Math.min(1, (n.end - f) / 6);
  const dash = `stroke-dasharray="${len.toFixed(1)}" stroke-dashoffset="${(len * (1 - draw)).toFixed(1)}"`;
  return `<g opacity="${o.toFixed(3)}">
    <path d="M${x.toFixed(1)},${y0} L${p[0].toFixed(1)},${p[1].toFixed(1)}" stroke="#fff" stroke-width="10" stroke-linecap="round" ${dash}/>
    <path d="M${x.toFixed(1)},${y0} L${p[0].toFixed(1)},${p[1].toFixed(1)}" stroke="${INK}" stroke-width="4" stroke-linecap="round" ${dash}/>
    ${draw >= 1 ? `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${(12 + 26 * ring).toFixed(1)}" fill="none" stroke="${INK}" stroke-width="4" opacity="${(0.8 * (1 - ring)).toFixed(3)}"/>
    <circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="11" fill="${INK}" stroke="#fff" stroke-width="4"/>` : ""}
    <g transform="translate(${x.toFixed(1)} ${BNOTE.y}) scale(${pop.toFixed(4)})" filter="url(#${id}pill)">
      <rect x="${(-w / 2).toFixed(1)}" y="${-h / 2}" width="${w.toFixed(1)}" height="${h}" rx="${h / 2}" fill="#fff" stroke="${GREEN}" stroke-width="5"/>
      <text x="0" y="0" dy="0.35em" text-anchor="middle" font-family="${FONT}" font-weight="var(--caption-weight, 400)" style="font-size: calc(${size}px / var(--caption-wide, 1))" fill="${INK}" letter-spacing="1">${n.text}</text>
    </g>
  </g>`;
};

const CardScene: React.FC<{ ov: Overlay; f: number }> = ({ ov, f }) => {
  const keys = ov.keys ?? [];
  const id = `b${ov.id.replace(/[^A-Za-z0-9]/g, "")}`;
  let art: string, defs: string, anchors: Record<string, [number, number]> = {}, badge: string;
  if (ov.scene === "torso") {
    const s = { ...TORSO_DEFAULT };
    for (const name of Object.keys(TORSO_DEFAULT) as (keyof TorsoParams)[]) s[name] = valueAt(keys, (k) => k.torso?.[name], f, TORSO_DEFAULT[name]);
    const out = torsoScene(id, s, f);
    art = out.art; anchors = out.anchors; defs = chestDefs(id); badge = "Hình minh hoạ · nhìn thẳng";
  } else if (ov.scene === "pectus") {
    const s = { ...PECTUS_DEFAULT };
    for (const name of Object.keys(PECTUS_DEFAULT) as (keyof PectusParams)[]) s[name] = valueAt(keys, (k) => k.pectus?.[name], f, PECTUS_DEFAULT[name]);
    const out = pectusScene(id, s, f);
    art = out.art; anchors = out.anchors; defs = chestDefs(id); badge = "Hình minh hoạ · mặt cắt lồng ngực";
  } else if (ov.scene === "implant") {
    const s = { ...IMPLANT_DEFAULT };
    for (const name of Object.keys(IMPLANT_DEFAULT) as (keyof ImplantParams)[]) s[name] = valueAt(keys, (k) => k.implant?.[name], f, IMPLANT_DEFAULT[name]);
    art = implantScene(id, s, f); defs = implantDefs(id); badge = "Hình minh hoạ · số theo lời bác sĩ, đơn vị cm";
  } else {
    const s = { ...BREAST_DEFAULT };
    for (const name of Object.keys(BREAST_DEFAULT) as (keyof BreastParams)[]) s[name] = valueAt(keys, (k) => k.breast?.[name], f, BREAST_DEFAULT[name]);
    const out = breastScene(id, s, f);
    art = out.art; anchors = out.anchors; defs = breastDefs(id); badge = "Hình minh hoạ · nhìn nghiêng";
  }
  const cx = valueAt(keys, (k) => k.cam?.x, f, CARD_W / 2) + 4 * Math.sin(f / 47), cy = valueAt(keys, (k) => k.cam?.y, f, CARD_H / 2) + 3 * Math.sin(f / 31 + 1);
  const z = valueAt(keys, (k) => k.cam?.z, f, 1) * (1 + 0.005 * Math.sin(f / 53));
  const toCard = (q: [number, number]): [number, number] => [
    Math.min(CARD_W - 30, Math.max(30, CARD_W / 2 + z * (q[0] - cx))), Math.min(CARD_H - 30, Math.max(30, CARD_H / 2 + z * (q[1] - cy)))];
  const notes = (ov.notes ?? []).map((n) => bnote(id, n, f, toCard(anchors[n.at] ?? anchors.implant ?? [CARD_W / 2, CARD_H / 2]))).join("");
  const enter = Math.min(1, f / 12), e = 1 - (1 - enter) ** 3;
  const cam = `translate(${CARD_W / 2} ${CARD_H / 2}) scale(${z.toFixed(4)}) translate(${(-cx).toFixed(2)} ${(-cy).toFixed(2)})`;
  // inset over the footage (ov.box, % of the frame): the card scaled into the box, pops in, no grid and no badge
  const box = ov.box;
  const k = box ? Math.min((box[2] / 100) * 1080 / CARD_W, (box[3] / 100) * 1920 / CARD_H) : 1;
  const place = box
    ? `translate(${((box[0] / 100) * 1080 + ((box[2] / 100) * 1080 - CARD_W * k) / 2).toFixed(1)} ${((box[1] / 100) * 1920 + ((box[3] / 100) * 1920 - CARD_H * k) / 2).toFixed(1)}) translate(${CARD_W * k / 2} ${CARD_H * k / 2}) scale(${(k * back(enter)).toFixed(4)}) translate(${-CARD_W / 2} ${-CARD_H / 2})`
    : `translate(${BC.x} ${(BC.y + 40 * (1 - e)).toFixed(1)})`;
  const svg = `<defs>${defs}<filter id="${id}pill" x="-30%" y="-60%" width="160%" height="220%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0F4D36" flood-opacity=".22"/></filter>
      <filter id="${id}card" x="-10%" y="-10%" width="120%" height="125%"><feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="#0F4D36" flood-opacity=".20"/></filter>
      <clipPath id="${id}clip"><rect width="${CARD_W}" height="${CARD_H}" rx="${BC.r}"/></clipPath></defs>
    <g transform="${place}" opacity="${box ? Math.min(1, f / 4).toFixed(3) : e.toFixed(3)}">
      <rect width="${CARD_W}" height="${CARD_H}" rx="${BC.r}" fill="#FFFDF8" filter="url(#${id}card)"/>
      <g clip-path="url(#${id}clip)"><g transform="${cam}">${art}</g></g>
      <rect width="${CARD_W}" height="${CARD_H}" rx="${BC.r}" fill="none" stroke="${GREEN}" stroke-opacity="${box ? 1 : 0.25}" stroke-width="${box ? 14 : 4}"/>
      ${notes}
      ${box || ov.label === false ? "" : `<g transform="translate(${CARD_W - 28} ${CARD_H - 30})"><rect x="${-badge.length * 13.6 - 40}" y="-24" width="${badge.length * 13.6 + 40}" height="46" rx="23" fill="${INK}" opacity=".82"/>
        <text x="${-(badge.length * 13.6 + 40) / 2}" y="8" text-anchor="middle" font-family="Montserrat, sans-serif" font-weight="600" font-size="24" fill="#fff">${badge}</text></g>`}
    </g>`;
  return <AbsoluteFill>{box ? null : <GridCanvas />}<svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", left: 0, top: 0 }}
    dangerouslySetInnerHTML={{ __html: svg }} /></AbsoluteFill>;
};

export const Anim: React.FC<{ ov: Overlay }> = ({ ov }) => {
  const f = useCurrentFrame();
  const fade = ov.fadeIn ? Math.min(1, f / 8) : 1;
  return (
    <AbsoluteFill style={{ opacity: fade, transform: `translateY(${((1 - fade) * 24).toFixed(1)}px)` }}>
      {ov.scene === "eyes" ? <EyesScene ov={ov} f={f} /> : ["breast", "implant", "torso", "pectus"].includes(ov.scene ?? "") ? <CardScene ov={ov} f={f} /> : null}
    </AbsoluteFill>
  );
};

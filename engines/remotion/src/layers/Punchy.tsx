import React, { useEffect, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, Easing, Img, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import type { Overlay } from "../types";

// footage-edit-punchy candidate effects (brand/rules/effects.md).
// Owner approved demo r2 (03/12/2026); enabled per episode by the style's "effects" (build_edit.py).
// Safety: invert blinks twice, alert pulses once; with flash they stay ≤ 3 flickers per second.

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const easeOut = Easing.bezier(0.22, 1, 0.36, 1);
export const RED = "var(--focus)", GREEN = "var(--primary)"; // the caption red and green (edopi-tokens.css)
const SHADOW = "0 2px 4px rgba(0, 0, 0, 0.45), 0 6px 22px rgba(0, 0, 0, 0.35)";
const OUT = 3; // style: accents fade out over ~3 frames

// Pop with ≤ 8% overshoot, settled by frame 8 (style rule).
export const popScale = (t: number) =>
  t < 5 ? interpolate(t, [0, 5], [0.6, 1.08], { ...clamp, easing: easeOut }) : interpolate(t, [5, 8], [1.08, 1], clamp);
const fadeOut = (f: number, dur: number) => interpolate(f, [dur - OUT, dur], [1, 0], clamp);

// ---- whole-frame filters on the footage (wrap the A-roll / B-roll) ----
export type FrameFx = "mono" | "invert" | "alert" | "speedlines" | "punchzoom" | "shake";

// CSS filter for the footage at local frame f of an `fx` window of `dur` frames.
export const fxFilter = (fx: FrameFx, f: number, dur: number): string | undefined => {
  if (fx === "mono") { // in/out over 4 frames so it reads as a mood, not a flicker
    const g = Math.min(interpolate(f, [0, 4], [0, 1], clamp), interpolate(f, [dur - 4, dur], [1, 0], clamp));
    return `grayscale(${g.toFixed(2)}) contrast(${(1 + 0.15 * g).toFixed(2)})`;
  }
  if (fx === "invert") return f < 3 || (f >= 6 && f < 9) ? "invert(1)" : undefined; // exactly 2 blinks
  return undefined;
};

// Red vignette (≤ 0.35 opaque) that pulses once; the warning sign goes inline after the words (WarnSign).
export const AlertLayer: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const o = (f < 10 ? interpolate(f, [0, 4, 10], [0, 1, 0.6], clamp) : 0.6) * fadeOut(f, dur);
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: o,
      background: "radial-gradient(ellipse at 50% 45%, rgba(215, 38, 30, 0) 30%, rgba(215, 38, 30, 0.35) 85%)",
      boxShadow: "inset 0 0 0 14px rgba(215, 38, 30, 0.35)" }} />
  );
};

export const WarnSign: React.FC<{ at: number; size?: number }> = ({ at, size = 130 }) => {
  const t = useCurrentFrame() - at;
  const blink = t < 10 ? 1 : 0.775 + 0.225 * Math.cos(((t - 10) / 30) * 1.5 * 2 * Math.PI); // Owner 21/12: gentle 1↔0.55 at 1.5/s after the pop
  return (
    <svg viewBox="0 0 200 180" width={size} height={size * 0.9} style={{ flexShrink: 0, opacity: t < 0 ? 0 : blink,
      transform: `scale(${popScale(t).toFixed(3)})`, filter: "drop-shadow(0 6px 14px rgba(0, 0, 0, 0.45))" }}>
      <path d="M100 10 L192 170 L8 170 Z" fill="#FFD23F" stroke="#1A1A1A" strokeWidth="10" strokeLinejoin="round" />
      <rect x="91" y="60" width="18" height="62" rx="8" fill="#1A1A1A" />
      <circle cx="100" cy="145" r="11" fill="#1A1A1A" />
    </svg>
  );
};

// Speed lines from the frame edges toward the centre, held with the accent text (Owner 03/12/2026: 2–5s).
// Ease in 4 frames, out 8; the line set shifts every 3 frames (streaming, not blinking). Dark edge reads on bright walls.
export const SpeedLines: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const o = 0.8 * Math.min(1, f / 4, Math.max(0, (dur - f) / 8));
  const seed = Math.floor(f / 3);
  const lines = Array.from({ length: 44 }, (_, i) => {
    const k = i + seed * 7;
    const a = (i / 44) * Math.PI * 2 + ((k * 37) % 7) * 0.02;
    const inner = 560 + ((k * 53) % 5) * 70; // gap keeps the face area clear
    const w = 6 + ((k * 29) % 4) * 5;
    const [cx, cy] = [540, 760];
    const p = (r: number, d: number) => `${(cx + r * Math.cos(a + d)).toFixed(0)},${(cy + r * Math.sin(a + d)).toFixed(0)}`;
    return <polygon key={i} points={`${p(inner, 0)} ${p(1500, -w / 1500)} ${p(1500, w / 1500)}`} fill="#FFFFFF"
      stroke="rgba(0,0,0,0.35)" strokeWidth={3} />;
  });
  return <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0, width: "100%", height: "100%", opacity: o }}>{lines}</svg>;
};

// ---- accent text in the top third (style: pop ≤ 8%, fade ~3 frames, ≤ 1 red phrase) ----
// Owner 03/12: Montserrat Black, bolder. Owner 06/12: whole phrase by default, per word only with split "word".
export const FONT = "Montserrat";
let montserrat: Promise<void> | undefined;
let montserratIn = false;
// false until the font is loaded; the frame waits for the re-render, so text measured with it is right (Meaning.tsx).
export const useMontserrat = (): boolean => {
  const [ready, setReady] = useState(montserratIn);
  const [handle] = useState(() => (montserratIn ? null : delayRender("Montserrat")));
  useEffect(() => {
    if (ready) { if (handle !== null) continueRender(handle); return; }
    montserrat = montserrat ?? new FontFace(FONT, `url(${staticFile("brand/fonts/montserrat/Montserrat-wght.ttf")})`, { weight: "100 900" })
      .load().then((loaded) => { document.fonts.add(loaded); })
      .catch((e) => console.error("Montserrat missing: run npm run sync", e))
      .finally(() => { montserratIn = true; });
    montserrat.then(() => setReady(true));
  }, [ready, handle]);
  return ready;
};
export const MontserratFont: React.FC = () => {
  useMontserrat();
  return null;
};

// Accent text rule (Owner 08/12/2026): UPPERCASE; green base + red hot words; white outline.
// Pending brand-style wording approval; proposed in report to Owner.
const whiteRing = (r: number, n: number) =>
  Array.from({ length: n }, (_, i) => {
    const a = (2 * Math.PI * i) / n;
    return `${(r * Math.cos(a)).toFixed(1)}px ${(r * Math.sin(a)).toFixed(1)}px 0 #FFFFFF`;
  }).join(", ");
const TEXT_SHADOW = `${whiteRing(5, 16)}, ${whiteRing(3, 8)}, 0 4px 20px rgba(0, 0, 0, 0.5)`;
export const TYPE: React.CSSProperties = { fontFamily: FONT, fontWeight: 900, textTransform: "uppercase", letterSpacing: "-0.015em",
  color: GREEN, textShadow: TEXT_SHADOW, lineHeight: 1.0 };
// Owner 06/12/2026: the phrase enters as one block by default (split "word" is opt-in); each motion reads differently
// by direction, acceleration and shape: pop rises, drop falls, reveal wipes left -> right, stamp shrinks onto the frame,
// snap whips in from the right.
export type AccentMotion = "pop" | "drop" | "reveal" | "stamp" | "snap";
const blockIn = (m: AccentMotion, t: number): React.CSSProperties => {
  if (t < 0) return { opacity: 0 };
  if (m === "drop") { // heavy fall from above (accelerating), squash on landing, settle
    const y = interpolate(t, [0, 5], [-300, 0], { ...clamp, easing: Easing.in(Easing.quad) });
    const sq = interpolate(t, [5, 7, 10], [1, 0.84, 1], clamp);
    return { opacity: interpolate(t, [0, 2], [0, 1], clamp), transformOrigin: "50% 100%",
      transform: `translateY(${y.toFixed(1)}px) scale(${(2 - sq).toFixed(3)}, ${sq.toFixed(3)})` };
  }
  if (m === "reveal") { // soft wipe left -> right with a short slide, decelerating, no overshoot
    const p = interpolate(t, [0, 12], [0, 1], { ...clamp, easing: Easing.bezier(0.16, 1, 0.3, 1) });
    return { clipPath: `inset(-30% ${((1 - p) * 110 - 10).toFixed(1)}% -30% -10%)`, transform: `translateX(${((1 - p) * -40).toFixed(1)}px)` };
  }
  if (m === "stamp") { // slams in from 2.2x with a tilt, shakes 4 frames on landing
    const sc = t < 3 ? interpolate(t, [0, 3], [2.2, 0.92], { ...clamp, easing: easeOut }) : interpolate(t, [3, 7], [0.92, 1], clamp);
    const sh = t >= 3 && t < 7 ? Math.sin(t * 4.5) * 12 * (1 - (t - 3) / 4) : 0;
    return { opacity: interpolate(t, [0, 2], [0, 1], clamp),
      transform: `translate(${sh.toFixed(1)}px, ${(sh * 0.3).toFixed(1)}px) rotate(${interpolate(t, [0, 3], [-6, 0], clamp).toFixed(1)}deg) scale(${sc.toFixed(3)})` };
  }
  if (m === "snap") { // whips in from the right, leaning forward, overshoots past centre and snaps back
    const x = t < 4 ? interpolate(t, [0, 4], [520, -18], { ...clamp, easing: easeOut }) : interpolate(t, [4, 7], [-18, 0], clamp);
    const skew = interpolate(t, [0, 4, 7], [-16, 4, 0], clamp);
    const blur = interpolate(t, [0, 3], [8, 0], clamp);
    return { opacity: interpolate(t, [0, 2], [0, 1], clamp), filter: blur > 0.2 ? `blur(${blur.toFixed(1)}px)` : undefined,
      transform: `translateX(${x.toFixed(1)}px) skewX(${skew.toFixed(1)}deg)` };
  }
  // pop: rises from below, blur clears, <= 8% overshoot
  const blur = interpolate(t, [0, 5], [12, 0], clamp);
  return { opacity: interpolate(t, [0, 3], [0, 1], clamp), filter: blur > 0.2 ? `blur(${blur.toFixed(1)}px)` : undefined,
    transform: `translateY(${interpolate(t, [0, 6], [60, 0], { ...clamp, easing: easeOut }).toFixed(1)}px) scale(${popScale(t).toFixed(3)})` };
};
const LAND = 10; // frames until every entrance has settled (badge timing)
const LEAD_GAP = 4; // the small lead line enters first
const WORD_GAP = 3; // split "word": each word starts this many frames after the previous one

const tokens = (text: string): [string, boolean][] =>
  text.split(/(\*[^*]+\*)/).filter(Boolean).flatMap((p) => {
    const hot = p.startsWith("*");
    // "\n" in the text forces a line break (Owner 12/12/2026)
    return (hot ? p.slice(1, -1) : p).replace(/\n/g, " \n ").split(" ").filter(Boolean).map((w): [string, boolean] => [w, hot]);
  });

// Runs of plain / *red* words: run index of each word (the planner times one beat per run, plan_edit.py).
const runOf = (text: string): number[] => {
  let run = -1;
  let prev: boolean | null = null;
  return tokens(text).map(([, hot]) => { if (hot !== prev) { run += 1; prev = hot; } return run; });
};

// One line of words entering with `motion` at local frame t: as one block, or word by word (split "word", opt-in).
// runT (local frame per run): each run of plain / *red* words enters when it is said — plain runs pop, red runs take
// `motion` (one kind only: `motion`); words wait in place (hidden), so the phrase never re-flows onto an extra line.
// tail: badge kept right after the last word (on the last line when the phrase wraps), not at the block edge.
const Words: React.FC<{ text: string; size: number; motion?: AccentMotion; t?: number; split?: "word"; tail?: React.ReactNode;
  runT?: number[] }> = ({ text, size, motion, t, split, tail, runT }) => {
  const toks = tokens(text);
  const runs = runOf(text);
  const mixed = new Set(toks.map(([, hot]) => hot)).size > 1;
  const nth: number[] = [];
  const words = toks.map(([w, hot], k) => {
    let anim: React.CSSProperties = {};
    if (motion && runT) {
      const r = runs[k];
      const i = (nth[r] = (nth[r] ?? -1) + 1);
      anim = blockIn(hot || !mixed ? motion : "pop", (runT[r] ?? runT[runT.length - 1]) - (split ? i : 0) * WORD_GAP);
    } else if (split && motion && t !== undefined) anim = blockIn(motion, t - k * WORD_GAP);
    if (w === "\n") return <span key={k} style={{ flexBasis: "100%", height: 0 }} />;
    return <span key={k} style={{ color: hot ? RED : undefined, display: "inline-block", ...anim }}>{w}</span>;
  });
  const line = (
    <span style={{ ...TYPE, fontSize: size, display: "inline-flex", flexWrap: "wrap", justifyContent: "center", alignItems: "center", columnGap: size * 0.28, rowGap: 6 }}>
      {words}{tail}
    </span>
  );
  return split || runT || !motion || t === undefined ? line : <div style={blockIn(motion, t)}>{line}</div>;
};

// Accent size that keeps the phrase (and badge) within maxLines at width 940: greedy wrap on Montserrat 900 widths.
let ctx: CanvasRenderingContext2D | null = null;
const fitSize = (text: string, size: number, maxLines: number, badge: number): number => {
  ctx = ctx ?? document.createElement("canvas").getContext("2d");
  if (!ctx) return size;
  const words = tokens(text).map(([w]) => w.toLocaleUpperCase("vi"));
  for (let s = size; s > size * 0.6; s *= 0.95) {
    ctx.font = `900 ${s}px ${FONT}`;
    const widths = words.map((w) => ctx!.measureText(w).width * 1.04);
    if (badge) widths.push(badge * s);
    let lines = 1;
    let x = 0;
    for (const [k, w] of widths.entries()) {
      if (words[k] === "\n") { lines += 1; x = 0; continue; }
      if (x > 0 && x + s * 0.28 + w > 920) { lines += 1; x = w; } else x += (x > 0 ? s * 0.28 : 0) + w;
    }
    if (lines <= maxLines) return s;
  }
  return size * 0.6;
};
// Size at which the row is IMPLANT_ROW_W wide, so short and long rows line up on both edges (ImplantList).
const rowSize = (text: string): number => {
  ctx = ctx ?? document.createElement("canvas").getContext("2d");
  if (!ctx) return 90;
  ctx.font = `900 100px ${FONT}`;
  const words = tokens(text).map(([w]) => w.toLocaleUpperCase("vi"));
  const wide = words.reduce((sum, w) => sum + ctx!.measureText(w).width - w.length * 1.5, 0) + (words.length - 1) * 28;
  return Math.min(135, (100 * IMPLANT_ROW_W) / wide);
};
const wordCount = (text: string) => tokens(text).filter(([w]) => w !== "\n").length;

export const TopThird: React.FC<{ children: React.ReactNode; opacity?: number }> = ({ children, opacity = 1 }) => (
  <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-start", paddingTop: 260, opacity, pointerEvents: "none", textAlign: "center" }}>
    {children}
  </AbsoluteFill>
);

// Accent line: optional lead above, the phrase, optional check/x/warn badge; at most 2 lines in all (Owner 09/12/2026):
// with a lead the phrase shrinks to one line. By default the phrase enters as one block with `motion`.
// beats (frames from the overlay start, one per plain / *red* run) and leadAt: each part enters when it is said
// (Owner 09/12/2026). hotAt (older episodes): plain runs enter at the start, *red* runs at hotAt.
export const PunchyLine: React.FC<{ motion?: AccentMotion; text: string; dur: number; size?: number; lead?: string; hotAt?: number;
  beats?: number[]; leadAt?: number; split?: "word"; oneLine?: boolean; mark?: "x" | "check"; warn?: boolean; list?: boolean; implant?: boolean }> =
  ({ motion = "pop", text, dur, size: size0 = 92, lead, hotAt, beats, leadAt = 0, split, oneLine, mark, warn, list, implant }) => {
  const f = useCurrentFrame();
  useMontserrat(); // re-render once the font is in: fitSize measured the fallback on a new tab's first frame
  if (list && implant) return <ImplantList text={text} dur={dur} beats={beats} />;
  if (list) return <CheckList text={text} dur={dur} size={size0} beats={beats} />;
  const at = lead ? leadAt + LEAD_GAP : 0;
  const hots = text.split(/(\*[^*]+\*)/).filter((p) => p.trim()).map((p) => p.startsWith("*"));
  const runAt = beats?.length ? beats.map((b) => Math.max(b, at))
    : hotAt !== undefined && hotAt > at && hots.includes(true) ? hots.map((hot) => (hot ? hotAt : at)) : undefined;
  const size = fitSize(text, size0, lead || oneLine ? 1 : 2, mark ? 1.15 : warn ? 1.3 : 0);
  const lastRun = tokens(text).filter((_, k, all) => runOf(text)[k] === runOf(text)[all.length - 1]).length;
  const markAt = (runAt ? Math.max(...runAt) : at) + LAND + (split ? (lastRun - 1) * WORD_GAP : 0);
  const tail = mark || warn ? <>{mark ? <Mark kind={mark} at={markAt} size={size * 1.15} /> : null}{warn ? <WarnSign at={markAt} size={size * 1.3} /> : null}</> : null;
  const strike = mark === "x" ? interpolate(f, [markAt + 5, markAt + 11], [0, 1], { ...clamp, easing: easeOut }) : 0;
  return (
    <TopThird opacity={fadeOut(f, dur)}>
      {lead ? <div style={{ marginBottom: size0 * 0.12, ...blockIn("pop", f - leadAt) }}><Words text={lead} size={size0 * 0.48} /></div> : null}
      <div style={{ display: "flex", alignItems: "center", gap: 30, maxWidth: 940 }}>
        <span style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center" }}>
          <Words text={text} size={size} motion={motion} t={f - at} split={split} tail={tail} runT={runAt?.map((r) => f - r)} />
          {strike ? <span style={{ position: "absolute", left: -10, right: mark === "x" ? size * 1.43 - 10 : -10, top: "50%", height: size * 0.13, marginTop: -size * 0.03,
            background: RED, borderRadius: 999, transform: `scaleX(${strike.toFixed(3)})`, transformOrigin: "left center",
            boxShadow: "0 3px 10px rgba(0, 0, 0, 0.4)" }} /> : null}
        </span>
      </div>
    </TopThird>
  );
};
// Checklist (Owner G2 19/12/2026, E15 option B): one row per "\n" line, left-aligned, flat drawn check in front;
// each row slides in from the left when said (beats: one per row = one plain / *red* run); a *red* row gets a red check.
const ROW_GAP = 10;
const FlatTick: React.FC<{ t: number; color: string; size: number }> = ({ t, color, size }) => (
  <svg viewBox="0 0 100 100" style={{ width: size, height: size, flexShrink: 0, overflow: "visible", opacity: t < 0 ? 0 : 1,
    transform: `scale(${popScale(t).toFixed(3)})`, filter: "drop-shadow(0 4px 10px rgba(0, 0, 0, 0.4))" }}>
    <circle cx="50" cy="50" r="46" fill="#FFFFFF" /><circle cx="50" cy="50" r="37" fill={color} />
    <path d="M31 51 L44 64 L70 37" stroke="#FFFFFF" strokeWidth="11" fill="none" strokeLinecap="round" strokeLinejoin="round"
      pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - interpolate(t, [3, 9], [0, 1], { ...clamp, easing: easeOut })} />
  </svg>
);
const CheckList: React.FC<{ text: string; dur: number; size: number; beats?: number[] }> = ({ text, dur, size, beats }) => {
  const f = useCurrentFrame();
  const rows = text.split("\n").map((r) => r.trim()).filter(Boolean);
  const rowAt: number[] = []; // a row never lands with the one above: >= ROW_GAP frames after it
  rows.forEach((_, k) => rowAt.push(Math.max(beats?.[k] ?? beats?.[beats.length - 1] ?? 0, k ? rowAt[k - 1] + ROW_GAP : 0)));
  return (
    <TopThird opacity={fadeOut(f, dur)}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-start", rowGap: size * 0.2, maxWidth: 940 }}>
        {rows.map((row, k) => {
          const t = f - rowAt[k];
          const s = fitSize(row, size, 1, 1.2);
          return (
            <div key={k} style={{ display: "flex", alignItems: "center", gap: s * 0.3 }}>
              <FlatTick t={t} color={row.startsWith("*") ? RED : GREEN} size={s * 1.05} />
              <div style={blockIn("reveal", t - 2)}><Words text={row} size={s} /></div>
            </div>
          );
        })}
      </div>
    </TopThird>
  );
};
// Implant list (Owner G2 29/12/2026: one 3-row accent with a "?" asset): an implant seen from the side with a red "?" on it,
// beside 3 rows set to one width. Row order is fixed: volume (implant + "?"), projection (arrow below), diameter (arrow
// behind); each enters when said. The implant sways slowly so the held card is not frozen.
const IMPLANT_ROW_W = 560;
const IMPLANT_BODY = "M34,14 C14,14 4,34 4,66 L4,334 C4,366 14,386 34,386 C64,386 100,380 140,362 C214,328 262,268 262,200 C262,132 214,72 140,38 C100,20 64,14 34,14 Z";
const SizeArrow: React.FC<{ t: number; from: [number, number]; to: [number, number] }> = ({ t, from, to }) => {
  const k = interpolate(t, [0, 9], [0, 1], { ...clamp, easing: easeOut });
  if (k <= 0.02) return null;
  const mid = [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2];
  const at = (p: [number, number]) => `${mid[0] + (p[0] - mid[0]) * k},${mid[1] + (p[1] - mid[1]) * k}`;
  const d = `M${at(from)} L${at(to)}`;
  return (
    <>
      <path d={d} stroke="#fff" strokeWidth={24} markerStart="url(#il-mw)" markerEnd="url(#il-mw)" />
      <path d={d} stroke={GREEN} strokeWidth={12} markerStart="url(#il-mg)" markerEnd="url(#il-mg)" />
    </>
  );
};
const ImplantList: React.FC<{ text: string; dur: number; beats?: number[] }> = ({ text, dur, beats }) => {
  const f = useCurrentFrame();
  const rows = text.split("\n").map((r) => r.trim()).filter(Boolean);
  const rowAt: number[] = [];
  rows.forEach((_, k) => rowAt.push(Math.max(beats?.[k] ?? 0, k ? rowAt[k - 1] + ROW_GAP : 0)));
  const ask = f - rowAt[0] - 4; // the "?" lands on the implant just after it
  const head = (id: string, fill: string, grow: number) => (
    <marker id={id} viewBox="0 0 10 10" refX={7} refY={5} markerUnits="userSpaceOnUse" markerWidth={44 + grow} markerHeight={44 + grow} orient="auto-start-reverse">
      <path d="M1.4,1 L9,5 L1.4,9 Z" fill={fill} stroke={fill} strokeWidth={1.2} strokeLinejoin="round" />
    </marker>
  );
  return (
    <TopThird opacity={fadeOut(f, dur)}>
      <div style={{ display: "flex", alignItems: "center", gap: 34 }}>
        <svg viewBox="-70 -4 356 464" style={{ width: 356, height: 464, overflow: "visible", ...blockIn("pop", f - rowAt[0]) }}>
          <defs>
            <radialGradient id="il-gel" cx=".62" cy=".26" r=".95"><stop offset="0" stopColor="#FFFFFF" /><stop offset=".4" stopColor="#DCEBF5" /><stop offset=".78" stopColor="#A9CADF" /><stop offset="1" stopColor="#7FA9C4" /></radialGradient>
            <linearGradient id="il-back" x1="0" x2="1"><stop offset="0" stopColor="#5E8AA6" stopOpacity=".55" /><stop offset=".22" stopColor="#5E8AA6" stopOpacity="0" /></linearGradient>
            <clipPath id="il-clip"><path d={IMPLANT_BODY} /></clipPath>
            {head("il-mw", "#fff", 18)}{head("il-mg", GREEN, 0)}
          </defs>
          <g transform={`rotate(${(-7 + 1.6 * Math.sin((f - rowAt[0]) / 14)).toFixed(2)} 130 200)`}>
            <path d={IMPLANT_BODY} fill="#fff" stroke="#fff" strokeWidth={18} strokeLinejoin="round" style={{ filter: "drop-shadow(0 10px 14px rgba(0, 0, 0, 0.4))" }} />
            <path d={IMPLANT_BODY} fill="url(#il-gel)" />
            <g clipPath="url(#il-clip)">
              <path d={IMPLANT_BODY} fill="url(#il-back)" />
              <path d="M40,374 C150,362 240,290 250,196" fill="none" stroke="#fff" strokeWidth={16} opacity={0.55} style={{ filter: "blur(7px)" }} />
            </g>
            <path d={IMPLANT_BODY} fill="none" stroke="#5E8AA6" strokeWidth={5} />
            <path d="M112,52 C166,76 204,112 222,158" fill="none" stroke="#fff" strokeWidth={15} strokeLinecap="round" />
            <circle cx={230} cy={188} r={7.5} fill="#fff" />
            <SizeArrow t={f - (rowAt[1] ?? Infinity)} from={[10, 430]} to={[256, 430]} />
            <SizeArrow t={f - (rowAt[2] ?? Infinity)} from={[-44, 22]} to={[-44, 378]} />
            <g transform={`translate(122 200) rotate(${interpolate(ask, [0, 5, 9], [-24, 17, 12], clamp).toFixed(1)}) scale(${ask < 0 ? 0 : popScale(ask).toFixed(3)})`}>
              <text x={0} y={93} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={270} fill={RED} stroke="#fff" strokeWidth={20}
                strokeLinejoin="round" paintOrder="stroke" style={{ filter: "drop-shadow(0 4px 8px rgba(0, 0, 0, 0.3))" }}>?</text>
            </g>
          </g>
        </svg>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-start", rowGap: 22, width: IMPLANT_ROW_W }}>
          {rows.map((row, k) => <div key={k} style={{ whiteSpace: "nowrap", marginTop: k === 2 ? 20 : 0 /* the dot of "Ộ" */, ...blockIn("reveal", f - rowAt[k] - 2) }}><Words text={row} size={rowSize(row)} /></div>)}
        </div>
      </div>
    </TopThird>
  );
};
export const PopAccent: React.FC<{ text: string; dur: number; size?: number; mark?: "x" | "check"; warn?: boolean; lead?: string }> =
  (props) => <PunchyLine motion="pop" {...props} />;

// Radial "impact" ticks + expanding ring, drawn with moving trim like an AE shape-layer burst.
const Impact: React.FC<{ t: number; r0: number; r1: number; n: number; color: string; width: number; ring?: boolean }> =
  ({ t, r0, r1, n, color, width, ring = true }) => {
  const head = interpolate(t, [0, 6], [r0, r1], { ...clamp, easing: easeOut });
  const tail = interpolate(t, [2, 10], [r0, r1], { ...clamp, easing: easeOut });
  const o = interpolate(t, [7, 11], [1, 0], clamp);
  if (t < 0) return null;
  return (
    <g opacity={o}>
      {ring ? <circle r={interpolate(t, [0, 10], [r0 * 0.8, r1 * 0.95], { ...clamp, easing: easeOut })} fill="none" stroke={color}
        strokeWidth={interpolate(t, [0, 10], [width * 1.4, 1], clamp)} opacity={interpolate(t, [0, 10], [0.9, 0], clamp)} /> : null}
      {head - tail > 1 ? Array.from({ length: n }, (_, i) => {
        const a = (i / n) * Math.PI * 2 - Math.PI / 2 + (i % 2) * 0.12;
        const k = i % 2 ? 0.82 : 1;
        return <line key={i} x1={Math.cos(a) * tail * k} y1={Math.sin(a) * tail * k} x2={Math.cos(a) * head * k} y2={Math.sin(a) * head * k}
          stroke={color} strokeWidth={width} strokeLinecap="round" />;
      }) : null}
    </g>
  );
};

// ❌ / ✔ badge: solid disc pops, white glyph draws on stroke by stroke, ring + ticks burst out. The x also strikes the words.
export const Mark: React.FC<{ kind: "x" | "check"; at: number; size?: number }> = ({ kind, at, size = 110 }) => {
  const t = useCurrentFrame() - at;
  const color = kind === "x" ? RED : "#1FA35B";
  const d1 = interpolate(t, [0, 4], [0, 1], { ...clamp, easing: easeOut });
  const d2 = interpolate(t, [2, 6], [0, 1], { ...clamp, easing: easeOut });
  const glyph = { fill: "none", stroke: "#FFFFFF", strokeWidth: 15, strokeLinecap: "round" as const, strokeLinejoin: "round" as const,
    pathLength: 1, strokeDasharray: "1 1" };
  return (
    <span style={{ position: "relative", width: size, height: size, flexShrink: 0, opacity: t < 0 ? 0 : 1 }}>
      <svg viewBox="-130 -130 260 260" style={{ position: "absolute", left: -size * 0.68, top: -size * 0.68, width: size * 2.36,
        height: size * 2.36, overflow: "visible" }}>
        <defs>
          <radialGradient id={`mk-${kind}`} cx="35%" cy="30%" r="80%">
            <stop offset="0" stopColor="#FFFFFF" stopOpacity="0.35" /><stop offset="0.55" stopColor={color} stopOpacity="0" />
          </radialGradient>
        </defs>
        <Impact t={t - 2} r0={60} r1={118} n={8} color={color} width={8} />
        <g transform={`scale(${popScale(t).toFixed(3)})`} style={{ filter: "drop-shadow(0 6px 10px rgba(0, 0, 0, 0.45))" }}>
          <circle r="55" fill={color} />
          <circle r="55" fill={`url(#mk-${kind})`} />
          {kind === "x" ? (
            <>
              <path d="M-21 -21 L21 21" {...glyph} strokeDashoffset={1 - d1} />
              <path d="M21 -21 L-21 21" {...glyph} strokeDashoffset={1 - d2} />
            </>
          ) : <path d="M-25 2 L-8 19 L26 -18" {...glyph} strokeDashoffset={1 - Math.min(1, d1 * 0.4 + d2 * 0.6)} />}
        </g>
      </svg>
    </span>
  );
};

// Sparkle: 4-point stars twinkle around the product name (first mention).
const STARS = [[-0.06, 0.1, 1], [1.04, -0.2, 0.8], [0.95, 1.15, 0.6], [0.1, 1.25, 0.7], [0.5, -0.45, 0.55], [1.1, 0.6, 0.5]];
export const SparkleAccent: React.FC<{ text: string; dur: number }> = ({ text, dur }) => {
  const f = useCurrentFrame();
  return (
    <TopThird opacity={fadeOut(f, dur)}>
      <div style={{ position: "relative" }}>
        <Words text={text} size={100} motion="pop" t={f} />
        {STARS.map(([x, y, s], k) => {
          const r = 70 * s * Math.max(0, Math.sin((f - 4 - k * 2) / 4));
          return (
            <svg key={k} viewBox="-50 -50 100 100" width={160} height={160} style={{ position: "absolute",
              left: `calc(${x * 100}% - 80px)`, top: `calc(${y * 100}% - 80px)`, transform: `rotate(${f * 3}deg)`, overflow: "visible" }}>
              <path d={`M0 ${-r} Q${r * 0.12} ${-r * 0.12} ${r} 0 Q${r * 0.12} ${r * 0.12} 0 ${r} Q${-r * 0.12} ${r * 0.12} ${-r} 0 Q${-r * 0.12} ${-r * 0.12} 0 ${-r} Z`}
                fill="#FFF6C9" style={{ filter: "drop-shadow(0 0 10px rgba(255, 220, 120, 0.9))" }} />
            </svg>
          );
        })}
      </div>
    </TopThird>
  );
};

// Burst (Owner 03/12: the comic bubble was ugly) → impact number: huge figure punches in with blur,
// shape-layer burst behind it, the unit slides up in a red pill, a short camera shake on impact.
export const BurstAccent: React.FC<{ text: string; dur: number }> = ({ text, dur }) => {
  const f = useCurrentFrame();
  const [num, ...rest] = text.replace(/\*/g, "").trim().split(" "); // the whole figure is the hot phrase
  const unit = rest.join(" ");
  const k = num.length <= 3 ? 1 : 0.58; // chữ dài ("THÊM") nhỏ lại để không đè đầu người nói (Owner 05/12)
  const blur = interpolate(f, [0, 4], [14, 0], clamp);
  const shake = f >= 3 && f < 9 ? Math.sin(f * 2.7) * 10 * (1 - (f - 3) / 6) : 0;
  const pill = interpolate(f, [5, 11], [0, 1], { ...clamp, easing: easeOut });
  const scale = f < 3 ? interpolate(f, [0, 3], [1.9, 0.94], { ...clamp, easing: easeOut }) : interpolate(f, [3, 7], [0.94, 1], clamp);
  return (
    <TopThird opacity={fadeOut(f, dur)}>
      <div style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center", marginTop: k < 1 ? -60 : -20,
        transform: `translate(${shake.toFixed(1)}px, ${(shake * 0.4).toFixed(1)}px)` }}>
        <svg viewBox="-450 -300 900 600" style={{ position: "absolute", left: "50%", top: 130 * k, width: 900, height: 600,
          marginLeft: -450, marginTop: -300, overflow: "visible" }}>
          <Impact t={f - 2} r0={150 * k} r1={330 * k} n={14} color="#FFD23F" width={13} />
        </svg>
        <span style={{ ...TYPE, fontSize: 270 * k, lineHeight: 0.92, position: "relative", display: "inline-block",
          transform: `scale(${scale.toFixed(3)})`, opacity: interpolate(f, [0, 2], [0, 1], clamp),
          filter: blur > 0.2 ? `blur(${blur.toFixed(1)}px)` : undefined }}>{num}</span>
        {unit ? <span style={{ ...TYPE, textShadow: "none", fontSize: 72 * Math.max(k, 0.8), background: RED, borderRadius: 18, padding: "10px 30px 12px",
          marginTop: 8, opacity: pill, transform: `translateY(${((1 - pill) * 40).toFixed(1)}px)`,
          boxShadow: "0 10px 26px rgba(0, 0, 0, 0.4)" }}>{unit}</span> : null}
      </div>
    </TopThird>
  );
};

// Spam: one very short phrase repeated to fill the frame (≤ 1.5s, ≤ 1 per episode).
// Owner 03/12: wider letters → Montserrat Black, alternating solid / outline rows, horizontal motion blur on entry.
export const SpamAccent: React.FC<{ text: string; dur: number }> = ({ text, dur }) => {
  const f = useCurrentFrame();
  const rows = 8, mid = 3;
  const pos = (k: number, t: number) => {
    const side = k % 2 ? 1 : -1;
    const p = interpolate(t, [k * 1.5, k * 1.5 + 7], [0, 1], { ...clamp, easing: easeOut });
    return { p, x: (1 - p) * side * 900 + side * t * 5 - 420 };
  };
  return (
    <AbsoluteFill style={{ justifyContent: "center", opacity: fadeOut(f, dur), pointerEvents: "none", overflow: "hidden",
      background: `rgba(8, 18, 14, ${(0.5 * interpolate(f, [0, 4], [0, 1], clamp)).toFixed(2)})` }}>
      <svg width="0" height="0" style={{ position: "absolute" }}>
        {Array.from({ length: rows }, (_, k) => (
          <filter key={k} id={`spam-mb-${k}`} x="-20%" y="0" width="140%" height="100%">
            <feGaussianBlur stdDeviation={`${Math.min(24, Math.abs(pos(k, f).x - pos(k, f - 1).x) * 0.22).toFixed(1)} 0`} />
          </filter>
        ))}
      </svg>
      {Array.from({ length: rows }, (_, k) => {
        const { p, x } = pos(k, f);
        const solid = k === mid || k % 2 === 0;
        return (
          <div key={k} style={{ ...TYPE, whiteSpace: "nowrap", fontSize: 210, lineHeight: 1.04, letterSpacing: "0.01em", textShadow: "none",
            color: k === mid ? RED : solid ? "#FFFFFF" : "transparent", WebkitTextStroke: solid ? undefined : "5px #FFFFFF",
            opacity: Math.min(1, p * 3), transform: `translateX(${x.toFixed(0)}px)`, filter: `url(#spam-mb-${k})` }}>
            {Array.from({ length: 4 }, () => text.replace(/\*/g, "")).join(" ")}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// Episode wiring: the A-roll gets the mono/invert filter; alert/speedlines draw above it (never over B-roll).
export const footageFilter = (overlays: Overlay[], f: number): string | undefined => {
  const on = overlays.find((o) => o.type === "fx" && (o.fx === "mono" || o.fx === "invert")
    && f >= o.startFrame && f < o.startFrame + o.durationFrames);
  return on?.fx ? fxFilter(on.fx as FrameFx, f - on.startFrame, on.durationFrames) : undefined;
};

// Camera moves on the A-roll (never B-roll): punchzoom eases in on the hot word and holds to the cut; shake decays in ~10 frames.
const SHAKE = [[0, 0], [1, -0.6], [-0.9, 0.8], [0.7, -0.9], [-0.6, 0.5], [0.45, -0.35], [-0.3, 0.3], [0.2, -0.15], [-0.1, 0.1], [0, 0]];
export const fxTransform = (fx: FrameFx, f: number, _dur: number): string | undefined => {
  if (fx === "punchzoom") {
    const smooth = Easing.bezier(0.33, 0, 0.2, 1); // Owner 09/12/2026: lighter and smoother (was 1.16× in 4 frames)
    // Owner G4 12/12/2026: hold the close-up to the cut (plan_edit.hold_to_cut), no ease back.
    const s = interpolate(f, [0, 9], [1, 1.08], { ...clamp, easing: smooth });
    return `scale(${s.toFixed(4)})`;
  }
  if (fx === "shake") {
    const i = Math.min(Math.max(0, Math.floor(f)), SHAKE.length - 1);
    const d = 1 - i / (SHAKE.length - 1);
    const [x, y] = SHAKE[i];
    return `translate(${(x * 26).toFixed(1)}px, ${(y * 20).toFixed(1)}px) rotate(${(x * 0.5).toFixed(2)}deg) scale(${(1 + 0.07 * d).toFixed(3)})`;
  }
  return undefined;
};

export const footageTransform = (overlays: Overlay[], f: number): string | undefined => {
  const on = overlays.find((o) => o.type === "fx" && (o.fx === "punchzoom" || o.fx === "shake")
    && f >= o.startFrame && f < o.startFrame + o.durationFrames);
  return on?.fx ? fxTransform(on.fx as FrameFx, f - on.startFrame, on.durationFrames) : undefined;
};

export const PunchyFx: React.FC<{ overlays: Overlay[] }> = ({ overlays }) => (
  <>
    {overlays.filter((o) => o.type === "fx" && (o.fx === "alert" || o.fx === "speedlines")).map((o) => (
      <Sequence key={o.id} from={o.startFrame} durationInFrames={Math.max(1, o.durationFrames)} name={o.id}>
        {o.fx === "alert" ? <AlertLayer dur={o.durationFrames} /> : <SpeedLines dur={o.durationFrames} />}
      </Sequence>
    ))}
  </>
);

// ---- product / B-roll ----
// Real cut-out product photo (transparent PNG, cleared) floating beside the speaker.
export const FloatProduct: React.FC<{ src?: string; dur: number; label?: string }> = ({ src, dur, label }) => {
  const f = useCurrentFrame();
  const enter = interpolate(f, [0, 10], [0, 1], { ...clamp, easing: easeOut });
  const bob = Math.sin(f / 9) * 10;
  return (
    <div style={{ position: "absolute", right: 70, top: 300, width: 420, opacity: enter * fadeOut(f, dur),
      transform: `translateY(${((1 - enter) * 140 + bob).toFixed(1)}px) rotate(${(3 - 3 * enter + Math.sin(f / 14) * 1.5).toFixed(2)}deg)`,
      filter: "drop-shadow(0 24px 30px rgba(0, 0, 0, 0.45))" }}>
      {src ? <Img src={staticFile(src)} style={{ width: "100%" }} /> : (
        // placeholder until a real cleared product photo exists
        <div style={{ height: 520, borderRadius: 36, border: "6px dashed #FFFFFF", background: "rgba(255, 255, 255, 0.18)",
          display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", padding: 30,
          color: "#FFFFFF", fontSize: 44, fontWeight: 800, textShadow: SHADOW }}>{label ?? "ẢNH SẢN PHẨM THẬT"}</div>
      )}
    </div>
  );
};

// 16:9 footage in the vertical frame: sharp band in the middle, the same clip blurred and darkened behind.
export const BlurFill: React.FC<{ src: string; startFrom?: number }> = ({ src, startFrom = 0 }) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, 7], [0, 1], clamp);
  const video = (style: React.CSSProperties) => /\.(mp4|mov|webm|m4v)$/i.test(src)
    ? <OffthreadVideo src={staticFile(src)} startFrom={startFrom} muted style={{ width: "100%", height: "100%", objectFit: "cover", ...style }} />
    : <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", ...style }} />;
  return (
    <AbsoluteFill style={{ opacity: p }}>
      <AbsoluteFill style={{ transform: "scale(1.15)", filter: "blur(40px) brightness(0.55) saturate(1.1)" }}>{video({})}</AbsoluteFill>
      <div style={{ position: "absolute", left: 0, right: 0, top: (1920 - 1080 * 9 / 16) / 2, height: (1080 * 9) / 16, overflow: "hidden",
        boxShadow: "0 20px 50px rgba(0, 0, 0, 0.5)" }}>{video({})}</div>
    </AbsoluteFill>
  );
};

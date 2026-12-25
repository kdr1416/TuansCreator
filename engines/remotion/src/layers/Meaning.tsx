import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { FONT, popScale, TYPE, useMontserrat } from "./Punchy";

// Accent motions that act out the word (Owner 24/12/2026, sample A): stone = falls like a rock, warp = letters bend out of
// line, press = squashed and does not spring back, swell = fills up and breathes. Words land on the frame they are said;
// the block pushes in slowly while held, so nothing freezes.
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const out = Easing.bezier(0.16, 1, 0.3, 1);
const RED = "#D7261E";
const WIDTH = 880; // widest line; leaves room for the push and the bent letters
type Css = React.CSSProperties;
const B: Css = { display: "inline-block" };

let ctx: CanvasRenderingContext2D | null = null;
const fit = (words: string[], size: number): number => {
  ctx = ctx ?? document.createElement("canvas").getContext("2d")!;
  ctx.font = `900 100px ${FONT}`;
  const w = words.reduce((n, s) => n + ctx!.measureText(s.toLocaleUpperCase("vi")).width - 2 * s.length, 25 * (words.length - 1));
  return Math.min(size, (WIDTH / w) * 100);
};

// Outline and fill are separate passes, so a letter's outline never cuts into its neighbour.
const Ink: React.FC<{ children: (pass: Css) => React.ReactNode; style?: Css }> = ({ children, style }) => (
  <div style={{ ...TYPE, position: "relative", textShadow: "none", letterSpacing: "-0.02em", whiteSpace: "nowrap", ...style }}>
    <div style={{ filter: "drop-shadow(0 6px 12px rgba(0, 0, 0, 0.4))" }}>{children({ WebkitTextStroke: "14px #FFFFFF", color: "#FFFFFF", strokeLinejoin: "round" })}</div>
    <div style={{ position: "absolute", inset: 0 }}>{children({})}</div>
  </div>
);
const land = (t: number): Css => ({ opacity: interpolate(t, [0, 2], [0, 1], clamp),
  transform: `translateY(${interpolate(t, [0, 6], [46, 0], { ...clamp, easing: out }).toFixed(1)}px) scale(${popScale(t).toFixed(3)})` });

type Run = { words: string[]; at: number[]; size: number };
const Line: React.FC<Run & { color?: string }> = ({ words, at, size, color }) => {
  const f = useCurrentFrame();
  return <Ink style={{ fontSize: size, ...(color ? { color } : {}) }}>{(p) => words.map((w, i) => (
    <span key={i} style={{ ...B, marginRight: i < words.length - 1 ? "0.25em" : 0, ...land(f - at[i]), ...p }}>{w}</span>
  ))}</Ink>;
};

const Stone: React.FC<{ small: Run; big: Run }> = ({ small, big }) => { // the impact knocks the small words; pair with fx "shake"
  const f = useCurrentFrame(), t = f - big.at[0];
  const y = interpolate(t, [-3, 1], [-420, 0], { ...clamp, easing: Easing.in(Easing.quad) });
  const sq = interpolate(t, [1, 3, 7], [1, 0.8, 1], clamp);
  const hop = interpolate(t, [1, 4, 9], [0, -26, 0], clamp);
  return (
    <Ink>{(p) => (
      <div style={{ display: "flex", alignItems: "flex-end", gap: 26 }}>
        <div style={{ fontSize: small.size, transform: `translateY(${hop.toFixed(1)}px) rotate(${(hop * 0.12).toFixed(2)}deg)`, paddingBottom: 6 }}>
          {small.words.map((w, i) => <div key={i} style={{ marginTop: i ? 14 : 0, ...land(f - small.at[i]), ...p }}>{w}</div>)}
        </div>
        <div style={{ fontSize: big.size, lineHeight: 0.92, color: RED, opacity: t < -3 ? 0 : 1, transformOrigin: "50% 100%",
          transform: `translateY(${y.toFixed(1)}px) scale(${(2 - sq).toFixed(3)}, ${sq.toFixed(3)})`, ...p }}>{big.words[0]}</div>
      </div>
    )}</Ink>
  );
};
const Warp: React.FC<Run> = ({ words, at, size }) => { // straight while it is said, then every letter bends and keeps creeping
  const f = useCurrentFrame(), last = at[at.length - 1];
  const bend = interpolate(f, [last + 2, last + 14], [0, 1], { ...clamp, easing: out });
  const live = (f - last) * 0.09;
  return (
    <Ink style={{ fontSize: size, color: RED }}>{(p) => words.map((w, i) => (
      <span key={i} style={{ ...B, marginRight: i < words.length - 1 ? "0.25em" : 0, ...land(f - at[i]) }}>
        {Array.from(w).map((c, j) => {
          const k = words.slice(0, i).join("").length + j;
          const s = Math.sin(k * 1.9 + live) * bend;
          return <span key={j} style={{ ...B, transformOrigin: "50% 60%", ...p,
            transform: `translateY(${(s * 20).toFixed(1)}px) rotate(${(Math.cos(k * 2.3 + live) * 9 * bend).toFixed(2)}deg) scale(${(1 - s * 0.1).toFixed(3)}, ${(1 + s * 0.28).toFixed(3)})` }}>{c}</span>;
        })}
      </span>
    ))}</Ink>
  );
};
const Swell: React.FC<Run> = ({ words, at, size }) => { // the phrase fills up while it is said, then breathes
  const f = useCurrentFrame(), full = at[at.length - 1] + 8;
  const swell = interpolate(f, [at[0], full], [0, 1], { ...clamp, easing: Easing.inOut(Easing.quad) });
  const breathe = Math.sin(Math.max(0, f - full) * 0.16) * 0.025;
  return (
    <Ink style={{ fontSize: size, color: RED, opacity: f < at[0] ? 0 : 1, fontWeight: 500 + Math.round(400 * swell),
      transform: `scale(${(0.72 + 0.28 * swell + breathe).toFixed(3)}, ${(0.72 + 0.28 * swell - breathe).toFixed(3)})` }}>{(p) => <span style={p}>{words.join(" ")}</span>}</Ink>
  );
};

// text: "[plain words] *red phrase*"; wordAt: frame each word lands (plan_edit.py), one per word in order.
export const MeaningAccent: React.FC<{ motion: "stone" | "warp" | "press" | "swell"; text: string; dur: number; wordAt: number[]; size?: number }> =
  ({ motion, text, dur, wordAt, size = 150 }) => {
    const f = useCurrentFrame();
    if (!useMontserrat()) return null; // widths need the real font
    const [plain, red] = text.normalize("NFC").split("*").map((s) => s.split(" ").filter(Boolean));
    const stone = motion === "stone";
    const small: Run = { words: plain, at: wordAt, size: stone ? size * 0.7 : fit(plain, size * 0.56) };
    const big: Run = { words: red, at: wordAt.slice(plain.length), size: stone ? size * 1.8 : fit(red, size) };
    const t = f - big.at[big.at.length - 1];
    const sy = motion === "press" ? interpolate(t, [5, 10, 30], [1, 0.64, 0.72], { ...clamp, easing: out }) : 1;
    const leave = interpolate(f, [dur - 4, dur], [0, 1], clamp);
    return (
      <AbsoluteFill style={{ pointerEvents: "none", opacity: 1 - leave }}>
        <div style={{ position: "absolute", top: 260, left: 0, right: 0, display: "flex", justifyContent: "center",
          transform: `translateY(${(-40 * leave).toFixed(1)}px) scale(${interpolate(f, [0, dur], [1, 1.05]).toFixed(4)})` }}>
          {stone ? <Stone small={small} big={big} /> : (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", rowGap: 20 }}>
              {plain.length ? <div style={{ transform: `translateY(${((1 - sy) * 120).toFixed(1)}px)` }}><Line {...small} /></div> : null}
              {motion === "warp" ? <Warp {...big} /> : motion === "swell" ? <Swell {...big} /> : (
                <div style={{ transformOrigin: "50% 100%", transform: `scale(${(1 + (1 - sy) * 0.12).toFixed(3)}, ${sy.toFixed(3)})` }}><Line {...big} color={RED} /></div>
              )}
            </div>
          )}
        </div>
      </AbsoluteFill>
    );
  };

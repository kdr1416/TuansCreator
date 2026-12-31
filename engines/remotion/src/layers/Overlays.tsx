import { rackFade } from "./Cine";
import { Anim } from "../anim/Anim";
import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

import { EDOPI } from "../kit/load-kit";
import type { Overlay } from "../types";
import { CountUpAccent, HighlightAccent, ReviewCard } from "./Mood";
import { BlurFill, BurstAccent, FloatProduct, PunchyLine, SparkleAccent, SpamAccent } from "./Punchy";
import { MeaningAccent } from "./Meaning";

const VIDEO = /\.(mp4|mov|webm|m4v)$/i;

// Fade in/out with the Kit easing (12 frames = 0.4s), static while on screen.
const useFade = (duration: number) => {
  const f = useCurrentFrame();
  return EDOPI.math.atFrame(f, 0, 12) * (1 - EDOPI.math.atFrame(f, duration - 12, duration));
};

// B-roll dissolve (opt-in per overlay): 7 frames in/out against the footage underneath.
const BROLL_FADE = 7;

// B-roll entrances (opt-in): iris = circle opens from the face area; push = card slides up over the footage;
// pop = springs from a rounded card to full frame.
const useEnter = (enter?: Overlay["enter"]): React.CSSProperties => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!enter) return {};
  const s = spring({ frame: f, fps, config: { damping: 16, stiffness: 140, mass: 0.8 } });
  if (enter === "iris") {
    const r = EDOPI.math.atFrame(f, 0, 12) * 120;
    return { clipPath: `circle(${r.toFixed(1)}% at 50% 40%)` };
  }
  if (enter === "push") return { transform: `translateY(${((1 - s) * 100).toFixed(2)}%)`, boxShadow: "0 -30px 60px rgba(0,0,0,0.35)" };
  const r = (1 - Math.min(1, s)) * 60;
  return { transform: `scale(${(0.55 + 0.45 * s).toFixed(3)})`, borderRadius: r, overflow: "hidden" };
};

// split (Owner 27/11): B-roll as a full-width top band with an amber divider, slides down; the speaker
// stays visible below. Ease-out, no bounce.
const SPLIT: React.CSSProperties = { position: "absolute", left: 0, right: 0, top: 0, height: "42%", overflow: "hidden",
  borderBottom: "10px solid var(--accent)", boxShadow: "0 16px 40px rgba(0, 0, 0, 0.35)" };

const BRoll: React.FC<{ ov: Overlay }> = ({ ov }) => {
  const f = useCurrentFrame();
  // footage-edit-punchy (build_edit allows these only when the episode style enables them)
  if (ov.enter === "float" && ov.src) return <FloatProduct src={ov.src} dur={ov.durationFrames} />;
  if (ov.fill === "blur" && ov.src) return <BlurFill src={ov.src} startFrom={ov.startFrom} />;
  const opacity = (ov.fadeIn ? EDOPI.math.atFrame(f, 0, BROLL_FADE) : 1)
    * (ov.fadeOut ? 1 - EDOPI.math.atFrame(f, ov.durationFrames - BROLL_FADE, ov.durationFrames) : 1);
  const style: React.CSSProperties = { width: "100%", height: "100%", objectFit: "cover", transform: `scale(${ov.zoom ?? 1})`,
    ...(ov.tone !== undefined ? { filter: `brightness(${ov.tone})` } : {}) };
  const p = EDOPI.math.atFrame(f, 0, 12);
  const media = (
    <>
      {ov.src && VIDEO.test(ov.src) ? <OffthreadVideo src={staticFile(ov.src)} startFrom={ov.startFrom} muted style={style} /> : null}
      {ov.src && !VIDEO.test(ov.src) ? <Img src={staticFile(ov.src)} style={style} /> : null}
    </>
  );
  if (ov.box) {  // inset card over the footage: white rim, rounded, soft shadow; the image fills the card
    const [x, y, w, h] = ov.box;
    return (
      <AbsoluteFill style={{ opacity, ...useEnter(ov.enter) }}>
        <div style={{ position: "absolute", left: `${x}%`, top: `${y}%`, width: `${w}%`, height: `${h}%`, borderRadius: 32,
          overflow: "hidden", border: "6px solid #FFFFFF", boxShadow: "0 10px 30px rgba(0,0,0,0.35)", backgroundColor: "#F1F8F4" }}>{media}</div>
      </AbsoluteFill>
    );
  }
  if (ov.enter === "split") {
    return (
      <AbsoluteFill style={{ opacity }}>
        <div style={{ ...SPLIT, transform: `translateY(${((1 - p) * -100).toFixed(1)}%)` }}>{media}</div>
      </AbsoluteFill>
    );
  }
  return <AbsoluteFill style={{ opacity, ...useEnter(ov.enter) }}>{media}</AbsoluteFill>;
};

// Text accent (footage-edit, after the reference video): bold uppercase words straight on the footage,
// above the speaker's head. Two tiers: optional small `lead` line, then the big `text` line where *stars*
// mark the words drawn in accent colour. variant "number": the first word is a very large figure.
// `note` is a small attribution line (e.g. "theo lời người bệnh"). Words rise and un-blur in turn; no glow.
const SHADOW = "0 2px 4px rgba(0, 0, 0, 0.45), 0 6px 22px rgba(0, 0, 0, 0.35)";
const WORD_IN = 10;
const WORD_STEP = 3;
const OUT = 8;

const Word: React.FC<{ f: number; at: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ f, at, children, style }) => {
  const p = EDOPI.math.atFrame(f, at, at + WORD_IN);
  return (
    <span style={{ display: "inline-block", opacity: p, filter: `blur(${((1 - p) * 8).toFixed(1)}px)`,
      transform: `translate3d(0, ${((1 - p) * 18).toFixed(1)}px, 0)`, whiteSpace: "pre", ...style }}>
      {children}
    </span>
  );
};

// Stronger accent entrances (opt-in `motion`). slam: each word drops from 2.4x with a spring and the block
// shakes on landing; pop: letters spring up one by one; mask: words slide up from a hidden line, then an
// accent bar sweeps behind the hot words (text turns dark on it).
const SLAM_STEP = 5;
const Slam: React.FC<{ f: number; at: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ f, at, children, style }) => {
  const { fps } = useVideoConfig();
  const s = spring({ frame: f - at, fps, config: { damping: 11, stiffness: 220, mass: 0.7 } });
  const o = EDOPI.math.atFrame(f, at, at + 3);
  return (
    <span style={{ display: "inline-block", opacity: o, transform: `scale(${(2.4 - 1.4 * s).toFixed(3)})`,
      filter: `blur(${((1 - Math.min(1, s)) * 10).toFixed(1)}px)`, whiteSpace: "pre", ...style }}>{children}</span>
  );
};
const PopLetters: React.FC<{ f: number; at: number; text: string; style?: React.CSSProperties }> = ({ f, at, text, style }) => {
  const { fps } = useVideoConfig();
  return (
    <span style={{ display: "inline-block", whiteSpace: "pre", ...style }}>
      {Array.from(text).map((ch, k) => {
        const s = spring({ frame: f - at - k, fps, config: { damping: 10, stiffness: 260, mass: 0.6 } });
        return <span key={k} style={{ display: "inline-block", transform: `translateY(${((1 - s) * 50).toFixed(1)}px) scale(${Math.max(0, s).toFixed(3)})`,
          opacity: Math.min(1, s * 3) }}>{ch}</span>;
      })}
    </span>
  );
};
// Owner G4 (02/12): the hot run is ONE unit (no wrap inside), with one continuous flat bar behind it.
const MaskWord: React.FC<{ f: number; at: number; hot: boolean; barAt: number; children: React.ReactNode; style?: React.CSSProperties }> =
  ({ f, at, hot, barAt, children, style }) => {
    const p = EDOPI.math.atFrame(f, at, at + 9);
    const bar = hot ? EDOPI.math.atFrame(f, barAt, barAt + 10) : 0;
    return (
      <span style={{ display: "inline-block", position: "relative", padding: hot ? "0 22px" : 0, whiteSpace: "nowrap", ...style }}>
        {hot ? <span style={{ position: "absolute", left: 0, right: 0, top: "6%", bottom: "2%", background: "var(--accent)", borderRadius: 6,
          transform: `scaleX(${bar.toFixed(3)})`, transformOrigin: "left center" }} /> : null}
        <span style={{ display: "inline-block", overflow: "hidden", position: "relative", verticalAlign: "bottom" }}>
          <span style={{ display: "inline-block", transform: `translateY(${((1 - p) * 110).toFixed(1)}%)`,
            color: hot && bar > 0.5 ? "var(--on-accent)" : hot ? "var(--accent)" : undefined,
            textShadow: hot && bar > 0.5 ? "none" : undefined, whiteSpace: "pre" }}>{children}</span>
        </span>
      </span>
    );
  };

// Demo candidates (27/11). marker: an amber band sweeps behind the lower half of the hot words;
// underline: the hot words get a self-drawn amber underline; stack: one word per line, sliding in from
// alternate sides. Words still rise/un-blur; no glow, no bounce.
const Decor: React.FC<{ f: number; at: number; barAt: number; kind: "marker" | "underline"; hot: boolean; canvas?: boolean;
  children: React.ReactNode; style?: React.CSSProperties }> = ({ f, at, barAt, kind, hot, canvas, children, style }) => {
  const p = EDOPI.math.atFrame(f, at, at + WORD_IN);
  const bar = hot ? EDOPI.math.atFrame(f, barAt, barAt + 8) : 0;
  const band: React.CSSProperties = kind === "marker"
    ? { left: -14, right: -14, top: "52%", bottom: "2%", borderRadius: 4 }
    : { left: 2, right: 2, bottom: "-10%", height: 14, borderRadius: 7 };
  return (
    <span style={{ display: "inline-block", position: "relative", opacity: p, whiteSpace: "nowrap",
      filter: `blur(${((1 - p) * 8).toFixed(1)}px)`, transform: `translate3d(0, ${((1 - p) * 18).toFixed(1)}px, 0)`, ...style,
      color: hot && kind === "marker" ? (canvas ? "var(--on-accent)" : "#FFFFFF") : style?.color,
      textShadow: hot && kind === "marker" && canvas ? "none" : undefined }}>
      {hot ? <span style={{ position: "absolute", background: "var(--accent)", transform: `scaleX(${bar.toFixed(3)})`,
        transformOrigin: "left center", ...band }} /> : null}
      <span style={{ position: "relative" }}>{children}</span>
    </span>
  );
};
const STACK_STEP = 5;
const StackWord: React.FC<{ f: number; at: number; side: number; children: React.ReactNode; style?: React.CSSProperties }> =
  ({ f, at, side, children, style }) => {
    const p = EDOPI.math.atFrame(f, at, at + 10);
    return (
      <span style={{ display: "block", opacity: p, whiteSpace: "pre", transform: `translate3d(${((1 - p) * 140 * side).toFixed(1)}px, 0, 0)`,
        filter: `blur(${((1 - p) * 6).toFixed(1)}px)`, ...style }}>{children}</span>
    );
  };

const TextAccent: React.FC<{ ov: Overlay }> = ({ ov }) => {
  const f = useCurrentFrame();
  const out = 1 - EDOPI.math.atFrame(f, ov.durationFrames - OUT, ov.durationFrames);
  const leadWords = ov.lead ? ov.lead.split(" ") : [];
  // "CHỈ *SỤP MÍ*" -> [["CHỈ", false], ["SỤP", true], ["MÍ", true]]
  const words: [string, boolean][] = [];
  (ov.text ?? "").split(/(\*[^*]+\*)/).filter(Boolean).forEach((part) => {
    const hot = part.startsWith("*");
    part.replace(/\*/g, "").split(" ").filter(Boolean).forEach((w) => words.push([w, hot]));
  });
  // Owner G4: mask/marker/underline/plain keep each hot run together (one band, never broken across lines)
  const grouped = !ov.motion || ["mask", "marker", "underline"].includes(ov.motion);
  if (grouped && ov.variant !== "number") {
    for (let k = words.length - 1; k > 0; k--)
      if (words[k][1] && words[k - 1][1]) { words[k - 1] = [words[k - 1][0] + " " + words[k][0], true]; words.splice(k, 1); }
  }
  const number = ov.variant === "number";
  const canvas = ov.theme === "canvas";
  const hotColor = canvas ? "var(--accent-strong)" : "var(--accent)";
  // Owner 27/11: stacked words read small against the empty frame, so the stack runs larger.
  const baseSize = ov.motion === "stack" ? 150 : canvas ? 120 : 104;
  // a hot run must fit one line (~880 px; Barlow 800 caps ≈ 0.6 em per glyph incl. band padding)
  const longest = Math.max(1, ...words.filter(([, h]) => h).map(([w]) => w.length));
  // and a short line that would leave one orphan word shrinks (down to 84 px) to sit on one line
  const total = words.reduce((a, [w]) => a + w.length + 1, -1) + 1;
  const runFit = Math.min(baseSize, Math.floor(880 / (longest * 0.6)));
  const lineFit = Math.floor(820 / (total * 0.52)); // measured ≈ 0.52 em per glyph, 60 px band padding
  const mainSize = !grouped ? baseSize : lineFit < runFit && lineFit >= 84 ? lineFit : runFit;
  let i = 0;
  const at = () => 2 + WORD_STEP * i++;
  const slamAt = (k: number) => 2 + WORD_STEP * leadWords.length + 4 + SLAM_STEP * k;
  // slam: the block jolts for 5 frames each time a word lands (spring settles ~6 frames after its start)
  const lands = ov.motion === "slam" ? words.map((_, k) => slamAt(k) + 4) : [];
  const jolt = lands.reduce((a, l) => (f >= l && f < l + 5 ? Math.sin((f - l) * 2.4) * 14 * (1 - (f - l) / 5) : a), 0);
  return (
    <AbsoluteFill style={{ opacity: out, pointerEvents: "none" }}>
      {/* soft scrim so white words read on bright curtains; fades with the accent */}
      {canvas ? null : <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(10, 25, 18, 0.42) 0%, rgba(10, 25, 18, 0.18) 28%, rgba(10, 25, 18, 0) 42%)",
        opacity: EDOPI.math.atFrame(f, 0, WORD_IN) }} />}
      <AbsoluteFill style={{ justifyContent: canvas ? "center" : "flex-start", alignItems: "center",
        paddingTop: canvas ? 0 : "var(--safe-top)", paddingBottom: canvas ? 260 : 0,
        transform: jolt ? `translate(${jolt.toFixed(1)}px, ${(jolt * 0.5).toFixed(1)}px)` : undefined,
        textAlign: "center", color: canvas ? "var(--primary-dark)" : "#FFFFFF",
        textShadow: canvas ? "0 8px 24px rgba(150, 100, 70, 0.22)" : SHADOW, fontWeight: 800, textTransform: "uppercase" }}>
        {leadWords.length ? (
          <div style={{ fontSize: canvas || ov.motion === "stack" ? 60 : 50, letterSpacing: "0.02em", lineHeight: 1.1, marginBottom: 6,
            color: canvas ? "var(--primary)" : undefined }}>
            {leadWords.map((w, k) => <Word key={k} f={f} at={at()}>{w + (k < leadWords.length - 1 ? " " : "")}</Word>)}
          </div>
        ) : null}
        <div style={{ fontSize: mainSize, lineHeight: 1.02, letterSpacing: "-0.01em", maxWidth: 900, display: "flex",
          flexWrap: "wrap", justifyContent: "center", alignItems: "baseline", columnGap: 26,
          ...(ov.motion === "stack" ? { flexDirection: "column", alignItems: "center", rowGap: 4 } : {}) }}>
          {words.map(([w, hot], k) => {
            const style = { color: hot ? hotColor : undefined,
              fontSize: number ? (k === 0 ? 220 : 84) : undefined, lineHeight: number && k === 0 ? 0.9 : undefined };
            if (ov.motion === "slam") return <Slam key={k} f={f} at={slamAt(k)} style={style}>{w}</Slam>;
            if (ov.motion === "pop") return <PopLetters key={k} f={f} at={at() + k * 2} text={w} style={style} />;
            const barAt = 4 + 3 * (leadWords.length + words.length) + 4 * words.slice(0, k).filter(([, h]) => h).length;
            if (ov.motion === "marker" || ov.motion === "underline")
              return <Decor key={k} f={f} at={at()} barAt={barAt} kind={ov.motion} hot={hot} canvas={canvas} style={style}>{w}</Decor>;
            if (ov.motion === "stack")
              return <StackWord key={k} f={f} at={2 + WORD_STEP * leadWords.length + 3 + STACK_STEP * k} side={k % 2 ? 1 : -1}
                style={style}>{w}</StackWord>;
            if (ov.motion === "mask") return <MaskWord key={k} f={f} at={at()} hot={hot} barAt={4 + 3 * (leadWords.length + words.length)}
              style={{ ...style, color: undefined }}>{w}</MaskWord>;
            return <Word key={k} f={f} at={at()} style={style}>{w}</Word>;
          })}
        </div>
        {ov.note ? (
          <Word f={f} at={at() + 4} style={{ marginTop: 14, fontSize: 32, fontWeight: 600, textTransform: "none",
            letterSpacing: "0.01em", color: "rgba(255, 255, 255, 0.92)" }}>{ov.note}</Word>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// Lower third: speaker name above the caption zone, left-aligned to the safe margin.
// Lower-third (Owner 27/11): name in bold white, optional `note` = specialty line in soft green, on a dark
// green card with an amber edge, just above the caption zone (--safe-bottom). Slides in from the left.
const LowerThird: React.FC<{ ov: Overlay }> = ({ ov }) => {
  const f = useCurrentFrame();
  const p = useFade(ov.durationFrames);
  const x = (1 - EDOPI.math.atFrame(f, 0, 12)) * -60;
  return (
    <div
      style={{
        position: "absolute", left: "var(--safe-left)", bottom: "var(--safe-bottom)", opacity: p,
        transform: `translate3d(${x.toFixed(1)}px, 0, 0)`, maxWidth: 820,
        background: "rgba(15, 77, 54, 0.92)", borderLeft: "10px solid var(--accent)", borderRadius: 16,
        padding: "16px 30px 18px 26px", boxShadow: "0 10px 30px rgba(0, 0, 0, 0.35)", color: "#FFFFFF",
      }}
    >
      <div style={{ fontSize: 50, fontWeight: 800, lineHeight: 1.1 }}>{ov.text}</div>
      {ov.note ? <div style={{ fontSize: 30, fontWeight: 600, lineHeight: 1.25, marginTop: 6, color: "#BFE6CF" }}>{ov.note}</div> : null}
    </div>
  );
};

const Icon: React.FC<{ ov: Overlay }> = ({ ov }) => {
  const p = useFade(ov.durationFrames);
  return ov.src ? (
    <Img src={staticFile(ov.src)} style={{ position: "absolute", right: "var(--safe-right)", top: "var(--safe-top)", width: 180, opacity: p, transform: `scale(${0.9 + 0.1 * p})` }} />
  ) : null;
};

// Annotation (Owner 27/11): a self-drawn red ring around what the speaker points at, or a curved
// arrow towards it; coordinates in % of the frame. Never placed over the face (checked by eye in review).
const DRAW = 14;
const RED = "#D7261E"; // Owner 27/11: ring and arrow in the caption red
const Annotation: React.FC<{ ov: Overlay }> = ({ ov }) => {
  const f = useCurrentFrame();
  const { width: W, height: H } = useVideoConfig(); // % of whatever frame the episode uses
  const out = 1 - EDOPI.math.atFrame(f, ov.durationFrames - OUT, ov.durationFrames);
  const draw = EDOPI.math.atFrame(f, 2, 2 + DRAW);
  const stroke = { fill: "none", stroke: RED, strokeWidth: 12, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  let body: React.ReactNode = null;
  if (ov.shape === "circle" && ov.box) {
    const [x, y, w, h] = ov.box;
    const cx = ((x + w / 2) * W) / 100, cy = ((y + h / 2) * H) / 100, rx = (w / 2) * W / 100, ry = (h / 2) * H / 100;
    // ~1.08 turns with a slight spiral so the stroke overlaps like a hand-drawn ring
    const pts = Array.from({ length: 61 }, (_, i) => {
      const a = -2.2 + (i / 60) * Math.PI * 2 * 1.08;
      const g = 1 + 0.05 * (i / 60);
      return `${(cx + rx * g * Math.cos(a)).toFixed(1)},${(cy + ry * g * Math.sin(a)).toFixed(1)}`;
    });
    body = <polyline points={pts.join(" ")} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - draw} {...stroke} />;
  }
  if (ov.shape === "arrow" && ov.path) {
    const [x1, y1, x2, y2] = ov.path.map((v, i) => (v * (i % 2 ? H : W)) / 100);
    const mx = (x1 + x2) / 2 - (y2 - y1) * 0.18, my = (y1 + y2) / 2 + (x2 - x1) * 0.18; // bend
    const ang = Math.atan2(y2 - my, x2 - mx);
    const head = EDOPI.math.atFrame(f, DRAW, DRAW + 7);
    const L = 54 * head;
    const wing = (k: number) => `M ${x2.toFixed(1)} ${y2.toFixed(1)} L ${(x2 - L * Math.cos(ang + k * 0.5)).toFixed(1)} ${(y2 - L * Math.sin(ang + k * 0.5)).toFixed(1)}`;
    body = (
      <>
        <path d={`M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}`} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - draw} {...stroke} />
        {head > 0 ? <path d={`${wing(1)} ${wing(-1)}`} {...stroke} /> : null}
      </>
    );
  }
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", opacity: out,
      filter: "drop-shadow(0 4px 10px rgba(0, 0, 0, 0.45))" }}>{body}</svg>
  );
};

// footage-edit-punchy accents: Montserrat Black, whole-phrase pop / drop / reveal / stamp / snap (PunchyLine, split "word" opt-in),
// sparkle / burst / spam, mark badge.
// Other motions (slam, mask, …) keep the base accent.
const PunchyText: React.FC<{ ov: Overlay }> = ({ ov }) => {
  const text = ov.text ?? "", dur = ov.durationFrames;
  if (ov.motion === "sparkle") return <SparkleAccent text={text} dur={dur} />;
  if (ov.motion === "burst") return <BurstAccent text={text} dur={dur} />;
  if (ov.motion === "spam") return <SpamAccent text={text} dur={dur} />;
  if (ov.motion === "highlight") return <HighlightAccent text={text} dur={dur} at={ov.beats?.length ? ov.beats[ov.beats.length - 1] : 8} size={ov.size} />;
  if (ov.motion === "stone" || ov.motion === "warp" || ov.motion === "press" || ov.motion === "swell")
    return <MeaningAccent motion={ov.motion} text={text} dur={dur} wordAt={ov.wordAt ?? [0]} size={ov.size} />;
  if (ov.motion === "countup") return <CountUpAccent value={parseFloat(text.replace(",", "."))} suffix={text.replace(/^[\d.,]+/, "")} label={ov.lead ?? ""} dur={dur} />;
  if (!ov.motion || ov.motion === "pop" || ov.motion === "drop" || ov.motion === "reveal" || ov.motion === "stamp" || ov.motion === "snap")
    return <PunchyLine motion={ov.motion ?? "pop"} text={text} dur={dur} size={ov.size} lead={ov.lead} hotAt={ov.hotAt} beats={ov.beats} leadAt={ov.leadAt} split={ov.split} oneLine={ov.oneLine} list={ov.list}
      mark={ov.mark === "x" || ov.mark === "check" ? ov.mark : undefined} warn={ov.mark === "warn"} implant={ov.mark === "implant"} />;
  return <TextAccent ov={ov} />;
};

// props.cine.rack: full-frame B-roll fades in and out over the defocused footage (Cine.tsx)
const SoftIn: React.FC<{ ov: Overlay; all: Overlay[]; soft?: boolean; children: React.ReactNode }> = ({ ov, all, soft, children }) => {
  const f = useCurrentFrame();
  return soft && !ov.box ? <AbsoluteFill style={{ opacity: rackFade(ov, f, all) }}>{children}</AbsoluteFill> : <>{children}</>;
};

const ACCENT_TOP = 260; // default top of the accent block (TopThird in Punchy.tsx); edit.json "top" moves it off a head or a label

// "fx" overlays are not drawn here: Episode applies them to the footage layer (PunchyFx).
// B-roll paints first so text, lower-thirds and marks stay on top whatever the overlay order in edit.json.
export const Overlays: React.FC<{ overlays: Overlay[]; punchy?: boolean; soft?: boolean }> = ({ overlays, punchy, soft }) => (
  <>
    {[...overlays.filter((ov) => ov.type === "anim" || ov.type === "broll"), ...overlays.filter((ov) => !["anim", "broll", "fx"].includes(ov.type))].map((ov) => (
      <Sequence key={ov.id} from={ov.startFrame} durationInFrames={Math.max(1, ov.durationFrames)} name={ov.id}>
        {ov.type === "anim" || ov.type === "broll" ? <SoftIn ov={ov} all={overlays} soft={soft}>{ov.type === "anim" ? <Anim ov={ov} /> : <BRoll ov={ov} />}</SoftIn> : null}
        {ov.type === "text" ? (
          <AbsoluteFill style={ov.top !== undefined ? { transform: `translateY(${ov.top - ACCENT_TOP}px)` } : undefined}>
            {punchy ? <PunchyText ov={ov} /> : <TextAccent ov={ov} />}
          </AbsoluteFill>
        ) : null}
        {ov.type === "review" ? <ReviewCard quote={ov.text ?? ""} name={ov.name ?? ""} dur={ov.durationFrames} /> : null}
        {ov.type === "lower-third" ? <LowerThird ov={ov} /> : null}
        {ov.type === "icon" && ov.anchor !== "caption" ? <Icon ov={ov} /> : null}
        {ov.type === "annotation" ? <Annotation ov={ov} /> : null}
      </Sequence>
    ))}
  </>
);

import React, { useCallback, useRef } from "react";
import { AbsoluteFill, interpolate, OffthreadVideo, useCurrentFrame } from "remotion";
import type { Overlay } from "../types";

// Footage effects that act on the picture itself (Owner duyệt demo 21/12/2026; bloom bỏ theo Owner).
// chroma: real RGB split of the footage (lens aberration), hits on entry then settles.
// cinebars: cinematic moment, letterbox bars slide in, picture desaturates, corners darken.
// Owner G4 24/12/2026 asked for more, medium to strong emotion (approved 25/12/2026):
// dolly: crash zoom with real radial motion blur, then a slow creep. ghost: double vision with colour fringes.
// focuspull: lens defocus (disc bokeh), then the focus racks back. spotlight: everything but `box` blurs and dims.
// lightleak: warm film leak drifting in from the edges.
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const smooth = (x: number) => x * x * (3 - 2 * x);
const FOOT_FX = ["chroma", "cinebars", "dolly", "ghost", "focuspull", "spotlight", "lightleak"];

const active = (overlays: Overlay[], f: number) =>
  overlays.filter((o) => o.type === "fx" && FOOT_FX.includes(o.fx ?? "") && f >= o.startFrame && f < o.startFrame + o.durationFrames);

// 0..1 envelope: ease in over `a` frames, out over `b`
const env = (t: number, dur: number, a: number, b: number) =>
  smooth(Math.min(interpolate(t, [0, a], [0, 1], clamp), interpolate(t, [dur - b, dur], [1, 0], clamp)));

const chromaShift = (t: number, dur: number) => (16 * Math.exp(-t / 5) + 4 + 3 * Math.abs(Math.sin(t * 0.9))) * env(t, dur, 1, 6);

// ---- lens effects: the footage frame is redrawn on a canvas as many weighted samples, i.e. true motion / lens blur ----
type Sample = { s: number; x: number; y: number; a: number }; // scale, shift in px, opacity over the samples below
const mean = (n: number, at: (i: number) => Omit<Sample, "a">): Sample[] => Array.from({ length: n }, (_, i) => ({ ...at(i), a: 1 / (i + 1) }));

const dollyZoom = (t: number, dur: number) =>
  1 + (0.17 * (1 - Math.exp(-Math.max(0, t) / 2.6)) + 0.03 * interpolate(t, [0, dur], [0, 1], clamp)) * smooth(interpolate(t, [dur - 10, dur], [1, 0], clamp));
const ghostSway = (t: number, dur: number) => env(t, dur, 5, 9) * Math.cos(t * 0.22);
const BOKEH = 30; // px, blur disc radius
const defocus = (t: number, dur: number) => { // soft until ~55% of the window, racks through sharp, small overshoot, settles
  const r = interpolate(t, [0, 5, dur * 0.4, dur * 0.62, dur * 0.72, dur * 0.85], [0, 1, 0.85, 0, 0.16, 0], clamp);
  return BOKEH * smooth(r);
};

const lensSamples = (overlays: Overlay[], f: number): Sample[] | undefined => {
  const o = active(overlays, f).find((v) => v.fx === "dolly" || v.fx === "ghost" || v.fx === "focuspull");
  if (!o) return undefined;
  const t = f - o.startFrame, dur = o.durationFrames;
  if (o.fx === "dolly") {
    const z = dollyZoom(t, dur), smear = Math.min(0.2, 2.6 * Math.abs(dollyZoom(t + 0.5, dur) - dollyZoom(t - 0.5, dur)));
    return mean(smear > 0.012 ? 24 : 1, (i) => ({ s: z + (smear * i) / 24, x: 0, y: 0 }));
  }
  if (o.fx === "ghost") {
    const d = 78 * ghostSway(t, dur), k = env(t, dur, 5, 9);
    const trail = [1, -1].flatMap((side) => Array.from({ length: 6 }, (_, i) => {
      const p = (i + 1) / 6;
      return { s: 1 + 0.05 * k * p, x: side * d * p, y: -side * d * 0.18 * p, a: i === 5 ? 0.34 * k : 0.09 * k };
    }));
    return [{ s: 1 + 0.03 * k, x: 0, y: 0, a: 1 }, ...trail];
  }
  const r = defocus(t, dur), s = 1 + 0.06 * (r / BOKEH) + (r ? (2 * r) / 1080 : 0); // focus breathing; the extra scale keeps the edges covered
  return mean(r > 0.6 ? 40 : 1, (i) => ({ s, x: r * Math.sqrt((i + 0.5) / 40) * Math.cos(i * 2.39996), y: r * Math.sqrt((i + 0.5) / 40) * Math.sin(i * 2.39996) }));
};

// Footage element of a cut; `at` = frame in the video. Without a lens effect it is the plain OffthreadVideo.
export const Shot: React.FC<React.ComponentProps<typeof OffthreadVideo> & { overlays: Overlay[]; at: number }> = ({ overlays, at, ...video }) => {
  const canvas = useRef<HTMLCanvasElement>(null);
  const draw = useCallback((img: CanvasImageSource) => {
    const c = canvas.current, ctx = c?.getContext("2d"), samples = lensSamples(overlays, at);
    if (!c || !ctx || !samples) return;
    const W = c.width, H = c.height;
    const iw = (img as HTMLImageElement).naturalWidth || (img as HTMLVideoElement).videoWidth, ih = (img as HTMLImageElement).naturalHeight || (img as HTMLVideoElement).videoHeight;
    const cover = Math.max(W / iw, H / ih);
    for (const { s, x, y, a } of samples) { // around 50% 38%, where the speaker's head usually is
      const w = iw * cover * s, h = ih * cover * s;
      ctx.globalAlpha = a;
      ctx.drawImage(img, (W - iw * cover) / 2 * s + W * 0.5 * (1 - s) + x, (H - ih * cover) / 2 * s + H * 0.38 * (1 - s) + y, w, h);
    }
  }, [overlays, at]);
  return (
    <>
      <OffthreadVideo {...video} onVideoFrame={draw} />
      {lensSamples(overlays, at) ? <canvas key={at} ref={canvas} width={1080} height={1920} style={{ ...video.style, position: "absolute", inset: 0 }} /> : null}
    </>
  );
};

// slow push toward the lit part while the spotlight is on
export const footFxTransform = (overlays: Overlay[], f: number): string | undefined => {
  const o = active(overlays, f).find((v) => v.fx === "spotlight" || v.fx === "ghost");
  if (o?.fx === "ghost") return `scale(${(1 + 0.02 * env(f - o.startFrame, o.durationFrames, 5, 9)).toFixed(4)})`; // keeps the colour fringe of the frame edge out of view
  return o ? `scale(${(1 + 0.07 * env(f - o.startFrame, o.durationFrames, o.durationFrames * 0.7, 8)).toFixed(4)})` : undefined;
};

const Spotlight: React.FC<{ o: Overlay }> = ({ o }) => {
  const k = env(useCurrentFrame() - o.startFrame, o.durationFrames, 10, 8);
  const [x, y, w, h] = o.box ?? [20, 12, 60, 50];
  const mask = (a: number, b: number) => `radial-gradient(ellipse ${w * 0.7}% ${h * 0.7}% at ${x + w / 2}% ${y + h / 2}%, transparent ${a}%, #000 ${b}%)`;
  const layer = (blur: number, light: number, m: string) => (
    <AbsoluteFill style={{ background: `rgba(0,0,0,${(light * k).toFixed(3)})`, backdropFilter: `blur(${(blur * k).toFixed(1)}px) saturate(${(1 - 0.35 * k).toFixed(3)})`, maskImage: m, WebkitMaskImage: m }} />
  );
  return <>{layer(6, 0.3, mask(62, 100))}{layer(20, 0.46, mask(88, 150))}</>;
};

const LightLeak: React.FC<{ o: Overlay }> = ({ o }) => {
  const t = useCurrentFrame() - o.startFrame, p = t / o.durationFrames;
  const k = env(t, o.durationFrames, 14, 12) * (0.88 + 0.07 * Math.sin(t * 0.31) + 0.05 * Math.sin(t * 0.83 + 1)); // slow uneven light, no flicker
  const blob = (cx: number, cy: number, rx: number, ry: number, id: string) => <ellipse cx={cx} cy={cy} rx={rx} ry={ry} fill={`url(#${id})`} />;
  return (
    <svg viewBox="0 0 270 480" width={1080} height={1920} style={{ position: "absolute", inset: 0, mixBlendMode: "screen", opacity: k }}>
      <defs>
        {[["leak-core", "#FFE2A0"], ["leak-amber", "#FF8A2A"], ["leak-rose", "#FF3D4A"]].map(([id, c]) => (
          <radialGradient key={id} id={id}><stop offset="0" stopColor={c} stopOpacity="1" /><stop offset=".45" stopColor={c} stopOpacity=".5" /><stop offset="1" stopColor={c} stopOpacity="0" /></radialGradient>
        ))}
        <filter id="leak-warp" x="-30%" y="-30%" width="160%" height="160%">
          <feTurbulence type="fractalNoise" baseFrequency="0.007 0.004" numOctaves={2} seed={11} result="n" />
          <feDisplacementMap in="SourceGraphic" in2="n" scale={110} xChannelSelector="R" yChannelSelector="G" />
          <feGaussianBlur stdDeviation="7" />
        </filter>
      </defs>
      <g filter="url(#leak-warp)">
        {blob(285 - 40 * p, 110 + 70 * p, 150, 260, "leak-amber")}
        {blob(300 - 60 * p, 60 + 120 * p, 95, 170, "leak-core")}
        {blob(-10 + 45 * p, 400 - 60 * p, 130, 210, "leak-rose")}
        {blob(-20 + 50 * p, 460 - 90 * p, 80, 140, "leak-amber")}
      </g>
    </svg>
  );
};

export const FootFxDefs: React.FC<{ overlays: Overlay[] }> = ({ overlays }) => {
  const f = useCurrentFrame();
  const ch = active(overlays, f).find((o) => o.fx === "chroma" || o.fx === "ghost");
  if (!ch) return null;
  const d = ch.fx === "ghost" ? 9 * ghostSway(f - ch.startFrame, ch.durationFrames) : chromaShift(f - ch.startFrame, ch.durationFrames);
  const pick = (r: number, g: number, b: number) => `${r} 0 0 0 0  0 ${g} 0 0 0  0 0 ${b} 0 0  0 0 0 1 0`;
  return (
    <svg width="0" height="0" style={{ position: "absolute" }}>
      <filter id="fx-chroma" x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
        <feColorMatrix in="SourceGraphic" type="matrix" values={pick(1, 0, 0)} result="r" />
        <feOffset in="r" dx={d} dy={d * 0.25} result="ro" />
        <feColorMatrix in="SourceGraphic" type="matrix" values={pick(0, 1, 0)} result="g" />
        <feColorMatrix in="SourceGraphic" type="matrix" values={pick(0, 0, 1)} result="b" />
        <feOffset in="b" dx={-d} dy={-d * 0.25} result="bo" />
        <feBlend in="ro" in2="g" mode="screen" result="rg" />
        <feBlend in="rg" in2="bo" mode="screen" />
      </filter>
    </svg>
  );
};

// CSS filter for the footage layer
export const footFxFilter = (overlays: Overlay[], f: number): string | undefined => {
  const parts: string[] = [];
  for (const o of active(overlays, f)) {
    if (o.fx === "chroma") parts.push("url(#fx-chroma)");
    if (o.fx === "ghost") parts.push("url(#fx-chroma)", `saturate(${(1 - 0.25 * env(f - o.startFrame, o.durationFrames, 5, 9)).toFixed(3)})`);
    if (o.fx === "lightleak") {
      const k = env(f - o.startFrame, o.durationFrames, 14, 12);
      parts.push(`sepia(${(0.16 * k).toFixed(3)}) saturate(${(1 + 0.18 * k).toFixed(3)}) contrast(${(1 + 0.04 * k).toFixed(3)})`);
    }
    if (o.fx === "cinebars") {
      const k = env(f - o.startFrame, o.durationFrames, 12, 10);
      parts.push(`saturate(${(1 - 0.35 * k).toFixed(3)}) contrast(${(1 + 0.08 * k).toFixed(3)})`);
    }
  }
  return parts.length ? parts.join(" ") : undefined;
};

const BAR = 220; // px at 1080×1920: wide-screen feel without hitting the accent zone

export const FootFxTop: React.FC<{ overlays: Overlay[] }> = ({ overlays }) => {
  const f = useCurrentFrame();
  const on = (fx: string) => active(overlays, f).find((o) => o.fx === fx);
  const spot = on("spotlight"), leak = on("lightleak"), hit = on("dolly"), bars = on("cinebars");
  if (spot) return <AbsoluteFill style={{ pointerEvents: "none" }}><Spotlight o={spot} /></AbsoluteFill>;
  if (leak) return <AbsoluteFill style={{ pointerEvents: "none" }}><LightLeak o={leak} /></AbsoluteFill>;
  if (hit) return <AbsoluteFill style={{ pointerEvents: "none", opacity: env(f - hit.startFrame, hit.durationFrames, 5, 10),
    background: "radial-gradient(ellipse 75% 62% at 50% 40%, rgba(0,0,0,0) 45%, rgba(0,0,0,.5) 100%)" }} />;
  if (!bars) return null;
  const k = env(f - bars.startFrame, bars.durationFrames, 12, 10);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 70% 55% at 50% 45%, rgba(0,0,0,0) 50%, rgba(0,0,0,.55) 100%)", opacity: k }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: BAR * k, background: "#000" }} />
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: BAR * k, background: "#000" }} />
    </AbsoluteFill>
  );
};

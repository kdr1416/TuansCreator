import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import type { Cine, Overlay, Segment } from "../types";

// Opt-in "cinematic" polish (props.cine). Proposal for Owner 19/12/2026, not in brand style yet.
// rack: footage defocuses + dims under full-frame B-roll, the B-roll fades in/out over it.
// drift: slow push-in on each talking-head segment. grain: film grain + vignette. leak: warm light leak at listed cuts.
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const smooth = (x: number) => x * x * (3 - 2 * x);
const fullFrame = (ov: Overlay) => (ov.type === "anim" || ov.type === "broll") && !ov.box;
const covers = (overlays: Overlay[], ov: Overlay, f: number) =>
  overlays.some((o) => o !== ov && fullFrame(o) && f >= o.startFrame && f < o.startFrame + o.durationFrames);
const joinedIn = (overlays: Overlay[], ov: Overlay) => covers(overlays, ov, ov.startFrame - 1);
const joinedOut = (overlays: Overlay[], ov: Overlay) => covers(overlays, ov, ov.startFrame + ov.durationFrames);

// 0..1: how far a full-frame B-roll covers frame f (footage starts defocusing 6 frames early)
export const rackEnv = (overlays: Overlay[], f: number) => {
  let e = 0;
  for (const ov of overlays.filter(fullFrame)) {
    const end = ov.startFrame + ov.durationFrames;
    // joined to a neighbour B-roll: step at the boundary (the neighbour carries the envelope), no ramp
    const v = Math.min(joinedIn(overlays, ov) ? +(f >= ov.startFrame) : interpolate(f, [ov.startFrame - 6, ov.startFrame + 6], [0, 1], clamp),
      joinedOut(overlays, ov) ? +(f < end) : interpolate(f, [end - 10, end], [1, 0], clamp));
    e = Math.max(e, smooth(v));
  }
  return e;
};
// opacity of a full-frame B-roll at its own local frame; no ramp where another B-roll is on screen (Owner G4 21/12: no footage flash inside a run)
export const rackFade = (ov: Overlay, f: number, overlays: Overlay[]) =>
  smooth(Math.min(joinedIn(overlays, ov) ? 1 : interpolate(f, [0, 8], [0, 1], clamp),
    joinedOut(overlays, ov) ? 1 : interpolate(f, [ov.durationFrames - 8, ov.durationFrames], [1, 0], clamp)));

export const cineFilter = (cine: Cine | undefined, overlays: Overlay[], f: number) => {
  const e = cine?.rack ? rackEnv(overlays, f) : 0;
  return e > 0.001 ? `blur(${(18 * e).toFixed(2)}px) brightness(${(1 - 0.3 * e).toFixed(3)}) saturate(${(1 - 0.3 * e).toFixed(3)})` : "";
};

export const cineTransform = (cine: Cine | undefined, segments: Segment[], overlays: Overlay[], f: number) => {
  let k = 1;
  if (cine?.drift) {
    const i = segments.findIndex((s) => f >= s.startFrame && f < s.startFrame + s.durationFrames);
    // push in, then pull out on the next segment: the scale meets at every cut, no snap back (Owner G4 21/12)
    if (i >= 0) { const p = smooth((f - segments[i].startFrame) / segments[i].durationFrames); k *= 1 + 0.04 * (i % 2 ? 1 - p : p); }
  }
  if (cine?.rack) k *= 1 + 0.06 * rackEnv(overlays, f);
  return k === 1 ? "" : `scale(${k.toFixed(4)})`;
};

export const CineTop: React.FC<{ cine?: Cine; segments: Segment[] }> = ({ cine, segments }) => {
  const f = useCurrentFrame();
  if (!cine) return null;
  const cut = cine.leak?.length ? segments.find((s) => cine.leak!.includes(s.id) && f >= s.startFrame - 8 && f < s.startFrame + 14) : undefined;
  const t = cut ? f - cut.startFrame : 0;
  const o = cut ? (t < 0 ? interpolate(t, [-8, 0], [0, 0.9], clamp) : interpolate(t, [0, 14], [0.9, 0], clamp)) : 0;
  const x = interpolate(t, [-8, 14], [-25, 75], clamp);
  return (
    <>
      {cut ? (
        <AbsoluteFill style={{ pointerEvents: "none", mixBlendMode: "screen", opacity: smooth(o),
          background: `radial-gradient(ellipse 55% 38% at ${x}% 30%, rgba(255,150,60,1), rgba(255,110,40,0) 75%),
            radial-gradient(ellipse 40% 60% at ${100 - x * 0.6}% 70%, rgba(255,80,110,.9), rgba(255,90,120,0) 70%),
            radial-gradient(ellipse 80% 30% at 50% ${20 + x * 0.3}%, rgba(255,240,200,.6), rgba(255,240,200,0) 70%)` }} />
      ) : null}
      {cine.grain ? (
        <>
          <AbsoluteFill style={{ pointerEvents: "none", background: "radial-gradient(ellipse 75% 60% at 50% 42%, rgba(0,0,0,0) 55%, rgba(0,0,0,.32) 100%)" }} />
          <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, pointerEvents: "none", mixBlendMode: "overlay", opacity: 0.22 }}>
            <filter id="cine-grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={f % 97} stitchTiles="stitch" /><feColorMatrix type="saturate" values="0" /></filter>
            <rect width="100%" height="100%" filter="url(#cine-grain)" />
          </svg>
        </>
      ) : null}
    </>
  );
};

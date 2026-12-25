import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import type { CutFx, Segment } from "../types";

// Cut transitions (opt-in, footage-edit candidate). They play ON the cut, never overlap segments,
// so the approved timing and speech stay the same. One flash per cut: well under 3 flashes/second.
export const FX_OUT = 4; // frames before the cut (outgoing segment)
export const FX_IN = 8; // frames after the cut (incoming segment)
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Style for a segment's A-roll at local frame f: entering with `fxIn`, leaving with `fxOut`.
export const cutStyle = (f: number, duration: number, fxIn?: CutFx, fxOut?: CutFx, id = "") => {
  const pin = fxIn && f < FX_IN ? 1 - ease(f / FX_IN) : 0; // 1 → 0 just after the cut
  const pout = fxOut && f >= duration - FX_OUT ? Easing.in(Easing.cubic)((f - (duration - FX_OUT) + 1) / FX_OUT) : 0;
  let scale = 1, x = 0, y = 0, blur = 0, hblur = 0, bright = 1;
  if (pin) {
    if (fxIn === "punch") { scale = 1 + 0.2 * pin; blur = 9 * pin; }
    if (fxIn === "whip") { x = 10 * pin; hblur = 70 * pin; scale = 1 + 0.25 * pin; }
    if (fxIn === "flash") { bright = 1 + 0.9 * pin; scale = 1 + 0.05 * pin; }
    // soft cuts (Owner G4 21/12): no blur — zoomcut/blur were rejected 27/11; scale ≥ 1 + 2·shift keeps edges covered
    if (fxIn === "glide") { y = 3 * pin; scale = 1 + 0.07 * pin; bright = 1 + 0.12 * pin; }
    if (fxIn === "sway") { x = 3 * pin; scale = 1 + 0.07 * pin; bright = 1 + 0.12 * pin; }
  }
  if (pout) {
    if (fxOut === "punch") { scale = 1 + 0.14 * pout; blur = 6 * pout; }
    if (fxOut === "whip") { x = -10 * pout; hblur = 70 * pout; scale = 1 + 0.25 * pout; }
    if (fxOut === "flash") { bright = 1 + 0.8 * pout; }
    if (fxOut === "glide") { y = -2 * pout; scale = 1 + 0.05 * pout; bright = 1 + 0.12 * pout; }
    if (fxOut === "sway") { x = -2 * pout; scale = 1 + 0.05 * pout; bright = 1 + 0.12 * pout; }
  }
  const filters = [blur ? `blur(${blur.toFixed(1)}px)` : "", hblur ? `url(#whip-${id})` : "",
    bright !== 1 ? `brightness(${bright.toFixed(2)})` : ""].filter(Boolean).join(" ");
  return { style: { transform: `translate(${x.toFixed(1)}%, ${y.toFixed(1)}%) scale(${scale.toFixed(3)})`, filter: filters || undefined },
    hblur };
};

// Horizontal-only blur for the whip (CSS blur() is round).
export const WhipFilter: React.FC<{ id: string; amount: number }> = ({ id, amount }) =>
  amount ? (
    <svg width="0" height="0" style={{ position: "absolute" }}>
      <filter id={`whip-${id}`} x="-10%" y="0" width="120%" height="100%">
        <feGaussianBlur stdDeviation={`${amount.toFixed(1)} 0`} edgeMode="duplicate" />
      </filter>
    </svg>
  ) : null;

// White light burst over everything but captions, centred on the cut.
export const FlashLayer: React.FC<{ segments: Segment[] }> = ({ segments }) => {
  const f = useCurrentFrame();
  const cut = segments.find((s) => s.transIn === "flash" && f >= s.startFrame - FX_OUT && f < s.startFrame + FX_IN);
  if (!cut) return null;
  const t = f - cut.startFrame;
  const o = t < 0 ? interpolate(t, [-FX_OUT, 0], [0, 0.95], clamp) : interpolate(t, [0, FX_IN], [0.95, 0], { ...clamp, easing: ease });
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: o,
      background: "radial-gradient(ellipse at 50% 42%, #FFFFFF 0%, rgba(255, 250, 235, 0.92) 45%, rgba(255, 236, 200, 0.6) 100%)" }} />
  );
};


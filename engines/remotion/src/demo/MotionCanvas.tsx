import React from "react";
import { AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame } from "remotion";
import { EDOPI, KitStyles } from "../kit/load-kit";
import { Overlays } from "../layers/Overlays";
import type { Overlay } from "../types";

// Review-only demo (Owner 27/11): the B-roll / accent / annotation motions the Owner kept on the shared grid
// canvas, in scenes that suit them. Not part of any episode. Needs public/media (V1) from
// `npm run sync -- --episode cat-mi-han-quoc` and the stills public/demo/H1.png, public/demo/H4.png.
export const MOTION_CANVAS_FRAMES = 465;

// Shared canvas (Owner 27/11): 108px grid, 2px brand green at 10% on #F1F8F4, light dark vignette.
const CanvasBg: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#F1F8F4",
    backgroundImage: "linear-gradient(rgba(27, 133, 86, 0.10) 2px, transparent 2px), linear-gradient(90deg, rgba(27, 133, 86, 0.10) 2px, transparent 2px)",
    backgroundSize: "108px 108px", backgroundPosition: "-1px -1px", boxShadow: "inset 0 0 220px rgba(15, 40, 30, 0.16)" }} />
);

const Rise: React.FC<{ at: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ at, children, style }) => {
  const p = EDOPI.math.atFrame(useCurrentFrame(), at, at + 12);
  return <div style={{ opacity: p, transform: `translateY(${((1 - p) * 30).toFixed(1)}px)`, ...style }}>{children}</div>;
};

const Heading: React.FC<{ at: number; top: number; line1: string; line2: string }> = ({ at, top, line1, line2 }) => (
  <Rise at={at} style={{ position: "absolute", left: 108, right: 108, top, fontWeight: 800, fontSize: 78, lineHeight: 1.08 }}>
    <div style={{ color: "var(--primary-dark)" }}>{line1}</div>
    <div style={{ color: "var(--accent-strong)" }}>{line2}</div>
  </Rise>
);

// Floating layer: white card, soft skin-tone shadow.
const Item: React.FC<{ at: number; title: string; note: string; edge: string }> = ({ at, title, note, edge }) => (
  <Rise at={at} style={{ background: "#FFFFFF", borderLeft: `10px solid ${edge}`, borderRadius: 24, padding: "28px 36px",
    boxShadow: "0 18px 44px rgba(160, 105, 75, 0.22)", marginBottom: 32 }}>
    <div style={{ fontSize: 50, fontWeight: 800, color: "var(--primary-dark)" }}>{title}</div>
    <div style={{ fontSize: 40, fontWeight: 700, color: edge, marginTop: 6 }}>{note}</div>
  </Rise>
);

const ov = (o: Partial<Overlay> & { id: string; type: Overlay["type"]; durationFrames: number }): Overlay => ({ startFrame: 0, ...o });
const Still: React.FC<{ src: string }> = ({ src }) => (
  <Img src={staticFile(src)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
);

export const MotionCanvas: React.FC = () => (
  <AbsoluteFill style={{ fontFamily: "Barlow, sans-serif" }}>
    <KitStyles />
    <CanvasBg />
    {/* 1. split: footage band on top, the explained points below */}
    <Sequence from={0} durationInFrames={90} name="split">
      <Heading at={10} top={900} line1="Từ lúc mổ" line2="đến lúc sửa" />
      <div style={{ position: "absolute", left: 108, right: 108, top: 1130 }}>
        <Item at={24} title="Khoảng 1 tháng sau" note="Sưng nhiều" edge="var(--accent-strong)" />
        <Item at={40} title="Khoảng 6 tháng" note="Mốc chờ để sửa lại" edge="var(--primary)" />
      </div>
      <Overlays overlays={[ov({ id: "split", type: "broll", src: "media/V1.mp4", startFrom: 2979, enter: "split", durationFrames: 90 })]} />
    </Sequence>
    {/* 2. text accents on the canvas */}
    <Sequence from={90} durationInFrames={75} name="marker">
      <Overlays overlays={[ov({ id: "m", type: "text", theme: "canvas", motion: "marker", lead: "Trước mổ", text: "Chỉ *sụp mí*", durationFrames: 75 })]} />
    </Sequence>
    <Sequence from={165} durationInFrames={75} name="underline">
      <Overlays overlays={[ov({ id: "u", type: "text", theme: "canvas", motion: "underline", lead: "Sau mổ", text: "Mắt *bụp*", durationFrames: 75 })]} />
    </Sequence>
    <Sequence from={240} durationInFrames={75} name="stack">
      <Overlays overlays={[ov({ id: "s", type: "text", theme: "canvas", motion: "stack", lead: "Sau mổ", text: "Mắt *bụp*", durationFrames: 75 })]} />
    </Sequence>
    {/* 3. annotations on the approved illustrations */}
    <Sequence from={315} durationInFrames={75} name="circle">
      <Still src="demo/H1.png" />
      <Overlays overlays={[ov({ id: "c", type: "annotation", shape: "circle", box: [19, 35.5, 62, 15], durationFrames: 75 })]} />
    </Sequence>
    <Sequence from={390} durationInFrames={75} name="arrow">
      <Still src="demo/H4.png" />
      <Overlays overlays={[ov({ id: "a", type: "annotation", shape: "arrow", path: [82, 82, 62, 68], durationFrames: 75 })]} />
    </Sequence>
  </AbsoluteFill>
);

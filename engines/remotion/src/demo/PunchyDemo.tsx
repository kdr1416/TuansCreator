import React from "react";
import { AbsoluteFill, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import { KitStyles } from "../kit/load-kit";
import {
  AlertLayer, BlurFill, MontserratFont, BurstAccent, FloatProduct, FrameFx, fxFilter, PopAccent, SparkleAccent, SpamAccent, SpeedLines,
} from "../layers/Punchy";

// Review-only demo of the footage-edit-punchy candidate effects (brand/styles/footage-edit-punchy.md).
// Not part of any episode. Needs public/demo/V1.mp4 (an approved V1, copied by hand).
// Sample words are placeholders, not claims.
const V1 = "demo/V1.mp4";
const SCENE = 45;

type Scene = { key: string; label: string; from: number; fx?: FrameFx; body: (dur: number) => React.ReactNode; dur?: number };
const SCENES: Scene[] = [
  { key: "mono", label: "fx: mono · trắng đen theo câu", from: 300, fx: "mono", dur: 60, body: (d) => <PopAccent text="*Biến chứng*" dur={d} /> },
  { key: "invert", label: "fx: invert · âm bản nháy 2 lần", from: 700, fx: "invert", body: (d) => <PopAccent text="*Không* cắt quá nhiều" dur={d} /> },
  { key: "alert", label: "fx: alert · viền đỏ + ⚠", from: 1100, fx: "alert", body: (d) => <><AlertLayer dur={d} /><PopAccent text="Phải *cẩn thận*" dur={d} warn /></> },
  { key: "speedlines", label: "fx: speedlines · tia tốc độ theo chữ nhấn", from: 1500, fx: "speedlines", body: (d) => <><SpeedLines dur={d} /><PopAccent text="*Sai* hoàn toàn" dur={d} /></> },
  { key: "mark", label: "mark: x / check", from: 1900, dur: 60, body: () => (
    <>
      <Sequence durationInFrames={30}><PopAccent text="Chườm nóng" dur={30} mark="x" /></Sequence>
      <Sequence from={30} durationInFrames={30}><PopAccent text="Chườm lạnh" dur={30} mark="check" /></Sequence>
    </>
  ) },
  { key: "sparkle", label: "motion: sparkle · tên sản phẩm", from: 2300, body: (d) => <SparkleAccent text="Tên sản phẩm" dur={d} /> },
  { key: "burst", label: "motion: burst · con số then chốt", from: 2700, body: (d) => <BurstAccent text="6 tháng" dur={d} /> },
  { key: "spam", label: "motion: spam · lặp chữ phủ khung", from: 3000, body: (d) => <SpamAccent text="Sưng" dur={d} /> },
  { key: "float", label: "enter: float · ảnh sản phẩm tách nền", from: 3300, body: (d) => <FloatProduct dur={d} label="ẢNH SẢN PHẨM THẬT (giữ chỗ)" /> },
  { key: "blur", label: "fill: blur · B-roll ngang nền mờ", from: 3500, body: () => <BlurFill src={V1} startFrom={600} /> },
];
const starts = SCENES.reduce<number[]>((a, s, i) => [...a, i ? a[i - 1] + (SCENES[i - 1].dur ?? SCENE) : 0], []);
export const PUNCHY_DEMO_FRAMES = starts[starts.length - 1] + (SCENES[SCENES.length - 1].dur ?? SCENE);
export const PUNCHY_DEMO_STARTS = Object.fromEntries(SCENES.map((s, i) => [s.key, starts[i]]));

const Footage: React.FC<{ from: number; fx?: FrameFx; dur: number }> = ({ from, fx, dur }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ filter: fx ? fxFilter(fx, f, dur) : undefined }}>
      <OffthreadVideo src={staticFile(V1)} startFrom={from} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};

const Tag: React.FC<{ n: number; label: string }> = ({ n, label }) => (
  <div style={{ position: "absolute", left: 40, bottom: 60, padding: "10px 22px", borderRadius: 14, background: "rgba(0, 0, 0, 0.7)",
    color: "#FFFFFF", fontSize: 34, fontWeight: 700 }}>{n}/10 · {label}</div>
);

export const PunchyDemo: React.FC = () => (
  <AbsoluteFill style={{ fontFamily: "Barlow, sans-serif", backgroundColor: "#000" }}>
    <KitStyles />
    <MontserratFont />
    {SCENES.map((s, i) => {
      const dur = s.dur ?? SCENE;
      return (
        <Sequence key={s.key} from={starts[i]} durationInFrames={dur} name={s.key}>
          <Footage from={s.from} fx={s.fx} dur={dur} />
          {s.body(dur)}
          <Tag n={i + 1} label={s.label} />
        </Sequence>
      );
    })}
  </AbsoluteFill>
);

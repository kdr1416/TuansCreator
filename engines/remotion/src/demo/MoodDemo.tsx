import React from "react";
import { AbsoluteFill, Audio, Sequence, useCurrentFrame } from "remotion";
import { KitStyles } from "../kit/load-kit";
import { AlertLayer, MontserratFont, PunchyLine, SpeedLines } from "../layers/Punchy";
import type { AccentMotion } from "../layers/Punchy";
import {
  CheckBadge, CountUpAccent, FloatingHearts, GlitchRGB, heartbeat, HeartbeatVignette, HighlightAccent, ReviewCard, ReviewStack,
  Shockwave, SoftRing, StarRating, SunRays, SweepShine, WarmGlow,
} from "../layers/Mood";

import sfx_alert_bass from "./sfx/sfx-alert-bass.wav";
import sfx_kick from "./sfx/sfx-kick.wav";
import sfx_reveal from "./sfx/sfx-reveal.wav";
import sfx_reveal_bass from "./sfx/sfx-reveal-bass.wav";
import sfx_shimmer from "./sfx/sfx-shimmer.wav";
import sfx_swoosh_short from "./sfx/sfx-swoosh-short.wav";
import sfx_pop from "./sfx/sfx-pop.wav";
import sfx_chime from "./sfx/sfx-chime.wav";
import sfx_glimmer from "./sfx/sfx-glimmer.wav";

// Review-only demo: hiệu ứng bổ trợ chữ nhấn theo cảm xúc + lời khen khách hàng. Không thuộc tập nào.
// Nền là hình giả lập footage (không có video thật), câu chữ là mẫu — không phải dữ kiện.
const SFX_FILES: Record<string, string> = { "alert-bass": sfx_alert_bass, "kick": sfx_kick, "reveal": sfx_reveal, "reveal-bass": sfx_reveal_bass, "shimmer": sfx_shimmer, "swoosh-short": sfx_swoosh_short, "pop": sfx_pop, "chime": sfx_chime, "glimmer": sfx_glimmer };
const SCENE = 60;

type Sfx = [file: string, at: number, volume: number];
type Scene = { key: string; sfx: Sfx[]; group: string; label: string; still: number; dur?: number; shake?: boolean; beat?: boolean;
  body: (d: number) => React.ReactNode };

const T = (text: string, motion: AccentMotion, d: number, extra: Partial<React.ComponentProps<typeof PunchyLine>> = {}) =>
  <PunchyLine motion={motion} text={text} dur={d} {...extra} />;

const SCENES: Scene[] = [
  { key: "shock", sfx: [["alert-bass",4,0.6]], group: "Cảm xúc", label: "Sốc, cảnh báo · stamp + glitch RGB + shake + alert", still: 9, shake: true,
    body: (d) => <><AlertLayer dur={d} /><GlitchRGB dur={d} at={4} />{T("*Nguy cơ* hoại tử", "stamp", d)}</> },
  { key: "decisive", sfx: [["kick",5,0.6]], group: "Cảm xúc", label: "Dứt khoát · drop + sóng xung kích", still: 11,
    body: (d) => <><Shockwave dur={d} at={5} />{T("Phải *phẫu thuật*", "drop", d)}</> },
  { key: "gentle", sfx: [["reveal",8,0.35]], group: "Cảm xúc", label: "Đồng cảm · reveal + ánh sáng ấm + bụi bay", still: 30,
    body: (d) => <><WarmGlow dur={d} />{T("Không cần *lo lắng*", "reveal", d)}</> },
  { key: "hope", sfx: [["glimmer",4,0.4]], group: "Cảm xúc", label: "Hy vọng · pop + tia nắng + lấp lánh", still: 32,
    body: (d) => <><SunRays dur={d} />{T("Mắt *sáng* tự nhiên", "pop", d)}</> },
  { key: "number", sfx: [["reveal-bass",3,0.4]], group: "Cảm xúc", label: "Số liệu · burst-style count-up + vòng tiến độ", still: 34,
    body: (d) => <CountUpAccent value={85} label="ca ổn định (mẫu)" dur={d} /> },
  { key: "turn", sfx: [["swoosh-short",2,0.4]], group: "Cảm xúc", label: "Lật ý · snap", still: 7,
    body: (d) => T("Nhưng *không phải* vậy", "snap", d) },
  { key: "highlight", sfx: [["pop",0,0.3]], group: "Cảm xúc", label: "Từ khoá · marker vàng vẽ tay", still: 26,
    body: (d) => <HighlightAccent text="Chỉ cần *một mũi* khâu" dur={d} at={8} /> },
  { key: "fear", sfx: [["kick",6,0.35]], group: "Cảm xúc", label: "Lo lắng · drop + vignette nhịp tim + nền co", still: 6, beat: true,
    body: (d) => <><HeartbeatVignette dur={d} />{T("Sợ *đau*?", "drop", d)}</> },
  { key: "stars", sfx: [["chime",6,0.3]], group: "Lời khen", label: "Khen chung · pop + 5 sao bật lần lượt", still: 34,
    body: (d) => <><StarRating dur={d} at={6} />{T("Rất *hài lòng*", "pop", d)}</> },
  { key: "hearts", sfx: [["shimmer",4,0.3]], group: "Lời khen", label: "Cảm ơn bác sĩ · reveal + tim bay + ánh ấm", still: 30,
    body: (d) => <><WarmGlow dur={d} /><FloatingHearts dur={d} />{T("Cảm ơn *bác sĩ*", "reveal", d)}</> },
  { key: "result", sfx: [["shimmer",8,0.35]], group: "Lời khen", label: "Kết quả đẹp · tia sáng quét + marker highlight", still: 20,
    body: (d) => <><HighlightAccent text="Đẹp *tự nhiên* quá" dur={d} at={8} /><SweepShine dur={d} at={8} /></> },
  { key: "specific", sfx: [["chime",10,0.3]], group: "Lời khen", label: "Khen cụ thể · ✔ xanh + vòng sáng mềm", still: 26,
    body: (d) => <><SoftRing dur={d} at={8} />{T("Hoàn toàn *không đau*", "pop", d, { mark: "check" })}</> },
  { key: "card", sfx: [["pop",0,0.3]], group: "Lời khen", label: "Trích dẫn · thẻ review (ngoặc kép, sao, tên)", still: 28,
    body: (d) => <ReviewCard quote="Bác sĩ nhẹ nhàng, mắt tự nhiên hơn mình nghĩ nhiều." name="Khách A (mẫu)" dur={d} /> },
  { key: "stack", sfx: [["pop",5,0.3],["pop",32,0.3],["pop",59,0.3]], group: "Lời khen", label: "Nhiều lời khen · thẻ xếp chồng trượt vào", still: 80, dur: 110,
    body: (d) => <ReviewStack dur={d} gap={27} items={[
      { quote: "Làm xong ít sưng hơn dự kiến.", name: "Khách A (mẫu)" },
      { quote: "Nhân viên tư vấn rất tận tình.", name: "Khách B (mẫu)" },
      { quote: "Đi làm lại được sau vài ngày.", name: "Khách C (mẫu)" }]} /> },
  { key: "percent", sfx: [["glimmer",3,0.4]], group: "Lời khen", label: "Số liệu hài lòng · count-up 98%", still: 34,
    body: (d) => <><SunRays dur={d} /><CountUpAccent value={98} label="khách hài lòng (mẫu)" dur={d} /></> },
];

const starts = SCENES.reduce<number[]>((a, s, i) => [...a, i ? a[i - 1] + (SCENES[i - 1].dur ?? SCENE) : 0], []);
export const MOOD_DEMO_FRAMES = starts[starts.length - 1] + (SCENES[SCENES.length - 1].dur ?? SCENE);
export const MOOD_DEMO_STILLS = SCENES.map((s, i) => ({ key: s.key, frame: starts[i] + s.still }));

// Hình giả lập footage: nền ấm + bóng người mờ, để thấy hiệu ứng trên nền thật hơn nền đen.
const Backdrop: React.FC<{ scale?: number }> = ({ scale = 1 }) => (
  <AbsoluteFill style={{ transform: `scale(${scale})`, background: "linear-gradient(180deg, #9FB7B2 0%, #C9D2CC 45%, #E9E1D6 100%)" }}>
    <div style={{ position: "absolute", left: 300, top: 760, width: 480, height: 560, borderRadius: "50% 50% 46% 46%", background: "#D8B49B", filter: "blur(10px)" }} />
    <div style={{ position: "absolute", left: 160, top: 1260, width: 760, height: 700, borderRadius: "40% 40% 0 0", background: "#F4F4F2", filter: "blur(8px)" }} />
  </AbsoluteFill>
);

const Shaker: React.FC<{ on?: boolean; children: React.ReactNode }> = ({ on, children }) => {
  const f = useCurrentFrame();
  const k = on && f >= 4 && f < 14 ? (1 - (f - 4) / 10) * 22 : 0;
  return <AbsoluteFill style={{ transform: `translate(${(Math.sin(f * 3.1) * k).toFixed(1)}px, ${(Math.cos(f * 4.3) * k * 0.6).toFixed(1)}px)` }}>{children}</AbsoluteFill>;
};
const Beating: React.FC<{ on?: boolean; children: React.ReactNode }> = ({ on, children }) => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{ transform: `scale(${1 + (on ? heartbeat(f) * 0.018 : 0)})` }}>{children}</AbsoluteFill>;
};

const Tag: React.FC<{ n: number; total: number; group: string; label: string }> = ({ n, total, group, label }) => (
  <div style={{ position: "absolute", left: 40, right: 40, bottom: 60, padding: "10px 22px", borderRadius: 14, background: "rgba(0, 0, 0, 0.72)",
    color: "#FFFFFF", fontSize: 32, fontWeight: 700, fontFamily: "Barlow, sans-serif" }}>{n}/{total} · [{group}] {label}</div>
);

export const MoodDemo: React.FC = () => (
  <AbsoluteFill style={{ fontFamily: "Barlow, sans-serif", backgroundColor: "#000" }}>
    <KitStyles />
    <MontserratFont />
    {SCENES.map((s, i) => {
      const dur = s.dur ?? SCENE;
      return (
        <Sequence key={s.key} from={starts[i]} durationInFrames={dur} name={s.key}>
          <Shaker on={s.shake}><Beating on={s.beat}>
            <Backdrop />
            {s.body(dur)}
          </Beating></Shaker>
          {s.sfx.map(([file, at, volume], k) => (
            <Sequence key={k} from={at} layout="none"><Audio src={SFX_FILES[file]} volume={volume} /></Sequence>
          ))}
          <Tag n={i + 1} total={SCENES.length} group={s.group} label={s.label} />
        </Sequence>
      );
    })}
  </AbsoluteFill>
);

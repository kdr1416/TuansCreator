import React from "react";
import { AbsoluteFill, Easing, interpolate, Sequence, useCurrentFrame } from "remotion";
import type { Overlay } from "../types";
import { FONT, Mark, popScale, TopThird, TYPE } from "./Punchy";

// Mood + testimonial companion effects for accent text (đề xuất, chờ Owner duyệt; chưa nối vào edit.json).
// Mỗi layer vẽ trong Sequence riêng: frame cục bộ 0 = lúc chữ nhấn bắt đầu. `at` = khung chữ chạm.
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const easeOut = Easing.bezier(0.22, 1, 0.36, 1);
const GREEN = "#1B8556";
const RED = "#D7261E";
const GOLD = "#FFC21A";
const CX = 540;
const CY = 430; // tâm vùng chữ nhấn (top third)
const rnd = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const fade = (f: number, dur: number, n = 5) => interpolate(f, [dur - n, dur], [1, 0], clamp);
const fill: React.CSSProperties = { position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none" };
const SPARK = "M0,-1 Q0.14,-0.14 1,0 Q0.14,0.14 0,1 Q-0.14,0.14 -1,0 Q-0.14,-0.14 0,-1Z";
const HEART = "M0,0.95 C-1.7,-0.25 -0.8,-1.15 0,-0.4 C0.8,-1.15 1.7,-0.25 0,0.95Z";

// ============ NHÓM CẢM XÚC ============

// Sốc / cảnh báo: lát màu đỏ-lam lệch ngang 5 khung khi chữ chạm (RGB-split). Đi cùng fx shake + alert.
export const GlitchRGB: React.FC<{ dur: number; at?: number }> = ({ dur, at = 4 }) => {
  const f = useCurrentFrame();
  const t = f - at;
  if (t < 0 || t > 6) return null;
  const slices = Array.from({ length: 7 }, (_, i) => {
    const k = i + f * 7;
    const top = rnd(k) * 1700, h = 30 + rnd(k + 1) * 110, dx = (rnd(k + 2) - 0.5) * 90;
    const red = i % 2 === 0;
    return <div key={i} style={{ position: "absolute", left: dx, right: -dx, top, height: h, mixBlendMode: "screen",
      background: red ? "rgba(255, 30, 70, 0.38)" : "rgba(0, 225, 255, 0.34)" }} />;
  });
  return <AbsoluteFill style={{ pointerEvents: "none", opacity: fade(f, dur) * (1 - t / 8) }}>{slices}</AbsoluteFill>;
};

// Dứt khoát: sóng xung kích 3 vòng lan từ chân chữ.
export const Shockwave: React.FC<{ dur: number; at?: number }> = ({ dur, at = 5 }) => {
  const f = useCurrentFrame();
  const t = f - at;
  return (
    <svg viewBox="0 0 1080 1920" style={{ ...fill, opacity: fade(f, dur) }}>
      {[0, 3, 6].map((d, i) => {
        const p = interpolate(t - d, [0, 16], [0, 1], { ...clamp, easing: easeOut });
        if (t - d < 0) return null;
        return <ellipse key={i} cx={CX} cy={CY + 90} rx={60 + p * 760} ry={20 + p * 190} fill="none" stroke={i === 0 ? "#FFFFFF" : GOLD}
          strokeWidth={interpolate(p, [0, 1], [22 - i * 5, 2])} opacity={1 - p} />;
      })}
    </svg>
  );
};

// Nhẹ nhàng, đồng cảm: ánh sáng ấm từ trên + vignette mềm + bụi bay chậm.
export const WarmGlow: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 14], [0, 1], clamp) * fade(f, dur, 8);
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: o }}>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 12%, rgba(255, 196, 110, 0.55), rgba(255, 196, 110, 0) 62%)", mixBlendMode: "screen" }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 50%, rgba(70, 35, 0, 0) 55%, rgba(70, 35, 0, 0.32) 100%)" }} />
      <svg viewBox="0 0 1080 1920" style={fill}>
        {Array.from({ length: 26 }, (_, i) => {
          const x = rnd(i) * 1080 + Math.sin(f / 22 + i) * 24;
          const y = ((rnd(i + 40) * 1920 - f * (0.8 + rnd(i + 9) * 1.2)) % 1920 + 1920) % 1920;
          return <circle key={i} cx={x} cy={y} r={2 + rnd(i + 3) * 4} fill="#FFE8B8" opacity={0.25 + rnd(i + 7) * 0.5} />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

// Hy vọng / kết quả tốt: tia nắng xoay chậm từ góc trên + hạt lấp lánh bay lên.
export const SunRays: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 12], [0, 1], clamp) * fade(f, dur, 8);
  const mask = "radial-gradient(ellipse at 50% 0%, #000 0%, transparent 72%)";
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: o }}>
      <AbsoluteFill style={{ mixBlendMode: "screen", WebkitMaskImage: mask, maskImage: mask,
        background: `repeating-conic-gradient(from ${(f * 0.7 - 20).toFixed(1)}deg at 50% -4%, rgba(255, 236, 170, 0.55) 0deg 7deg, rgba(255, 236, 170, 0) 7deg 18deg)` }} />
      <svg viewBox="0 0 1080 1920" style={fill}>
        {Array.from({ length: 16 }, (_, i) => {
          const life = (f * (0.9 + rnd(i) * 0.8) + rnd(i + 5) * 100) % 100 / 100;
          const x = 80 + rnd(i + 1) * 920, y = 1100 - life * 800;
          const s = 10 + rnd(i + 2) * 22;
          return <path key={i} d={SPARK} transform={`translate(${x.toFixed(0)} ${y.toFixed(0)}) scale(${(s * Math.sin(life * Math.PI)).toFixed(1)})`} fill="#FFF3C4" />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

// Lo lắng / sợ: vignette tối nhịp tim (lub-dub mỗi 28 khung). `heartbeat` còn dùng để co nhẹ nền.
export const heartbeat = (f: number) => {
  const p = f % 28;
  return Math.max(interpolate(p, [0, 3, 7], [0, 1, 0], clamp), 0.7 * interpolate(p, [9, 12, 16], [0, 1, 0], clamp));
};
export const HeartbeatVignette: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 10], [0.35, 1], clamp) * fade(f, dur, 6);
  return <AbsoluteFill style={{ pointerEvents: "none", opacity: o,
    background: `radial-gradient(ellipse at 50% 48%, rgba(0, 0, 0, 0) ${38 - heartbeat(f) * 8}%, rgba(8, 0, 12, ${(0.5 + heartbeat(f) * 0.25).toFixed(2)}) 100%)` }} />;
};

// Nhấn từ khoá: gạch marker vàng quét sau chữ, nghiêng nhẹ như tô tay.
export const HighlightAccent: React.FC<{ text: string; dur: number; at?: number; size?: number }> = ({ text, dur, at = 8, size = 100 }) => {
  const f = useCurrentFrame();
  const p = interpolate(f - at, [0, 10], [0, 1], { ...clamp, easing: easeOut });
  const [a, b, c] = text.split("*");
  const rise = interpolate(f, [0, 8], [40, 0], { ...clamp, easing: easeOut });
  return (
    <TopThird opacity={fade(f, dur, 3)}>
      <div style={{ ...TYPE, fontSize: size, transform: `translateY(${rise}px)`, opacity: interpolate(f, [0, 4], [0, 1], clamp), maxWidth: 940 }}>
        {a}
        <span style={{ position: "relative", display: "inline-block", padding: "0 14px" }}>
          <span style={{ position: "absolute", left: 0, right: 0, top: "18%", bottom: "-2%", background: "rgba(255, 214, 58, 0.92)",
            borderRadius: "8px 18px 10px 16px", transform: `scaleX(${p.toFixed(3)}) skewX(-6deg)`, transformOrigin: "left center", zIndex: 0 }} />
          <span style={{ position: "relative", zIndex: 1 }}>{b}</span>
        </span>
        {c}
      </div>
    </TopThird>
  );
};

// Số liệu: chạy số 0 → value, vòng tiến độ vẽ dần, nhãn dưới. (`green` cho lời khen, đỏ cho cảnh báo.)
export const CountUpAccent: React.FC<{ value: number; suffix?: string; label: string; dur: number; green?: boolean }> =
  ({ value, suffix = "%", label, dur, green = true }) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [3, 30], [0, 1], { ...clamp, easing: easeOut });
  const color = green ? "#1FA35B" : RED;
  const R = 290, C = 2 * Math.PI * R;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: fade(f, dur, 3) }}>
      <svg viewBox="0 0 1080 1920" style={fill}>
        <g transform={`translate(${CX} 700) rotate(-90)`}>
          <circle r={R} fill="rgba(255, 255, 255, 0.18)" stroke="rgba(255, 255, 255, 0.55)" strokeWidth={30} />
          <circle r={R} fill="none" stroke={color} strokeWidth={30} strokeLinecap="round" strokeDasharray={`${(C * (value / 100) * p).toFixed(1)} ${C}`} />
        </g>
      </svg>
      <div style={{ ...TYPE, position: "absolute", left: 0, right: 0, top: 560, textAlign: "center", fontSize: 230,
        transform: `scale(${popScale(f - 2).toFixed(3)})` }}>{Math.round(value * p)}{suffix}</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1030, textAlign: "center", opacity: interpolate(f, [18, 24], [0, 1], clamp) }}>
        <span style={{ fontFamily: FONT, fontWeight: 900, fontSize: 50, color: "#FFFFFF", background: color, padding: "12px 34px",
          borderRadius: 999, textTransform: "uppercase", boxShadow: "0 6px 20px rgba(0, 0, 0, 0.35)" }}>{label}</span>
      </div>
    </AbsoluteFill>
  );
};

// ============ NHÓM LỜI KHEN KHÁCH HÀNG ============

const Star: React.FC<{ size: number; t: number; x: number; y: number }> = ({ size, t, x, y }) => (
  <svg viewBox="-1 -1 2 2" width={size} height={size} style={{ position: "absolute", left: x - size / 2, top: y - size / 2, overflow: "visible",
    opacity: t < 0 ? 0 : 1, transform: `scale(${popScale(t).toFixed(3)}) rotate(${interpolate(t, [0, 8], [-25, 0], clamp).toFixed(1)}deg)`,
    filter: "drop-shadow(0 5px 10px rgba(0, 0, 0, 0.4))" }}>
    <path d="M0,-0.95 L0.28,-0.3 L0.95,-0.25 L0.45,0.2 L0.6,0.9 L0,0.52 L-0.6,0.9 L-0.45,0.2 L-0.95,-0.25 L-0.28,-0.3Z"
      fill={GOLD} stroke="#B8860B" strokeWidth={0.07} strokeLinejoin="round" />
  </svg>
);

// 5 sao vàng bật lần lượt + lấp lánh ở sao cuối, nằm ngay dưới chữ nhấn (chữ 1 dòng: y=450; chữ 2 dòng: y=550).
export const StarRating: React.FC<{ dur: number; y?: number; at?: number; size?: number; stars?: number }> = ({ dur, y = 450, at = 6, size = 100, stars = 5 }) => {
  const f = useCurrentFrame();
  const gap = size * 1.12;
  const x0 = CX - ((stars - 1) * gap) / 2;
  const last = at + (stars - 1) * 4;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: fade(f, dur, 4) }}>
      {Array.from({ length: stars }, (_, i) => <Star key={i} size={size} t={f - at - i * 4} x={x0 + i * gap} y={y} />)}
      <svg viewBox="0 0 1080 1920" style={fill}>
        {Array.from({ length: 8 }, (_, i) => {
          const t = f - last - i * 2;
          const life = interpolate(t, [0, 14], [0, 1], clamp);
          if (t < 0 || life >= 1) return null;
          const a = rnd(i) * Math.PI * 2, r = 70 + life * 120;
          return <path key={i} d={SPARK} fill="#FFF6CC" transform={`translate(${(x0 + (stars - 1) * gap + Math.cos(a) * r * 0.9 - 30).toFixed(0)} ${(y + Math.sin(a) * r).toFixed(0)}) scale(${(18 * Math.sin(life * Math.PI)).toFixed(1)})`} />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

// Cảm ơn bác sĩ: tim hồng bay lên lắc nhẹ.
export const FloatingHearts: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  return (
    <svg viewBox="0 0 1080 1920" style={{ ...fill, opacity: fade(f, dur, 6) }}>
      {Array.from({ length: 14 }, (_, i) => {
        const t = f - i * 2.5;
        if (t < 0) return null;
        const life = t / 46;
        const x = 120 + rnd(i) * 840 + Math.sin(t / 7 + i) * 26;
        const y = 1500 - life * (900 + rnd(i + 3) * 300);
        const s = 26 + rnd(i + 5) * 34;
        const o = interpolate(life, [0, 0.12, 0.8, 1], [0, 1, 0.9, 0], clamp);
        return <path key={i} d={HEART} transform={`translate(${x.toFixed(0)} ${y.toFixed(0)}) scale(${s.toFixed(1)}) rotate(${(Math.sin(t / 9 + i) * 14).toFixed(0)})`}
          fill={i % 3 === 0 ? "#FF4D6D" : "#FF8FA3"} opacity={o} stroke="#FFFFFF" strokeWidth={0.07} />;
      })}
    </svg>
  );
};

// Kết quả đẹp: dải sáng chéo quét qua vùng chữ.
export const SweepShine: React.FC<{ dur: number; at?: number }> = ({ dur, at = 8 }) => {
  const f = useCurrentFrame();
  const x = interpolate(f - at, [0, 20], [-420, 1380], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: fade(f, dur, 3) }}>
      <div style={{ position: "absolute", left: x, top: 200, width: 220, height: 420, transform: "skewX(-20deg)", mixBlendMode: "overlay",
        background: "linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.95), rgba(255,255,255,0))" }} />
    </AbsoluteFill>
  );
};

// Khen cụ thể: quầng xanh mềm nhịp 2 lần quanh chữ + dấu ✔ (Mark có sẵn).
export const SoftRing: React.FC<{ dur: number; at?: number }> = ({ dur, at = 8 }) => {
  const f = useCurrentFrame();
  return (
    <svg viewBox="0 0 1080 1920" style={{ ...fill, opacity: fade(f, dur, 4) }}>
      {[0, 9].map((d, i) => {
        const p = interpolate(f - at - d, [0, 20], [0, 1], { ...clamp, easing: easeOut });
        if (f - at - d < 0) return null;
        return <ellipse key={i} cx={CX} cy={CY + 10} rx={300 + p * 300} ry={120 + p * 120} fill="none" stroke="#2BC27A" strokeWidth={14 * (1 - p) + 1} opacity={0.9 * (1 - p)} />;
      })}
    </svg>
  );
};
export const CheckBadge: React.FC<{ at?: number }> = ({ at = 8 }) => (
  <div style={{ position: "absolute", left: CX - 55, top: CY + 160 }}><Mark kind="check" at={at} size={110} /></div>
);

// Trích dẫn nguyên văn: thẻ review (ngoặc kép lớn, lời, sao, tên khách).
export const ReviewCard: React.FC<{ quote: string; name: string; dur: number; at?: number; y?: number; scale?: number; stars?: number }> =
  ({ quote, name, dur, at = 0, y = 640, scale = 1, stars = 5 }) => {
  const f = useCurrentFrame();
  const t = f - at;
  const sc = popScale(t) * scale;
  return (
    <div style={{ position: "absolute", left: 90, right: 90, top: y, opacity: t < 0 ? 0 : fade(f, dur, 4), transform: `scale(${sc.toFixed(3)})`, transformOrigin: "50% 0",
      background: "#FFFFFF", borderRadius: 38, padding: "30px 44px 34px", boxShadow: "0 18px 50px rgba(0, 0, 0, 0.4)", borderLeft: `14px solid ${GREEN}` }}>
      <div style={{ fontFamily: FONT, fontWeight: 900, fontSize: 150, lineHeight: 0.6, height: 70, color: GREEN, opacity: 0.9 }}>“</div>
      <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 48, lineHeight: 1.22, color: "#1A1A1A" }}>{quote}</div>
      <div style={{ display: "flex", alignItems: "center", gap: 16, marginTop: 22 }}>
        <span style={{ color: GOLD, fontSize: 46, letterSpacing: 4, textShadow: "0 2px 0 #B8860B" }}>{"★".repeat(stars)}</span>
        <span style={{ fontFamily: FONT, fontWeight: 800, fontSize: 34, color: GREEN }}>— {name}</span>
      </div>
    </div>
  );
};

// Nhiều lời khen liên tiếp: thẻ trượt vào lần lượt từ phải, thẻ cũ lùi nhỏ dần.
export const ReviewStack: React.FC<{ items: { quote: string; name: string }[]; dur: number; gap?: number }> = ({ items, dur, gap = 16 }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: fade(f, dur, 4) }}>
      {items.map((it, i) => {
        const t = f - i * gap;
        const x = interpolate(t, [0, 8], [900, 0], { ...clamp, easing: easeOut });
        const rot = interpolate(t, [0, 8], [8, (i - 1) * -1.5], clamp);
        return t < 0 ? null : (
          <div key={i} style={{ position: "absolute", inset: 0, transform: `translateX(${x}px) rotate(${rot.toFixed(1)}deg)` }}>
            <ReviewCard quote={it.quote} name={it.name} dur={9999} y={470 + i * 330} scale={0.78} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// ============ NỐI VÀO TẬP (edit.json type "fx") ============
// Lớp vẽ trên footage (không đổi footage): glitch, shockwave, warmglow, sunrays, heartbeat (vignette), shine, softring, hearts, stars.
// Đổi footage: heartbeat (co nhẹ theo nhịp tim).
export const MOOD_LAYER_FX = ["glitch", "shockwave", "warmglow", "sunrays", "heartbeat", "shine", "softring", "hearts", "stars"];

const LAYER: Record<string, (o: Overlay) => React.ReactNode> = {
  glitch: (o) => <GlitchRGB dur={o.durationFrames} />,
  shockwave: (o) => <Shockwave dur={o.durationFrames} />,
  warmglow: (o) => <WarmGlow dur={o.durationFrames} />,
  sunrays: (o) => <SunRays dur={o.durationFrames} />,
  heartbeat: (o) => <HeartbeatVignette dur={o.durationFrames} />,
  shine: (o) => <SweepShine dur={o.durationFrames} />,
  softring: (o) => <SoftRing dur={o.durationFrames} />,
  hearts: (o) => <FloatingHearts dur={o.durationFrames} />,
  stars: (o) => <StarRating dur={o.durationFrames} y={o.top} />, // `top` = y (px) of the stars; default 450 sits under a 1-line accent
};

export const MoodFx: React.FC<{ overlays: Overlay[] }> = ({ overlays }) => (
  <>
    {overlays.filter((o) => o.type === "fx" && o.fx && LAYER[o.fx]).map((o) => (
      <Sequence key={o.id} from={o.startFrame} durationInFrames={Math.max(1, o.durationFrames)} name={o.id}>{LAYER[o.fx!](o)}</Sequence>
    ))}
  </>
);

export const moodTransform = (overlays: Overlay[], f: number): string | undefined => {
  const on = overlays.find((o) => o.type === "fx" && o.fx === "heartbeat" && f >= o.startFrame && f < o.startFrame + o.durationFrames);
  return on ? `scale(${(1 + 0.018 * heartbeat(f - on.startFrame)).toFixed(4)})` : undefined;
};

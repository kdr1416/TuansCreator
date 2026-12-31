import React, { useEffect, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { EDOPI, KitStyles } from "./kit/load-kit";
import { ARoll } from "./layers/ARoll";
import { Overlays } from "./layers/Overlays";
import { Sfx } from "./layers/Sfx";
import { MoodFx, moodTransform } from "./layers/Mood";
import { footageFilter, footageTransform, MontserratFont, PunchyFx, RED } from "./layers/Punchy";
import { FlashLayer } from "./layers/Transitions";
import { cineFilter, cineTransform, CineTop } from "./layers/Cine";
import { footFxFilter, footFxTransform, FootFxDefs, FootFxTop } from "./layers/FootFx";
import type { Caption, CaptionFont, CaptionStyle, EpisodeProps, Overlay } from "./types";

// Footage-edit captions (candidate, Owner 27/11): no bar, Bebas Neue Pro Bold, green words with a white
// outline; *starred* words in the hand-written cards turn red. Same box and data attributes as the Kit
// caption bar (bottom zone, max 2 lines); the explainer keeps the Kit block unchanged.
// brand/settings.json caption.font can pick another font: FACE and WEIGHT then resolve to it (also in Anim.tsx labels).
const BEBAS: CaptionFont = { family: "Bebas Neue Pro Bold", file: "brand/fonts/bebas_neue/BebasNeuePro-Bold.otf" };
const FACE = `var(--caption-face, "${BEBAS.family}")`, WEIGHT = "var(--caption-weight, 400)";
const faceName = (font: CaptionFont) => (font === BEBAS ? font.family : `Caption ${font.family}`); // apart from the Kit's own faces
const fontVars = (font?: CaptionFont) => (font
  ? { "--caption-face": `"${faceName(font)}"`, "--caption-weight": font.weight ?? 400, "--caption-wide": font.wide ?? 1 } : {}) as React.CSSProperties;

// White outline drawn as rings of hard shadows (reliable on HTML text in Chromium), plus a soft drop.
const ring = (r: number, n: number) =>
  Array.from({ length: n }, (_, i) => {
    const a = (2 * Math.PI * i) / n;
    return `${(r * Math.cos(a)).toFixed(1)}px ${(r * Math.sin(a)).toFixed(1)}px 0 #FFFFFF`;
  }).join(", ");
const OUTLINE = `${ring(5, 20)}, ${ring(3, 12)}, 0 7px 16px rgba(0, 0, 0, 0.35)`;

const useFont = (font: CaptionFont) => {
  const [handle] = useState(() => delayRender(`font ${font.family}`));
  useEffect(() => {
    const face = new FontFace(faceName(font), `url("${staticFile(font.file)}")`, font.weight ? { weight: "100 900" } : {});
    face.load().then((f) => { document.fonts.add(f); continueRender(handle); });
  }, [handle]);
};

// Opt-in captionStyle (edit.json): bigger size and a stronger soft shadow; above the head (bottom zone under a
// B-roll); yield to text accents (whole frames, so a card never shares the screen with one); no red under an accent.
const SHADOW_SOFT = `${ring(5, 20)}, ${ring(3, 12)}, 0 6px 18px rgba(0, 0, 0, 0.55)`;
// Patient lines (BN: prefix in captions): same visual style as the doctor, in separate cards only.
// Owner 08/12/2026: remove white/amber patient style; `speaker` kept as a split marker only.
const ICON_W = 240; // caption-anchored icon (Owner 07/12/2026: right above the caption, a bit larger than the 180px corner icon)
const YIELD_MIN = 15; // frames: a card with less uncovered time than this is not shown at all
const SETTLE = 8; // frames
const Captions: React.FC<{ captions: Caption[]; overlays: Overlay[]; cs?: CaptionStyle; font?: CaptionFont; low?: boolean }> = ({ captions, overlays, cs = {}, font = BEBAS, low: alwaysLow }) => {
  useFont(font);
  const f = useCurrentFrame();
  const active = captions.find((c) => f >= c.startFrame && f <= c.endFrame);
  if (!active) return null;
  const on = (t: Overlay["type"], at = f) =>
    overlays.some((o) => o.type === t && at >= o.startFrame && at < o.startFrame + o.durationFrames);
  if (cs.yieldTo) {
    const busy = (at: number) => on("text", at);
    if (busy(f)) return null;
    let free = 0;
    for (let k = active.startFrame; k <= active.endFrame; k++) free += busy(k) ? 0 : 1;
    if (free < YIELD_MIN) return null;
  }
  const calm = cs.calmUnderAccent && on("text");
  const g = Math.max(f, Math.min(active.startFrame + SETTLE, active.endFrame)); // a card that starts just before a cut takes the place it will keep
  const low = alwaysLow || overlays.some((o) => ((o.type === "broll" && !o.box) || (o.type === "anim" && (o.scene === "breast" || o.scene === "implant") && !o.box)) && g >= o.startFrame && g < o.startFrame + o.durationFrames) || (cs.dodge && on("text")); // dodge: under a text accent the card drops to the bottom zone
  const icons = overlays.filter((o) => o.type === "icon" && o.anchor === "caption" && o.src && f >= o.startFrame && f < o.startFrame + o.durationFrames);
  return (
    <div className="edopi-caption-bar fe-caption" data-active-claim-id={active.claimId}
      data-active-voice-cue-id={active.voiceCueId}
      data-speaker={active.speaker ?? "doctor"}
      style={{ left: "50%", right: "auto", transform: "translateX(-50%)", width: "max-content", maxWidth: 960,
        minHeight: 0, padding: "0 12px", borderRadius: 0, background: "none", boxShadow: "none",
        ...(cs.top && !low ? { bottom: `calc(var(--canvas-height) - ${active.top ?? cs.top}px)` } : {}),
        fontFamily: `${FACE}, sans-serif`, fontWeight: WEIGHT, fontSize: cs.size ?? 72, lineHeight: 1.04,
        letterSpacing: "0.035em", wordSpacing: "0.08em", color: "var(--primary)",
        textShadow: cs.shadow ? SHADOW_SOFT : OUTLINE }}>
      {icons.map((o) => {
        // shows and leaves with its card (Owner 09/12/2026): entrance only, as long as the card allows, no exit
        const k = f - o.startFrame, p = EDOPI.math.atFrame(k, 0, Math.min(8, Math.floor(o.durationFrames / 3)));
        return <Img key={o.id} src={staticFile(o.src!)} style={{ position: "absolute", left: "50%", bottom: "100%", width: ICON_W, marginBottom: 8,
          opacity: p, transform: `translateX(-50%) scale(${0.7 + 0.3 * p})`, transformOrigin: "50% 100%" }} />;
      })}
      <div className="edopi-caption-text" style={{ textWrap: "balance" } as React.CSSProperties}>
        {active.spans
          ? active.spans.map(([t, hot], i) => <span key={i} style={hot && !calm ? { color: RED } : undefined}>{t}</span>)
          : active.text}
      </div>
    </div>
  );
};

// Landscape episodes (approved frame override, e.g. 16:9): the Kit's safe zones are sized for 9:16 with
// platform UI at the bottom; a landscape frame has none, so captions sit 56px off the bottom edge.
// Portrait renders get no extra variables and keep the Kit tokens exactly.
const LANDSCAPE_VARS = {
  "--canvas-width": "1920px", "--canvas-height": "1080px", "--safe-top": "96px", "--safe-bottom": "200px",
  "--safe-left": "108px", "--safe-right": "108px", "--caption-bottom": "56px", "--caption-min-h": "0px",
} as React.CSSProperties;

// Layer order: footage → B-roll / accents → cut flash (opt-in) → captions; sound effects (opt-in).
// Punchy style: footage (mono/invert filter, punchzoom/shake move) → alert/speedlines → B-roll / accents → flash → captions.
// Frame effects never run over B-roll (lint FX_IN_BROLL, Owner 03/12/2026); captions stay at the bottom.
export const Episode: React.FC<EpisodeProps> = ({ segments, overlays, captions, grade, sfx, style, captionStyle, captionFont, aroll, cine }) => {
  const audioOnly = aroll === "audio";
  const { width, height } = useVideoConfig();
  const f = useCurrentFrame();
  const punchy = style === "footage-edit-punchy";
  return (
  <AbsoluteFill style={{ backgroundColor: "#000", fontFamily: "Barlow, sans-serif", ...fontVars(captionFont), ...(width > height ? LANDSCAPE_VARS : {}) }}>
    <KitStyles />
    {punchy ? (
      <>
        <MontserratFont />
        <FootFxDefs overlays={overlays} />
        <AbsoluteFill style={{ filter: [footageFilter(overlays, f), footFxFilter(overlays, f), cineFilter(cine, overlays, f)].filter(Boolean).join(" ") || undefined, transform: [footageTransform(overlays, f), moodTransform(overlays, f), footFxTransform(overlays, f), cineTransform(cine, segments, overlays, f)].filter(Boolean).join(" ") || undefined, transformOrigin: "50% 38%" }}>
          <ARoll segments={segments} grade={grade} audioOnly={audioOnly} overlays={overlays} />
        </AbsoluteFill>
        <PunchyFx overlays={overlays} />
        <MoodFx overlays={overlays} />
        <FootFxTop overlays={overlays} />
        <Overlays overlays={overlays} punchy soft={cine?.rack} />
      </>
    ) : (
      <>
        <ARoll segments={segments} grade={grade} audioOnly={audioOnly} />
        <Overlays overlays={overlays} />
      </>
    )}
    <FlashLayer segments={segments} />
    <CineTop cine={cine} segments={segments} />
    <Captions captions={captions} overlays={overlays} cs={captionStyle} font={captionFont} low={audioOnly} />
    <Sfx sfx={sfx} />
  </AbsoluteFill>
  );
};

import React, { useEffect, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { KitStyles } from "./kit/load-kit";
import { ARoll } from "./layers/ARoll";
import { Overlays } from "./layers/Overlays";
import { Sfx } from "./layers/Sfx";
import { FlashLayer } from "./layers/Transitions";
import type { Caption, EpisodeProps } from "./types";

// Footage-edit captions (candidate, Owner 27/11): no bar, Bebas Neue Pro Bold, green words with a white
// outline; *starred* words in the hand-written cards turn red. Same box and data attributes as the Kit
// caption bar (bottom zone, max 2 lines); the explainer keeps the Kit block unchanged.
const FONT = "Bebas Neue Pro Bold";
const FONT_URL = staticFile("brand/fonts/bebas_neue/BebasNeuePro-Bold.otf");
const RED = "#D7261E";

// White outline drawn as rings of hard shadows (reliable on HTML text in Chromium), plus a soft drop.
const ring = (r: number, n: number) =>
  Array.from({ length: n }, (_, i) => {
    const a = (2 * Math.PI * i) / n;
    return `${(r * Math.cos(a)).toFixed(1)}px ${(r * Math.sin(a)).toFixed(1)}px 0 #FFFFFF`;
  }).join(", ");
const OUTLINE = `${ring(5, 20)}, ${ring(3, 12)}, 0 7px 16px rgba(0, 0, 0, 0.35)`;

const useFont = () => {
  const [handle] = useState(() => delayRender(`font ${FONT}`));
  useEffect(() => {
    const face = new FontFace(FONT, `url("${FONT_URL}")`);
    face.load().then((f) => { document.fonts.add(f); continueRender(handle); });
  }, [handle]);
};

const Captions: React.FC<{ captions: Caption[] }> = ({ captions }) => {
  useFont();
  const f = useCurrentFrame();
  const active = captions.find((c) => f >= c.startFrame && f <= c.endFrame);
  if (!active) return null;
  return (
    <div className="edopi-caption-bar fe-caption" data-active-claim-id={active.claimId}
      data-active-voice-cue-id={active.voiceCueId}
      style={{ left: "50%", right: "auto", transform: "translateX(-50%)", width: "max-content", maxWidth: 960,
        minHeight: 0, padding: "0 12px", borderRadius: 0, background: "none", boxShadow: "none",
        fontFamily: `"${FONT}", sans-serif`, fontWeight: 400, fontSize: 72, lineHeight: 1.04,
        letterSpacing: "0.035em", wordSpacing: "0.08em", color: "var(--primary)", textShadow: OUTLINE }}>
      <div className="edopi-caption-text" style={{ textWrap: "balance" } as React.CSSProperties}>
        {active.spans
          ? active.spans.map(([t, hot], i) => <span key={i} style={hot ? { color: RED } : undefined}>{t}</span>)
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
export const Episode: React.FC<EpisodeProps> = ({ segments, overlays, captions, grade, sfx }) => {
  const { width, height } = useVideoConfig();
  return (
  <AbsoluteFill style={{ backgroundColor: "#000", fontFamily: "Barlow, sans-serif", ...(width > height ? LANDSCAPE_VARS : {}) }}>
    <KitStyles />
    <ARoll segments={segments} grade={grade} />
    <Overlays overlays={overlays} />
    <FlashLayer segments={segments} />
    <Captions captions={captions} />
    <Sfx sfx={sfx} />
  </AbsoluteFill>
  );
};

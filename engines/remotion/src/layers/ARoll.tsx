import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Shot } from "./FootFx";
import { cutStyle, WhipFilter } from "./Transitions";
import type { CutFx, Grade, Overlay, Segment } from "../types";

// Saturation matrix (Rec.709 luma) with per-channel gains on red/blue, applied in sRGB space.
const gradeMatrix = ({ saturation: s, red, blue }: Grade) => {
  const L = [0.2126, 0.7152, 0.0722];
  const gain = [red, 1, blue];
  const rows = [0, 1, 2].map((i) =>
    [0, 1, 2].map((j) => ((i === j ? L[j] + (1 - L[j]) * s : L[j] * (1 - s)) * gain[i]).toFixed(4)).concat(["0", "0"]).join(" "),
  );
  return rows.concat(["0 0 0 1 0"]).join(" ");
};

// A-roll: each cut plays its source range; source audio is the narration (no separate voice).
// `grade` (edit.json, opt-in) counters a colour cast baked into the footage; absent = untouched pixels.
// Audio-only A-roll (edit.json "aroll": "audio", Owner G2 14/12/2026): same cuts and ramps, no picture; the frame
// is the brand grid canvas and the overlays (anim, B-roll, accents) tell the story.
export const GridCanvas: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#F1F8F4",
    backgroundImage: "linear-gradient(rgba(27, 133, 86, 0.10) 2px, transparent 2px), linear-gradient(90deg, rgba(27, 133, 86, 0.10) 2px, transparent 2px)",
    backgroundSize: "108px 108px", backgroundPosition: "-1px -1px", boxShadow: "inset 0 0 220px rgba(15, 40, 30, 0.16)" }} />
);

const VoiceCut: React.FC<{ seg: Segment }> = ({ seg }) => (
  <Audio src={staticFile(seg.src)} startFrom={seg.sourceStartFrame} endAt={seg.sourceEndFrame}
    volume={(v) => cutFade(v, seg.durationFrames, seg.tailFrames)} />
);

export const ARoll: React.FC<{ segments: Segment[]; grade?: Grade; audioOnly?: boolean; overlays?: Overlay[] }> = ({ segments, grade, audioOnly, overlays = [] }) => audioOnly ? (
  <>
    <GridCanvas />
    {segments.map((seg) => (
      <Sequence key={seg.id} from={seg.startFrame} durationInFrames={seg.durationFrames} name={seg.id}><VoiceCut seg={seg} /></Sequence>
    ))}
  </>
) : (
  <>
    {grade ? (
      <svg width="0" height="0" style={{ position: "absolute" }}>
        <filter id="aroll-grade" colorInterpolationFilters="sRGB">
          {grade.soften ? (  // diffusion: blend a light blur over the picture, skin texture softens (Owner G4 21/12 "da bác hơi xấu")
            <>
              <feGaussianBlur in="SourceGraphic" stdDeviation={3} result="soft" />
              <feComposite in="SourceGraphic" in2="soft" operator="arithmetic" k1={0} k2={1 - grade.soften} k3={grade.soften} k4={0} />
            </>
          ) : null}
          <feColorMatrix type="matrix" values={gradeMatrix(grade)} />
          {grade.gamma && grade.gamma !== 1 ? (  // < 1 lifts mids and shadows, whites stay (Owner G4 21/12 "kéo sáng")
            <feComponentTransfer>
              {["R", "G", "B"].map((c) => React.createElement(`feFunc${c}`, { key: c, type: "gamma", amplitude: 1, exponent: grade.gamma, offset: 0 }))}
            </feComponentTransfer>
          ) : null}
          {grade.contrast && grade.contrast !== 1 ? (  // S around mid-grey: > 1 adds punch (Owner G4 21/12 "tươi mới, có độ tương phản")
            <feComponentTransfer>
              {["R", "G", "B"].map((c) => React.createElement(`feFunc${c}`, { key: c, type: "linear", slope: grade.contrast, intercept: 0.5 - 0.5 * grade.contrast! }))}
            </feComponentTransfer>
          ) : null}
        </filter>
      </svg>
    ) : null}
    {segments.map((seg, i) => (
      <Sequence key={seg.id} from={seg.startFrame} durationInFrames={seg.durationFrames} name={seg.id}>
        <Cut seg={seg} fxOut={segments[i + 1]?.transIn} grade={!!grade} overlays={overlays} />
      </Sequence>
    ))}
  </>
);

// Owner 08/12/2026: increased ramp — 3 frames in (~100 ms), 8 frames out (~267 ms) for smoother voice decay at cuts.
const ramp = (x: number) => Math.sin((Math.PI / 2) * Math.max(0, Math.min(1, x)));
// `tailFrames` (edit.json, opt-in) shortens the fade-out where the next word follows with no pause, so the last word keeps its tail.
const cutFade = (f: number, d: number, tail = 8) => Math.min(ramp((f + 1) / 4), ramp((d - f) / tail));

// One segment; cut transitions only touch the first/last few frames and only when transIn is set.
const Cut: React.FC<{ seg: Segment; fxOut?: CutFx; grade: boolean; overlays: Overlay[] }> = ({ seg, fxOut, grade, overlays }) => {
  const f = useCurrentFrame();
  const fx = seg.transIn || fxOut ? cutStyle(f, seg.durationFrames, seg.transIn, fxOut, seg.id) : null;
  if (seg.voice) {  // voice-over cut: narrator audio over muted footage (`picture`) or the grid canvas
    const pic = seg.picture;
    return (
      <AbsoluteFill style={grade && pic ? { filter: "url(#aroll-grade)" } : undefined}>
        {pic ? (
          <Shot overlays={overlays} at={seg.startFrame + f} src={staticFile(pic.src)} startFrom={pic.sourceStartFrame} endAt={pic.sourceStartFrame + seg.durationFrames} muted
            style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${pic.zoom})` }} />
        ) : <GridCanvas />}
        <VoiceCut seg={seg} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={grade ? { filter: "url(#aroll-grade)" } : undefined}>
      {fx ? <WhipFilter id={seg.id} amount={fx.hblur} /> : null}
      <AbsoluteFill style={fx ? fx.style : undefined}>
        <Shot overlays={overlays} at={seg.startFrame + f}
          src={staticFile(seg.src)}
          startFrom={seg.sourceStartFrame}
          endAt={seg.sourceEndFrame}
          volume={(v) => cutFade(v, seg.durationFrames, seg.tailFrames)}
          style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${seg.zoom})`, transformOrigin: seg.zoomOrigin }}
        />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

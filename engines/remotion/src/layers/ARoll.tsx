import React from "react";
import { AbsoluteFill, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import { cutStyle, WhipFilter } from "./Transitions";
import type { CutFx, Grade, Segment } from "../types";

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
export const ARoll: React.FC<{ segments: Segment[]; grade?: Grade }> = ({ segments, grade }) => (
  <>
    {grade ? (
      <svg width="0" height="0" style={{ position: "absolute" }}>
        <filter id="aroll-grade" colorInterpolationFilters="sRGB">
          <feColorMatrix type="matrix" values={gradeMatrix(grade)} />
        </filter>
      </svg>
    ) : null}
    {segments.map((seg, i) => (
      <Sequence key={seg.id} from={seg.startFrame} durationInFrames={seg.durationFrames} name={seg.id}>
        <Cut seg={seg} fxOut={segments[i + 1]?.transIn} grade={!!grade} />
      </Sequence>
    ))}
  </>
);

// One segment; cut transitions only touch the first/last few frames and only when transIn is set.
const Cut: React.FC<{ seg: Segment; fxOut?: CutFx; grade: boolean }> = ({ seg, fxOut, grade }) => {
  const f = useCurrentFrame();
  const fx = seg.transIn || fxOut ? cutStyle(f, seg.durationFrames, seg.transIn, fxOut, seg.id) : null;
  return (
    <AbsoluteFill style={grade ? { filter: "url(#aroll-grade)" } : undefined}>
      {fx ? <WhipFilter id={seg.id} amount={fx.hblur} /> : null}
      <AbsoluteFill style={fx ? fx.style : undefined}>
        <OffthreadVideo
          src={staticFile(seg.src)}
          startFrom={seg.sourceStartFrame}
          endAt={seg.sourceEndFrame}
          style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${seg.zoom})` }}
        />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

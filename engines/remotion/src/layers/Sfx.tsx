import React from "react";
import { Audio, Sequence, staticFile } from "remotion";
import type { SfxCue } from "../types";

// Sound effects from edit.json `sfx` (opt-in; none = silent layer). Each cue plays once from its frame,
// trimmed to durationFrames when set. Volume is linear 0–1 under the A-roll voice.
export const Sfx: React.FC<{ sfx?: SfxCue[] }> = ({ sfx }) => (
  <>
    {(sfx ?? []).map((s) => (
      <Sequence key={s.id} from={s.startFrame} durationInFrames={s.durationFrames} layout="none">
        <Audio src={staticFile(s.src)} volume={s.volume} startFrom={s.startFrom} />
      </Sequence>
    ))}
  </>
);

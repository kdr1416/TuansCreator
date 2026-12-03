// Shape of episodes/<id>/build/props.json, written by tools/build_edit.py.
export type Segment = {
  id: string;
  clip: string;
  src: string; // public path, e.g. media/V1.mp4
  startFrame: number;
  durationFrames: number;
  sourceStartFrame: number;
  sourceEndFrame: number;
  zoom: number;
  transIn?: CutFx; // opt-in transition at the cut into this segment (Transitions.tsx)
};

export type CutFx = "punch" | "whip" | "flash";

export type Overlay = {
  id: string;
  type: "text" | "icon" | "lower-third" | "broll" | "annotation";
  startFrame: number;
  durationFrames: number;
  text?: string;
  note?: string; // text accent: small attribution line (edit.json)
  lead?: string; // text accent: small first tier above the big line
  variant?: "number"; // text accent: first word is a very large figure
  src?: string;
  zoom?: number;
  tone?: number; // B-roll: opt-in brightness 0.5–1 (edit.json)
  fadeIn?: boolean; // B-roll: dissolve in from the footage (opt-in, edit.json)
  fadeOut?: boolean;
  enter?: "iris" | "push" | "pop" | "split"; // B-roll: opt-in entrance (default: cut / fadeIn)
  motion?: "slam" | "pop" | "mask" | "marker" | "underline" | "stack"; // text accent: opt-in entrance
  theme?: "canvas"; // text accent on the light grid canvas: dark green words, no scrim, centred
  startFrom?: number; // B-roll video: frames skipped at the head of the source
  shape?: "circle" | "arrow"; // annotation: self-drawn ring or arrow on the footage
  box?: number[]; // annotation circle: [x, y, w, h] in % of the frame
  path?: number[]; // annotation arrow: [x1, y1, x2, y2] in % (tail → head)
};

export type Caption = {
  text: string;
  startFrame: number;
  endFrame: number;
  claimId: string;
  voiceCueId: string;
  spans?: [string, boolean][]; // footage-edit: hand-written card, [text, red?] (edit.json *stars*)
};

export type EpisodeProps = {
  episodeId: string;
  revision: string | null;
  fps: number;
  width: number;
  height: number;
  durationInFrames: number;
  segments: Segment[];
  overlays: Overlay[];
  captions: Caption[];
  media: Record<string, string>;
  grade?: Grade; // opt-in A-roll counter-grade from edit.json
  sfx?: SfxCue[]; // opt-in sound effects from edit.json (layers/Sfx.tsx)
};

export type SfxCue = {
  id: string;
  src: string;
  startFrame: number; // output frame where the file starts playing
  startFrom?: number; // frames skipped at the head of the file
  durationFrames?: number; // trim length
  volume: number; // linear 0–1
};

export type Grade = { saturation: number; red: number; blue: number };

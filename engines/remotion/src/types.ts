// Shape of episodes/<id>/build/props.json, written by tools/build_edit.py.
import type { EyeParams } from "./anim/eye";
import type { BreastParams } from "./anim/breast";
import type { ImplantParams } from "./anim/implant";
import type { PectusParams, TorsoParams } from "./anim/chest";
export type Segment = {
  id: string;
  clip: string;
  src: string; // public path, e.g. media/V1.mp4
  startFrame: number;
  durationFrames: number;
  sourceStartFrame: number;
  sourceEndFrame: number;
  zoom: number;
  zoomOrigin?: string; // CSS transform-origin of the zoom (default centre), e.g. "0% 40%" to crop the right edge out
  transIn?: CutFx; // opt-in transition at the cut into this segment (Transitions.tsx)
  tailFrames?: number; // voice fade-out length at the cut, 1–8 frames (default 8)
  voice?: boolean; // src is an audio clip (voice-over); picture = `picture` muted footage, else the grid canvas
  picture?: { src: string; sourceStartFrame: number; zoom: number };
};

export type Cine = { rack?: boolean; drift?: boolean; grain?: boolean; leak?: string[] };

export type CutFx = "punch" | "whip" | "flash" | "glide" | "sway";

export type Overlay = {
  id: string;
  type: "text" | "icon" | "lower-third" | "broll" | "annotation" | "fx" | "review" | "anim";
  startFrame: number;
  durationFrames: number;
  text?: string;
  note?: string; // text accent: small attribution line (edit.json)
  lead?: string; // text accent: small first tier above the big line
  beats?: number[]; // `say` accent: frame (from the overlay start) each plain / *red* run enters (plan_edit.py)
  wordAt?: number[]; // motions stone/warp/press/swell: frame (from the overlay start) each word lands (plan_edit.py)
  leadAt?: number; // `say` accent: frame the lead enters
  hotAt?: number; // punchy text accent: frame (from the overlay start) where the *red* part enters on its own line with `motion`
  top?: number; // text accent: y (px) of the block top instead of 260, to clear a head or a label (edit.json "top")
  list?: boolean; // punchy text accent: checklist, one row per "\n" line with a flat check (E15 option B)
  oneLine?: boolean; // punchy text accent: shrink to one line instead of wrapping onto a second
  split?: "word"; // punchy text accent: opt-in word-by-word entrance (default: the whole phrase at once)
  variant?: "number"; // text accent: first word is a very large figure
  src?: string;
  anchor?: "caption"; // icon: sits centred just above the active caption (drawn by Captions), larger
  zoom?: number;
  tone?: number; // B-roll: opt-in brightness 0.5–1 (edit.json)
  fadeIn?: boolean; // B-roll: dissolve in from the footage (opt-in, edit.json)
  fadeOut?: boolean;
  enter?: "iris" | "push" | "pop" | "split" | "float"; // B-roll: opt-in entrance (default: cut / fadeIn); float = punchy style
  motion?: "slam" | "pop" | "mask" | "marker" | "underline" | "stack" | "sparkle" | "burst" | "spam" | "drop" | "reveal" | "stamp" | "snap" | "highlight" | "countup" | "stone" | "warp" | "press" | "swell"; // text accent; from sparkle on = punchy
  fx?: "mono" | "invert" | "alert" | "speedlines" | "punchzoom" | "shake" | "glitch" | "shockwave" | "warmglow" | "sunrays" | "heartbeat" | "shine" | "softring" | "hearts" | "stars" | "chroma" | "cinebars" | "dolly" | "ghost" | "focuspull" | "spotlight" | "lightleak"; // type "fx" (punchy style): frame effect window (layers/Punchy.tsx, Mood.tsx, FootFx.tsx)
  name?: string; // review card: customer name (text = the quote)
  mark?: "x" | "check" | "warn" | "implant"; // text accent (punchy style): badge after the words; implant = "?" on an implant beside 3 `list` rows
  fill?: "blur"; // B-roll (punchy style): 16:9 band over a blurred copy
  theme?: "canvas"; // text accent on the light grid canvas: dark green words, no scrim, centred
  startFrom?: number; // B-roll video: frames skipped at the head of the source
  shape?: "circle" | "arrow"; // annotation: self-drawn ring or arrow on the footage
  box?: number[]; // annotation circle / inset B-roll card / fx spotlight (the part kept sharp): [x, y, w, h] in % of the frame
  size?: number; // punchy text accent: main line size in px (default 92)
  path?: number[]; // annotation arrow: [x1, y1, x2, y2] in % (tail → head)
  scene?: "eyes" | "breast" | "implant" | "torso" | "pectus"; // anim: self-drawn scene (anim/Anim.tsx)
  label?: boolean; // anim card: false hides the "Hình minh hoạ" badge (episode override)
  keys?: AnimKey[]; // anim: parameter keyframes, frames from the overlay start
  blinks?: number[]; // anim "eyes": frames (from the overlay start) where both eyes blink
  notes?: AnimNote[]; // anim: callouts in the doctor's words, pointing at a part of the scene
  icons?: AnimIcon[]; // anim: small badges (clock, battery) on the card corner
};

// anim callout: a pill above the card with a leader to `at` (eye.part); frames from the overlay start
export type AnimNote = { f: number; end: number; text: string; at: string };
export type AnimIcon = { f: number; end: number; kind: "clock" | "battery" };

// anim key: values set here ease in from the previous key that sets them (anim/Anim.tsx)
export type AnimKey = {
  f: number;
  dur?: number; // frames the move takes, ending on f (default: since the previous key)
  ease?: "inOut" | "out" | "in" | "linear" | "snap" | "back";
  left?: Partial<EyeParams>; // the patient's left eye (picture right)
  right?: Partial<EyeParams>;
  both?: Partial<EyeParams>;
  cam?: { x?: number; y?: number; z?: number }; // point of the stage at the card centre, zoom
  measure?: number; // 0–1: crease–brow distance mark on the left eye
  energy?: number; // 0–1: battery badge level
  breast?: Partial<BreastParams>; // scene "breast" (anim/breast.ts)
  implant?: Partial<ImplantParams>; // scene "implant" (anim/implant.ts)
  torso?: Partial<TorsoParams>; // scene "torso" (anim/chest.ts)
  pectus?: Partial<PectusParams>; // scene "pectus" (anim/chest.ts)
};

export type Caption = {
  text: string;
  startFrame: number;
  endFrame: number;
  claimId: string;
  voiceCueId: string;
  spans?: [string, boolean][]; // footage-edit: hand-written card, [text, red?] (edit.json *stars*)
  top?: number; // per-segment override of captionStyle.top (edit.json segment "captionTop")
  speaker?: "patient"; // edit.json card "BN: …": patient line, drawn apart from the doctor's (Episode.tsx)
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
  style?: string; // episode.json "style" (e.g. footage-edit-punchy); absent = the profile's base look
  grade?: Grade; // opt-in A-roll counter-grade from edit.json
  sfx?: SfxCue[]; // opt-in sound effects from edit.json (layers/Sfx.tsx)
  captionStyle?: CaptionStyle; // opt-in footage-edit caption tweaks from edit.json (Episode.tsx)
  captionFont?: CaptionFont; // brand/settings.json caption.font; absent = Bebas Neue Pro Bold
  cine?: Cine; // opt-in cinematic polish (layers/Cine.tsx)
  aroll?: "audio"; // edit.json "aroll": "audio" = the cuts give only the voice; picture = grid canvas + overlays
};

export type CaptionFont = {
  family: string;
  file: string; // under public/
  weight?: number; // variable fonts
  wide?: number; // letter width against Bebas: labels in fixed pills (Anim.tsx) shrink by it
};

export type CaptionStyle = {
  size?: number; // px, default 72
  shadow?: boolean; // stronger soft drop under the white outline
  top?: number; // caption above the speaker's head: box bottom edge at this y (px), grows upward; back to the
  // bottom zone while a B-roll is on screen (its title sits at the top)
  yieldTo?: boolean; // no caption while a text accent is on screen; a card left with < 0.5 s is dropped
  calmUnderAccent?: boolean; // no red words while a text accent is on screen
  dodge?: boolean; // instead of yieldTo: the caption stays and drops to the bottom zone while a text accent is on
  phrase?: boolean; // build_edit: cards timed to their own words (start at the first, end ≤ 0.4 s after the last)
};

export type SfxCue = {
  id: string;
  src: string;
  startFrame: number; // output frame where the file starts playing
  startFrom?: number; // frames skipped at the head of the file
  durationFrames?: number; // trim length
  volume: number; // linear 0–1
};

export type Grade = { saturation: number; red: number; blue: number; gamma?: number; contrast?: number; soften?: number };

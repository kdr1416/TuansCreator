import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { Episode } from "./Episode";
import { MOTION_CANVAS_FRAMES, MotionCanvas } from "./demo/MotionCanvas";
import { PUNCHY_DEMO_FRAMES, PunchyDemo } from "./demo/PunchyDemo";
import { MOOD_DEMO_FRAMES, MoodDemo } from "./demo/MoodDemo";
import { FIGURE_DEMO_FRAMES, FigureDemo } from "./demo/FigureDemo";
import type { EpisodeProps } from "./types";

// Real values come from --props=../../episodes/<id>/build/props.json.
const placeholder: EpisodeProps = {
  episodeId: "preview", revision: null, fps: 30, width: 1080, height: 1920, durationInFrames: 90,
  segments: [], overlays: [], captions: [], media: {},
};

const fromProps: CalculateMetadataFunction<EpisodeProps> = ({ props }) => ({
  durationInFrames: Math.max(1, props.durationInFrames),
  fps: props.fps,
  width: props.width,
  height: props.height,
});

export const RemotionRoot: React.FC = () => (
  <>
  <Composition
    id="Episode"
    component={Episode}
    defaultProps={placeholder}
    calculateMetadata={fromProps}
    durationInFrames={placeholder.durationInFrames}
    fps={placeholder.fps}
    width={placeholder.width}
    height={placeholder.height}
  />
  {/* review-only motion demo on the grid canvas (Owner 27/11) */}
  <Composition id="MotionCanvas" component={MotionCanvas} durationInFrames={MOTION_CANVAS_FRAMES} fps={30} width={1080} height={1920} />
  {/* review-only demo of the footage-edit-punchy candidate effects (03/12/2026) */}
  <Composition id="PunchyDemo" component={PunchyDemo} durationInFrames={PUNCHY_DEMO_FRAMES} fps={30} width={1080} height={1920} />
  {/* review-only demo of mood + testimonial companion effects for accent text */}
  <Composition id="MoodDemo" component={MoodDemo} durationInFrames={MOOD_DEMO_FRAMES} fps={30} width={1080} height={1920} />
  {/* review-only demo: 2.5D illustrated B-roll (figure) */}
  <Composition id="FigureDemo" component={FigureDemo} durationInFrames={FIGURE_DEMO_FRAMES} fps={30} width={1080} height={1920} />
  </>
);

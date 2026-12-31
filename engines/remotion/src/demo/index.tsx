import React from "react";
import { Composition } from "remotion";
import { MOTION_CANVAS_FRAMES, MotionCanvas } from "./MotionCanvas";
import { PUNCHY_DEMO_FRAMES, PunchyDemo } from "./PunchyDemo";
import { MOOD_DEMO_FRAMES, MoodDemo } from "./MoodDemo";
import { FIGURE_DEMO_FRAMES, FigureDemo } from "./FigureDemo";

/** Review-only demos; the staff package lays an empty list over this file. */
export const Demos: React.FC = () => (
  <>
  {/* motion on the grid canvas (Owner 27/11) */}
  <Composition id="MotionCanvas" component={MotionCanvas} durationInFrames={MOTION_CANVAS_FRAMES} fps={30} width={1080} height={1920} />
  {/* footage-edit-punchy candidate effects (03/12/2026) */}
  <Composition id="PunchyDemo" component={PunchyDemo} durationInFrames={PUNCHY_DEMO_FRAMES} fps={30} width={1080} height={1920} />
  {/* mood + testimonial companion effects for accent text */}
  <Composition id="MoodDemo" component={MoodDemo} durationInFrames={MOOD_DEMO_FRAMES} fps={30} width={1080} height={1920} />
  {/* 2.5D illustrated B-roll (figure) */}
  <Composition id="FigureDemo" component={FigureDemo} durationInFrames={FIGURE_DEMO_FRAMES} fps={30} width={1080} height={1920} />
  </>
);

import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { Episode } from "./Episode";
import { Demos } from "./demo";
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
  <Demos />
  </>
);

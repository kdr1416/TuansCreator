import React, { useLayoutEffect, useRef, useState } from "react";
import { useCurrentFrame } from "remotion";

type FrameDriven = HTMLElement & { atFrame: (frame: number) => unknown };

/**
 * Mounts a Kit block (EDOPI.blocks.*) once and drives it with the Remotion frame,
 * exactly like the explainer scenes call block.atFrame(frame).
 */
export const KitBlock: React.FC<{ create: () => FrameDriven }> = ({ create }) => {
  const frame = useCurrentFrame();
  const host = useRef<HTMLDivElement>(null);
  const [block] = useState(create);
  useLayoutEffect(() => {
    const el = host.current;
    if (!el) return;
    el.appendChild(block);
    return () => {
      block.remove();
    };
  }, [block]);
  useLayoutEffect(() => {
    block.atFrame(frame);
  }, [block, frame]);
  return <div ref={host} style={{ position: "absolute", inset: 0, pointerEvents: "none" }} />;
};

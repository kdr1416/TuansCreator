import React, { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile } from "remotion";
// Shared Kit (UMD, also sets window.EDOPI). Same file the explainer scenes use.
// @ts-expect-error plain JS module without types
import EDOPIModule from "../../../../brand/components/edopi-motion-kit.js";

type Kit = {
  math: { atFrame: (frame: number, start: number, end: number) => number };
  blocks: { captionBar: (opts: { segments: unknown[] }) => HTMLElement & { atFrame: (f: number) => unknown } };
};
export const EDOPI = EDOPIModule as Kit;

/**
 * Loads brand/components/edopi-tokens.css from public/ (copied by scripts/sync-public.mjs,
 * together with brand/fonts) and waits for Barlow before the first frame is captured.
 * The stylesheet's relative font URLs (../fonts/barlow/…) resolve inside public/brand/.
 */
export const KitStyles: React.FC = () => {
  const [handle] = useState(() => delayRender("EDOPI tokens + Barlow"));
  useEffect(() => {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = staticFile("brand/components/edopi-tokens.css");
    const done = () => {
      Promise.all([document.fonts.load('700 44px "Barlow"'), document.fonts.load('400 44px "Barlow"')])
        .then(() => document.fonts.ready)
        .finally(() => continueRender(handle));
    };
    link.onload = done;
    link.onerror = () => {
      console.error("edopi-tokens.css missing: run npm run sync -- --episode <id>");
      continueRender(handle);
    };
    document.head.appendChild(link);
    return () => link.remove();
  }, [handle]);
  return null;
};

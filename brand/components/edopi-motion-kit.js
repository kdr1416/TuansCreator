/**
 * EDOPI Health Core Motion Kit — v0.1 (candidate)
 * Deterministic frame-driven scene kit for HyperFrames / HTML programmatic video.
 * Strict lazy boundary: does NOT import or bundle paper, pixi.js, three, or p5.
 */
(function (root, factory) {
  const EDOPI = factory(root);
  if (typeof window !== "undefined") {
    window.EDOPI = EDOPI;
  }
  if (root && typeof root === "object") {
    root.EDOPI = EDOPI;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = EDOPI;
  }
})(typeof globalThis !== "undefined" ? globalThis : typeof window !== "undefined" ? window : this, function (root) {
  "use strict";

  function clamp01(v) {
    const n = Number(v);
    if (Number.isNaN(n) || n <= 0) return 0;
    if (n >= 1) return 1;
    return n;
  }

  function smoothOut(t) {
    const x = clamp01(t);
    return 1 - Math.pow(1 - x, 3);
  }

  function gentleInOut(t) {
    const x = clamp01(t);
    return 0.5 - 0.5 * Math.cos(Math.PI * x);
  }

  function atFrame(frame, startFrame, endFrame, easeFn = smoothOut) {
    const span = Number(endFrame) - Number(startFrame);
    if (span <= 0) {
      return frame >= endFrame ? 1 : 0;
    }
    const raw = clamp01((Number(frame) - Number(startFrame)) / span);
    return typeof easeFn === "function" ? easeFn(raw) : raw;
  }

  function stagger(frame, startFrame, durationFrames, index, stepFrames = 6, easeFn = smoothOut) {
    const idx = Math.max(0, Number(index) || 0);
    const step = Number(stepFrames) || 0;
    const itemStart = Number(startFrame) + idx * step;
    const itemEnd = itemStart + Math.max(1, Number(durationFrames) || 1);
    return atFrame(frame, itemStart, itemEnd, easeFn);
  }

  const math = {
    clamp01,
    smoothOut,
    gentleInOut,
    atFrame,
    stagger,
  };

  // Strict lazy-loading boundary: starts empty and is populated only by opt-in adapter scripts
  const adapters = {};

  function getDoc() {
    if (typeof document !== "undefined" && document) return document;
    if (root && root.document) return root.document;
    throw new Error("DOM_DOCUMENT_UNAVAILABLE");
  }

  function resolveElement(target, rootEl) {
    if (!target) return null;
    if (typeof target === "string") {
      if (rootEl && typeof rootEl.querySelector === "function") {
        const found = rootEl.querySelector(target);
        if (found) return found;
      }
      const doc = getDoc();
      return typeof doc.querySelector === "function" ? doc.querySelector(target) : null;
    }
    return target;
  }

  function normalizeCueRange(cue) {
    if (!cue) return [0, 0];
    if (Array.isArray(cue)) {
      return [Number(cue[0]) || 0, Number(cue[1]) || 0];
    }
    if (typeof cue === "object") {
      const s = cue.startFrame !== undefined ? cue.startFrame : cue.start_frame;
      const e = cue.endFrame !== undefined ? cue.endFrame : cue.end_frame;
      return [Number(s) || 0, Number(e) || 0];
    }
    return [0, 0];
  }

  function createScene(config = {}) {
    const {
      compositionId = "edopi-scene",
      rootSelector = "main",
      fps = 30,
      durationFrames = 150,
      cues = {},
      onFrame,
    } = config;

    const doc = typeof document !== "undefined" ? document : root && root.document ? root.document : null;
    const rootEl = doc && typeof doc.querySelector === "function" ? doc.querySelector(rootSelector) : null;
    let currentFrame = 0;
    const adapterStepHooks = [];

    function getCameraRig() {
      if (rootEl && typeof rootEl.querySelector === "function") {
        const rig = rootEl.querySelector(".edopi-camera-rig");
        if (rig) return rig;
      }
      if (doc && typeof doc.querySelector === "function") {
        const rig = doc.querySelector(".edopi-camera-rig");
        if (rig) return rig;
      }
      return rootEl;
    }

    const ctx = {
      fps,
      durationFrames,
      cues,
      math,
      rootEl,
      registerAdapterStep(fn) {
        if (typeof fn === "function") {
          adapterStepHooks.push(fn);
        }
      },
      cueProgress(voiceCueId, options = {}) {
        const cue = cues && cues[voiceCueId];
        if (!cue) return 0;
        const [baseStart, baseEnd] = normalizeCueRange(cue);
        const offsetStart = Number(options.offsetStart || 0);
        const offsetEnd = Number(options.offsetEnd || 0);
        const start = options.startFrame !== undefined ? Number(options.startFrame) : baseStart + offsetStart;
        const end =
          options.endFrame !== undefined
            ? Number(options.endFrame)
            : options.durationFrames !== undefined
              ? start + Number(options.durationFrames)
              : baseEnd + offsetEnd;
        const easeFn = options.ease || smoothOut;
        return atFrame(currentFrame, start, end, easeFn);
      },
      camera: {
        panTo({ x = 0, y = 0, scale = 1, rotateZ = 0 } = {}) {
          const rig = getCameraRig();
          const tx = typeof x === "number" ? `${x.toFixed(2)}px` : String(x);
          const ty = typeof y === "number" ? `${y.toFixed(2)}px` : String(y);
          const sc = Number(scale).toFixed(4);
          const rz = typeof rotateZ === "number" ? `${rotateZ.toFixed(2)}deg` : String(rotateZ);
          const transformStr = `translate3d(${tx}, ${ty}, 0) scale(${sc}) rotateZ(${rz})`;
          if (rig && rig.style) {
            rig.style.transform = transformStr;
          }
          return transformStr;
        },
      },
      drawStroke(elementOrSelector, progress) {
        const el = resolveElement(elementOrSelector, rootEl);
        const p = clamp01(progress);
        if (!el) return 0;
        let len = 100;
        if (typeof el.getTotalLength === "function") {
          try {
            len = Number(el.getTotalLength()) || 100;
          } catch (_e) {
            len = 100;
          }
        } else if (el.dataset && el.dataset.strokeLength) {
          len = Number(el.dataset.strokeLength) || 100;
        }
        const offset = len * (1 - p);
        if (el.style) {
          el.style.strokeDasharray = `${len.toFixed(2)}`;
          el.style.strokeDashoffset = `${offset.toFixed(2)}`;
        }
        if (typeof el.setAttribute === "function") {
          el.setAttribute("stroke-dasharray", `${len.toFixed(2)}`);
          el.setAttribute("stroke-dashoffset", `${offset.toFixed(2)}`);
        }
        return offset;
      },
      radarPulse(
        elementOrSelector,
        frame = currentFrame,
        { periodFrames = 45, minRadius = 14, maxRadius = 24, maxOpacity = 0.55 } = {}
      ) {
        const el = resolveElement(elementOrSelector, rootEl);
        const period = Math.max(1, Number(periodFrames) || 45);
        const f = Math.max(0, Number(frame) || 0);
        const phase = (f % period) / period;
        const radius = minRadius + (maxRadius - minRadius) * smoothOut(phase);
        const opacity = maxOpacity * (1 - phase);
        if (el) {
          if (typeof el.setAttribute === "function") {
            el.setAttribute("r", radius.toFixed(2));
            el.setAttribute("opacity", opacity.toFixed(3));
          }
          if (el.style) {
            el.style.opacity = opacity.toFixed(3);
            el.style.transform = `scale(${(radius / Math.max(1, minRadius)).toFixed(4)})`;
          }
        }
        return { phase, radius, opacity };
      },
      usePaper(...args) {
        if (typeof adapters.usePaper !== "function") {
          throw new Error("PAPER_ADAPTER_NOT_LOADED");
        }
        return adapters.usePaper(...args, ctx);
      },
      usePixi(...args) {
        if (typeof adapters.usePixi !== "function") {
          throw new Error("PIXI_ADAPTER_NOT_LOADED");
        }
        return adapters.usePixi(...args, ctx);
      },
      useThree(...args) {
        if (typeof adapters.useThree !== "function") {
          throw new Error("THREE_ADAPTER_NOT_LOADED");
        }
        return adapters.useThree(...args, ctx);
      },
      useP5(...args) {
        if (typeof adapters.useP5 !== "function") {
          throw new Error("P5_ADAPTER_NOT_LOADED");
        }
        return adapters.useP5(...args, ctx);
      },
    };

    function seek(frame) {
      const clampedFrame = Math.max(0, Math.min(Number(durationFrames), Number(frame) || 0));
      currentFrame = clampedFrame;
      if (rootEl && typeof rootEl.setAttribute === "function") {
        rootEl.setAttribute("data-frame", String(clampedFrame));
      }
      if (typeof onFrame === "function") {
        onFrame(clampedFrame, ctx);
      }
      for (let i = 0; i < adapterStepHooks.length; i += 1) {
        adapterStepHooks[i](clampedFrame, ctx);
      }
      return clampedFrame;
    }

    const durationSeconds = durationFrames / Math.max(1, fps);
    const timeline = {
      compositionId,
      fps,
      durationFrames,
      paused: true,
      currentTime: 0,
      duration() {
        return durationSeconds;
      },
      totalDuration() {
        return durationSeconds;
      },
      pause() {
        this.paused = true;
        return this;
      },
      play() {
        this.paused = false;
        return this;
      },
      seek(timeOrFrame, suppressEvents = true) {
        void suppressEvents;
        const val = Number(timeOrFrame) || 0;
        this.currentTime = val;
        // HyperFrames timeline seek passes seconds if <= durationSeconds and fractional, or we provide seekFrame
        const frame = val <= durationSeconds && !Number.isInteger(val) ? val * fps : val;
        seek(frame);
        return this;
      },
      seekFrame(frame) {
        this.currentTime = (Number(frame) || 0) / Math.max(1, fps);
        seek(frame);
        return this;
      },
      progress(p) {
        if (p === undefined) {
          return durationFrames > 0 ? currentFrame / durationFrames : 0;
        }
        const f = clamp01(p) * durationFrames;
        this.currentTime = f / Math.max(1, fps);
        seek(f);
        return this;
      },
      time(t) {
        if (t === undefined) {
          return currentFrame / Math.max(1, fps);
        }
        const sec = Math.max(0, Number(t) || 0);
        this.currentTime = sec;
        seek(sec * fps);
        return this;
      },
    };

    const win = typeof window !== "undefined" ? window : root;
    if (win) {
      win.__timelines = win.__timelines || {};
      win.__timelines[compositionId] = timeline;
      win.__edopiSeek = seek;
    }

    // Render initial frame 0 deterministically
    seek(0);

    return {
      compositionId,
      fps,
      durationFrames,
      ctx,
      timeline,
      seek,
    };
  }

  function clinicalMetric({
    claimId,
    voiceCueId = "",
    label = "",
    value = "",
    unit = "",
    sublabel = "",
    source = "",
    countUp = false,
  } = {}) {
    if (!claimId || typeof claimId !== "string" || !claimId.trim()) {
      throw new Error("CLAIM_ID_REQUIRED");
    }
    if (countUp) {
      throw new Error("NO_COUNT_UP_ALLOWED");
    }

    const doc = getDoc();
    const el = doc.createElement("div");
    el.className = "edopi-clinical-metric";
    const formattedValue = `${value}${unit ? " " + unit : ""}`;
    el.setAttribute("data-claim-id", claimId);
    el.setAttribute("data-voice-cue-id", voiceCueId || "");
    el.setAttribute("data-metric-value", formattedValue);

    const labelEl = doc.createElement("div");
    labelEl.className = "edopi-metric-label";
    labelEl.textContent = String(label || "");
    el.appendChild(labelEl);

    const valueEl = doc.createElement("div");
    valueEl.className = "edopi-metric-value";
    valueEl.textContent = formattedValue;
    el.appendChild(valueEl);

    if (sublabel) {
      const subEl = doc.createElement("div");
      subEl.className = "edopi-metric-sublabel";
      subEl.textContent = String(sublabel);
      el.appendChild(subEl);
    }

    if (source) {
      const srcEl = doc.createElement("div");
      srcEl.className = "edopi-metric-source";
      srcEl.textContent = String(source);
      el.appendChild(srcEl);
    }

    el.reveal = function (progress) {
      const p = clamp01(progress);
      const rightInset = Number(((1 - p) * 100).toFixed(2));
      const clip = `inset(0 ${rightInset}% 0 0 round 24px)`;
      el.style.clipPath = clip;
      el.style.webkitClipPath = clip;
      el.style.opacity = String(Number(p.toFixed(3)));
      // Value text remains strictly fixed (never intermediate numbers)
      valueEl.textContent = formattedValue;
      el.setAttribute("data-metric-value", formattedValue);
      return el;
    };

    return el;
  }

  function pressCard({
    claimId,
    assetId = "",
    voiceCueId = "",
    url = "",
    outlet = "",
    headline = "",
    excerpt = "",
    highlightPhrase = "",
  } = {}) {
    if (!claimId || typeof claimId !== "string" || !claimId.trim()) {
      throw new Error("CLAIM_ID_REQUIRED");
    }

    const doc = getDoc();
    const el = doc.createElement("article");
    el.className = "edopi-press-card";
    el.setAttribute("data-claim-id", claimId);
    el.setAttribute("data-asset-id", assetId || "");
    el.setAttribute("data-voice-cue-id", voiceCueId || "");

    const headerEl = doc.createElement("div");
    headerEl.className = "edopi-press-header";
    headerEl.textContent = outlet ? `${outlet}${url ? " · " + url : ""}` : String(url || "");
    el.appendChild(headerEl);

    const headlineEl = doc.createElement("h2");
    headlineEl.className = "edopi-press-headline";
    headlineEl.textContent = String(headline || "");
    el.appendChild(headlineEl);

    const excerptEl = doc.createElement("p");
    excerptEl.className = "edopi-press-excerpt";
    const excerptStr = String(excerpt || "");
    const phraseStr = String(highlightPhrase || "");
    let inlineHlEl = null;
    if (phraseStr && excerptStr.includes(phraseStr)) {
      const idx = excerptStr.indexOf(phraseStr);
      excerptEl.appendChild(doc.createTextNode ? doc.createTextNode(excerptStr.slice(0, idx)) : (() => { const s = doc.createElement("span"); s.textContent = excerptStr.slice(0, idx); return s; })());
      inlineHlEl = doc.createElement("span");
      inlineHlEl.className = "edopi-press-hl";
      inlineHlEl.textContent = phraseStr;
      excerptEl.appendChild(inlineHlEl);
      excerptEl.appendChild(doc.createTextNode ? doc.createTextNode(excerptStr.slice(idx + phraseStr.length)) : (() => { const s = doc.createElement("span"); s.textContent = excerptStr.slice(idx + phraseStr.length); return s; })());
    } else {
      excerptEl.textContent = excerptStr;
    }
    el.appendChild(excerptEl);

    const highlightBar = doc.createElement("div");
    highlightBar.className = "edopi-press-highlight-bar";
    highlightBar.setAttribute("data-highlight-phrase", phraseStr);
    highlightBar.style.transformOrigin = "0% 50%";
    highlightBar.style.transform = "scaleX(0)";
    el.appendChild(highlightBar);

    el.setHighlight = function (progress) {
      const p = clamp01(progress);
      highlightBar.style.transform = `scaleX(${p.toFixed(4)})`;
      highlightBar.style.opacity = String(Number(p.toFixed(3)));
      if (inlineHlEl) {
        inlineHlEl.style.backgroundSize = `${(p * 100).toFixed(1)}% 100%`;
      }
      el.setAttribute("data-highlight-progress", p.toFixed(3));
      return el;
    };

    return el;
  }

  function evidenceMedia({
    assetId,
    voiceCueId = "",
    src = "",
    naturalCropSize,
    displayBox,
    caption = "",
    sourceLabel = "",
    maxScale = 1.5,
  } = {}) {
    if (!assetId || typeof assetId !== "string" || !assetId.trim()) {
      throw new Error("ASSET_ID_REQUIRED");
    }

    const doc = getDoc();
    const el = doc.createElement("figure");
    el.className = "edopi-evidence-media";

    const hasCrop = Array.isArray(naturalCropSize) && naturalCropSize.length >= 2 && Number(naturalCropSize[0]) > 0;
    const hasBox = displayBox && typeof displayBox.width === "number" && displayBox.width > 0;
    const scaleFactor = hasBox && hasCrop ? displayBox.width / Number(naturalCropSize[0]) : 1;

    el.setAttribute("data-asset-id", assetId);
    el.setAttribute("data-voice-cue-id", voiceCueId || "");
    el.setAttribute("data-scale-factor", scaleFactor.toFixed(2));

    const frameEl = doc.createElement("div");
    frameEl.className = "edopi-evidence-loupe";

    const imgEl = doc.createElement("img");
    imgEl.className = "edopi-evidence-img";
    imgEl.setAttribute("src", String(src || ""));
    imgEl.setAttribute("alt", String(caption || assetId));

    if (hasCrop && Number(naturalCropSize[0]) <= 120 && scaleFactor > maxScale) {
      const clampedW = Math.round(Number(naturalCropSize[0]) * maxScale);
      const clampedH = Math.round(Number(naturalCropSize[1]) * maxScale);
      imgEl.style.width = `${clampedW}px`;
      imgEl.style.height = `${clampedH}px`;
      imgEl.style.maxWidth = `${clampedW}px`;
      imgEl.style.maxHeight = `${clampedH}px`;
      el.setAttribute("data-scale-clamped", "true");
      el.setAttribute("data-effective-width", String(clampedW));
    } else if (hasBox) {
      imgEl.style.width = `${Math.round(displayBox.width)}px`;
      if (displayBox.height) {
        imgEl.style.height = `${Math.round(displayBox.height)}px`;
      }
      el.setAttribute("data-scale-clamped", "false");
    }

    frameEl.appendChild(imgEl);
    el.appendChild(frameEl);

    if (caption) {
      const capEl = doc.createElement("figcaption");
      capEl.className = "edopi-evidence-caption";
      capEl.textContent = String(caption);
      el.appendChild(capEl);
    }

    if (sourceLabel) {
      const srcEl = doc.createElement("div");
      srcEl.className = "edopi-evidence-source";
      srcEl.textContent = String(sourceLabel);
      el.appendChild(srcEl);
    }

    return el;
  }

  function schematicStage({
    claimId = "",
    voiceCueId = "",
    title = "",
    badge = "", // Owner 2026-11-22 (D-2026-11-22-02): no on-screen label by default
    svgContent = "",
  } = {}) {
    const doc = getDoc();
    const el = doc.createElement("section");
    el.className = "edopi-schematic-stage";
    el.setAttribute("data-claim-id", claimId || "");
    el.setAttribute("data-voice-cue-id", voiceCueId || "");

    if (badge) {
      const badgeEl = doc.createElement("div");
      badgeEl.className = "edopi-schematic-badge";
      badgeEl.textContent = String(badge);
      el.appendChild(badgeEl);
    }

    if (title) {
      const titleEl = doc.createElement("h3");
      titleEl.className = "edopi-schematic-title";
      titleEl.textContent = String(title);
      el.appendChild(titleEl);
    }

    const canvasEl = doc.createElement("div");
    canvasEl.className = "edopi-schematic-canvas";
    canvasEl.innerHTML = String(svgContent || "");
    el.appendChild(canvasEl);

    return el;
  }

  function captionBar({ segments = [] } = {}) {
    if (!Array.isArray(segments)) {
      throw new Error("SEGMENTS_ARRAY_REQUIRED");
    }
    for (let i = 0; i < segments.length; i += 1) {
      const seg = segments[i] || {};
      if (!seg.claimId || typeof seg.claimId !== "string") {
        throw new Error("CLAIM_ID_REQUIRED");
      }
      if (!seg.voiceCueId || typeof seg.voiceCueId !== "string") {
        throw new Error("VOICE_CUE_ID_REQUIRED");
      }
    }

    const doc = getDoc();
    const el = doc.createElement("div");
    el.className = "edopi-caption-bar";
    el.setAttribute("data-active-claim-id", "");
    el.setAttribute("data-active-voice-cue-id", "");

    const textEl = doc.createElement("div");
    textEl.className = "edopi-caption-text";
    el.appendChild(textEl);

    el.atFrame = function (frame) {
      const f = Number(frame) || 0;
      let active = null;
      for (let i = 0; i < segments.length; i += 1) {
        const seg = segments[i];
        if (f >= Number(seg.startFrame) && f <= Number(seg.endFrame)) {
          active = seg;
        }
      }
      if (active) {
        textEl.textContent = String(active.text || "");
        el.setAttribute("data-active-claim-id", active.claimId);
        el.setAttribute("data-active-voice-cue-id", active.voiceCueId);
        el.style.opacity = "1";
      } else {
        textEl.textContent = "";
        el.setAttribute("data-active-claim-id", "");
        el.setAttribute("data-active-voice-cue-id", "");
        el.style.opacity = "0";
      }
      return active;
    };

    return el;
  }

  // ---------------------------------------------------------------------------
  // evidenceVideo (2026-11-22, Owner-approved candidate API addition)
  // Real footage locked to the scene frame: the video never plays on its own;
  // el.atFrame(frame, startFrame) sets currentTime deterministically.
  // Crop is given in source pixels; display scale must stay <= maxScale (1.5).
  // ---------------------------------------------------------------------------
  const registeredVideos = [];

  function mediaReady() {
    return Promise.all(
      registeredVideos.map(
        (v) =>
          new Promise((resolve, reject) => {
            const ok = () => !v.seeking && Number(v.readyState) >= 2;
            // A missing or broken file never becomes ready: say which one instead of waiting forever.
            const broken = () => reject(new Error(`Không mở được video: ${v.currentSrc || v.src}`));
            if (v.error) return broken();
            if (ok() || typeof v.addEventListener !== "function") return resolve();
            const done = () => {
              if (!ok()) return;
              ["seeked", "loadeddata", "canplay"].forEach((t) => v.removeEventListener(t, done));
              resolve();
            };
            ["seeked", "loadeddata", "canplay"].forEach((t) => v.addEventListener(t, done));
            v.addEventListener("error", broken, { once: true });
          })
      )
    );
  }

  function evidenceVideo({
    assetId,
    voiceCueId = "",
    src = "",
    naturalSize,
    crop,
    displayWidth = 864,
    startSec = 0,
    playbackRate = 1,
    fps = 30,
    sourceLabel = "",
    caption = "",
    maxScale = 1.5,
    bleed = false, // full-bleed horizontally (edge to edge), Owner 2026-11-22
  } = {}) {
    if (!assetId || typeof assetId !== "string" || !assetId.trim()) {
      throw new Error("ASSET_ID_REQUIRED");
    }
    if (!src) throw new Error("VIDEO_SRC_REQUIRED");
    if (!Array.isArray(naturalSize) || !(Number(naturalSize[0]) > 0) || !(Number(naturalSize[1]) > 0)) {
      throw new Error("VIDEO_NATURAL_SIZE_REQUIRED");
    }
    const nw = Number(naturalSize[0]);
    const nh = Number(naturalSize[1]);
    const c = crop || { x: 0, y: 0, w: nw, h: nh };
    if (c.x < 0 || c.y < 0 || c.w <= 0 || c.h <= 0 || c.x + c.w > nw || c.y + c.h > nh) {
      throw new Error("VIDEO_CROP_OUT_OF_BOUNDS");
    }
    const scale = Number(displayWidth) / c.w;
    if (scale > maxScale) {
      throw new Error(`VIDEO_SCALE_EXCEEDED: ${scale.toFixed(2)} > ${maxScale} (no upscaling of real media)`);
    }

    const doc = getDoc();
    const el = doc.createElement("figure");
    el.className = "edopi-evidence-media is-video" + (bleed ? " is-bleed" : "");
    el.setAttribute("data-asset-id", assetId);
    el.setAttribute("data-voice-cue-id", voiceCueId || "");
    el.setAttribute("data-scale-factor", scale.toFixed(3));

    const box = doc.createElement("div");
    box.className = "edopi-video-box";
    box.style.aspectRatio = `${c.w} / ${c.h}`;

    const video = doc.createElement("video");
    video.className = "edopi-evidence-video";
    video.setAttribute("src", String(src));
    video.setAttribute("muted", "");
    video.setAttribute("playsinline", "");
    video.setAttribute("preload", "auto");
    video.muted = true;
    video.style.width = `${((nw / c.w) * 100).toFixed(4)}%`;
    video.style.left = `${((-c.x / c.w) * 100).toFixed(4)}%`;
    video.style.top = `${((-c.y / c.h) * 100).toFixed(4)}%`;
    if (typeof video.pause === "function") video.pause();
    box.appendChild(video);
    el.appendChild(box);
    registeredVideos.push(video);

    if (caption) {
      const capEl = doc.createElement("figcaption");
      capEl.className = "edopi-evidence-caption";
      capEl.textContent = String(caption);
      el.appendChild(capEl);
    }
    if (sourceLabel) {
      const srcEl = doc.createElement("div");
      srcEl.className = "edopi-evidence-source";
      srcEl.textContent = String(sourceLabel);
      el.appendChild(srcEl);
    }

    el.video = video;
    el.atFrame = function (frame, startFrame = 0) {
      const elapsed = Math.max(0, (Number(frame) || 0) - (Number(startFrame) || 0)) / Math.max(1, fps);
      let t = Number(startSec) + elapsed * Number(playbackRate);
      const dur = Number(video.duration);
      if (dur > 0 && isFinite(dur)) t = Math.min(t, dur - 1 / Math.max(1, fps));
      t = Math.max(0, Number(t.toFixed(4)));
      el.setAttribute("data-video-time", t.toFixed(4));
      if (Math.abs((Number(video.currentTime) || 0) - t) > 0.5 / Math.max(1, fps)) {
        video.currentTime = t;
      }
      return el;
    };
    return el;
  }

  const blocks = {
    clinicalMetric,
    pressCard,
    evidenceMedia,
    evidenceVideo,
    schematicStage,
    captionBar,
  };

  return {
    version: "0.1-candidate",
    status: "candidate",
    math,
    blocks,
    adapters,
    createScene,
    mediaReady,
  };
});

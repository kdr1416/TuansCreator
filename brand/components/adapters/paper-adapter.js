/**
 * EDOPI Paper.js Opt-in Deterministic Adapter — v0.1 (candidate)
 * Sets paperScope.view.autoUpdate = false and renders deterministically per frame.
 */
(function (root) {
  "use strict";

  function resolveElement(target) {
    if (!target) return null;
    if (typeof target === "string" && typeof document !== "undefined" && document.querySelector) {
      return document.querySelector(target);
    }
    return target;
  }

  function getPaperLib() {
    if (typeof window !== "undefined" && window.paper) return window.paper;
    if (root && root.paper) return root.paper;
    return null;
  }

  function usePaper(canvasOrSelector, setupFn, onFrameFn, ctx) {
    let targetEl = resolveElement(canvasOrSelector);
    let canvas = targetEl;
    if (
      targetEl &&
      targetEl.tagName &&
      String(targetEl.tagName).toUpperCase() !== "CANVAS" &&
      typeof document !== "undefined" &&
      typeof document.createElement === "function"
    ) {
      canvas = document.createElement("canvas");
      canvas.width = 540;
      canvas.height = 960;
      canvas.className = "edopi-paper-canvas";
      if (typeof targetEl.appendChild === "function") {
        targetEl.appendChild(canvas);
      }
    }

    const paperLib = getPaperLib();
    let paperScope = null;
    if (paperLib && typeof paperLib.PaperScope === "function") {
      try {
        paperScope = new paperLib.PaperScope();
        if (canvas && typeof paperScope.setup === "function") {
          paperScope.setup(canvas);
        }
      } catch (_e) {
        paperScope = null;
      }
    }

    if (!paperScope || !paperScope.view) {
      const ctx2d =
        canvas && typeof canvas.getContext === "function" ? canvas.getContext("2d") : null;
      const items = [];
      class FallbackPoint {
        constructor(x = 0, y = 0) {
          this.x = Number(x) || 0;
          this.y = Number(y) || 0;
        }
      }
      class FallbackPath {
        constructor(opts = {}) {
          this.segments = [];
          this.strokeColor = opts.strokeColor || "#1B8556";
          this.fillColor = opts.fillColor || null;
          this.strokeWidth = Number(opts.strokeWidth || 2);
          this.closed = Boolean(opts.closed);
          items.push(this);
        }
        removeSegments() {
          this.segments.length = 0;
        }
        add(pt) {
          if (Array.isArray(pt)) {
            this.segments.push({ point: new FallbackPoint(pt[0], pt[1]) });
          } else if (pt && typeof pt === "object") {
            const p = pt.point ? pt.point : pt;
            this.segments.push({ point: new FallbackPoint(p.x, p.y) });
          }
        }
        smooth() {}
      }
      FallbackPath.Circle = class extends FallbackPath {
        constructor(opts = {}) {
          super(opts);
          this.center = opts.center || new FallbackPoint(270, 270);
          this.radius = Number(opts.radius || 50);
        }
      };

      paperScope = {
        Point: FallbackPoint,
        Path: FallbackPath,
        project: {
          activeLayer: {
            children: items,
            removeChildren() {
              items.length = 0;
            },
          },
          clear() {
            items.length = 0;
          },
        },
        view: {
          autoUpdate: false,
          viewSize: { width: 540, height: 960 },
          update() {
            if (ctx2d && typeof ctx2d.clearRect === "function") {
              ctx2d.clearRect(0, 0, 540, 960);
              for (let i = 0; i < items.length; i += 1) {
                const it = items[i];
                ctx2d.save();
                ctx2d.strokeStyle = String(it.strokeColor || "#1B8556");
                ctx2d.lineWidth = Number(it.strokeWidth || 2);
                if (it.fillColor) {
                  ctx2d.fillStyle = String(it.fillColor);
                }
                ctx2d.beginPath();
                if (it.radius !== undefined && it.center) {
                  const cx = Array.isArray(it.center) ? it.center[0] : it.center.x;
                  const cy = Array.isArray(it.center) ? it.center[1] : it.center.y;
                  ctx2d.arc(Number(cx) || 0, Number(cy) || 0, Number(it.radius) || 0, 0, Math.PI * 2);
                } else if (it.segments && it.segments.length > 0) {
                  for (let j = 0; j < it.segments.length; j += 1) {
                    const pt = it.segments[j].point || it.segments[j];
                    if (j === 0) ctx2d.moveTo(pt.x, pt.y);
                    else ctx2d.lineTo(pt.x, pt.y);
                  }
                  if (it.closed) ctx2d.closePath();
                }
                if (it.fillColor) ctx2d.fill();
                ctx2d.stroke();
                ctx2d.restore();
              }
            }
          },
        },
        setup() {},
      };
    }

    if (paperScope.view) {
      paperScope.view.autoUpdate = false;
    }

    if (typeof setupFn === "function") {
      setupFn(paperScope, ctx);
    }

    function step(frame, stepCtx) {
      const activeCtx = stepCtx || ctx;
      if (paperScope.view) {
        paperScope.view.autoUpdate = false;
      }
      if (typeof onFrameFn === "function") {
        onFrameFn(paperScope, frame, activeCtx);
      }
      if (paperScope.view && typeof paperScope.view.update === "function") {
        paperScope.view.update();
      }
    }

    if (ctx && typeof ctx.registerAdapterStep === "function") {
      ctx.registerAdapterStep(step);
    }

    return {
      paperScope,
      step,
    };
  }

  const EDOPI = (typeof window !== "undefined" && window.EDOPI) || (root && root.EDOPI);
  if (EDOPI && EDOPI.adapters) {
    EDOPI.adapters.usePaper = usePaper;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = usePaper;
  }
})(typeof globalThis !== "undefined" ? globalThis : typeof window !== "undefined" ? window : this);

/**
 * EDOPI PixiJS Opt-in Deterministic Adapter — v0.1 (candidate)
 * Disables ticker (autoStart: false, ticker.stop()) and renders deterministically via app.renderer.render(app.stage).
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

  function getPixiLib() {
    if (typeof window !== "undefined" && window.PIXI) return window.PIXI;
    if (root && root.PIXI) return root.PIXI;
    return null;
  }

  function usePixi(containerOrSelector, options = {}, setupFn, onFrameFn, ctx) {
    if (typeof options === "function") {
      ctx = onFrameFn;
      onFrameFn = setupFn;
      setupFn = options;
      options = {};
    }

    const container = resolveElement(containerOrSelector);
    const PIXI = getPixiLib();
    const width = Number((options && options.width) || 1080);
    const height = Number((options && options.height) || 1920);

    let app;
    if (PIXI && typeof PIXI.Application === "function") {
      try {
        app = new PIXI.Application(
          Object.assign(
            {
              width,
              height,
              autoStart: false,
              sharedTicker: false,
              preserveDrawingBuffer: true,
              antialias: true,
            },
            options || {}
          )
        );
      } catch (_e) {
        app = null;
      }
    }

    let viewEl = null;

    function renderFallback2d(stage) {
      if (!viewEl || typeof viewEl.getContext !== "function") return;
      const ctx2d = viewEl.getContext("2d");
      if (!ctx2d || typeof ctx2d.clearRect !== "function") return;
      ctx2d.clearRect(0, 0, width, height);
      const children = (stage && stage.children) || [];
      for (let i = 0; i < children.length; i += 1) {
        const c = children[i];
        if (c && typeof ctx2d.fillRect === "function") {
          ctx2d.save();
          ctx2d.globalAlpha = c.alpha !== undefined ? Number(c.alpha) : 1;
          const x = Number(c.x || (c.position && c.position.x) || 0);
          const y = Number(c.y || (c.position && c.position.y) || 0);
          const sx = Number((c.scale && c.scale.x) || 1);
          const sy = Number((c.scale && c.scale.y) || 1);
          const rot = Number(c.rotation || 0);
          ctx2d.translate(x, y);
          ctx2d.rotate(rot);
          ctx2d.scale(sx, sy);
          ctx2d.fillRect(-10, -10, 20, 20);
          ctx2d.restore();
        }
      }
    }

    if (!app) {
      app = {
        stage: PIXI && typeof PIXI.Container === "function" ? new PIXI.Container() : { children: [] },
        ticker: {
          autoStart: false,
          stop() {},
        },
        renderer: {
          render(stage) {
            renderFallback2d(stage);
          },
        },
        view: null,
      };
    } else if (!app.stage) {
      app.stage = PIXI && typeof PIXI.Container === "function" ? new PIXI.Container() : { children: [] };
    }

    if (!app.ticker) {
      app.ticker = {
        autoStart: false,
        stop() {},
      };
    } else {
      app.ticker.autoStart = false;
      if (typeof app.ticker.stop === "function") {
        app.ticker.stop();
      }
    }

    try {
      viewEl = app.canvas || app.view;
    } catch (_e) {
      viewEl = null;
    }
    if (!viewEl && typeof document !== "undefined" && typeof document.createElement === "function") {
      viewEl = document.createElement("canvas");
      viewEl.width = width;
      viewEl.height = height;
      viewEl.className = "edopi-pixi-canvas";
      try {
        app.view = viewEl;
      } catch (_e) {
        // PixiJS v8 defines `view` as a getter-only property before async init()
      }
    }
    app.edopiCanvas = viewEl;
    if (container && viewEl && typeof container.appendChild === "function") {
      container.appendChild(viewEl);
    }

    if (typeof setupFn === "function") {
      setupFn(app, ctx);
    }

    function step(frame, stepCtx) {
      const activeCtx = stepCtx || ctx;
      if (app.ticker && typeof app.ticker.stop === "function") {
        app.ticker.stop();
      }
      if (typeof onFrameFn === "function") {
        onFrameFn(app, frame, activeCtx);
      }
      let hasRenderer = false;
      try {
        hasRenderer = !!(app.renderer && typeof app.renderer.render === "function");
      } catch (_e) {
        hasRenderer = false;
      }
      if (hasRenderer) {
        app.renderer.render(app.stage);
      } else if (app.stage && Array.isArray(app.stage.children) && app.stage.children.length > 0) {
        renderFallback2d(app.stage);
      }
    }

    if (ctx && typeof ctx.registerAdapterStep === "function") {
      ctx.registerAdapterStep(step);
    }

    return {
      app,
      step,
    };
  }

  const EDOPI = (typeof window !== "undefined" && window.EDOPI) || (root && root.EDOPI);
  if (EDOPI && EDOPI.adapters) {
    EDOPI.adapters.usePixi = usePixi;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = usePixi;
  }
})(typeof globalThis !== "undefined" ? globalThis : typeof window !== "undefined" ? window : this);

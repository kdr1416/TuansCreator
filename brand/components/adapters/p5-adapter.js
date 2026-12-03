/**
 * EDOPI p5.js Opt-in Deterministic Adapter — v0.1 (candidate)
 * Locks p.randomSeed(seed), p.noiseSeed(seed), p.noLoop(), and resets p.randomSeed(seed + f) before onFrameFn.
 */
(function (root) {
  "use strict";

  // Offline guard (2026-11-21): p5 v2 fetches Friendly-Error translation JSON when the
  // library loads (./<lang>.json, then cdn.jsdelivr.net). Renders must not touch the
  // network, so answer only those two URLs with an empty table. Load this adapter
  // BEFORE p5.min.js for the guard to take effect. Other requests pass through.
  if (typeof window !== "undefined" && typeof window.fetch === "function" && !window.__edopiP5FetchGuard) {
    const nativeFetch = window.fetch.bind(window);
    const isP5Translation = (url) =>
      /cdn\.jsdelivr\.net\/npm\/p5@[^/]+\/translations\//.test(url) || /^\.\/[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)*\.json$/.test(url);
    window.__edopiP5FetchGuard = true;
    window.fetch = function (input, init) {
      const url = typeof input === "string" ? input : (input && input.url) || "";
      if (isP5Translation(url) && typeof Response === "function") {
        return Promise.resolve(new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } }));
      }
      return nativeFetch(input, init);
    };
  }

  function resolveElement(target) {
    if (!target) return null;
    if (typeof target === "string" && typeof document !== "undefined" && document.querySelector) {
      return document.querySelector(target);
    }
    return target;
  }

  function getP5Lib() {
    if (typeof window !== "undefined" && window.p5) return window.p5;
    if (root && root.p5) return root.p5;
    return null;
  }

  function useP5(containerOrSelector, options = {}, setupFn, onFrameFn, ctx) {
    if (typeof options === "function") {
      ctx = onFrameFn;
      onFrameFn = setupFn;
      setupFn = options;
      options = {};
    }

    const container = resolveElement(containerOrSelector);
    const P5 = getP5Lib();
    const seed = Number((options && options.seed) !== undefined ? options.seed : 1337);

    let instance = null;
    if (typeof P5 === "function") {
      try { P5.disableFriendlyErrors = true; } catch (_e) { /* silence FES console output */ }
      try {
        instance = new P5(function (p) {
          p.setup = function () {
            if (typeof p.randomSeed === "function") p.randomSeed(seed);
            if (typeof p.noiseSeed === "function") p.noiseSeed(seed);
            if (typeof p.noLoop === "function") p.noLoop();
            if (typeof setupFn === "function") {
              setupFn(p, ctx);
            }
          };
        }, container || undefined);
      } catch (_e) {
        instance = null;
      }
    }

    if (!instance) {
      let canvasEl = null;
      let ctx2d = null;
      if (typeof document !== "undefined" && typeof document.createElement === "function") {
        canvasEl = document.createElement("canvas");
        canvasEl.width = 540;
        canvasEl.height = 960;
        canvasEl.className = "edopi-p5-canvas";
        if (typeof canvasEl.getContext === "function") {
          ctx2d = canvasEl.getContext("2d");
        }
        if (container && typeof container.appendChild === "function") {
          container.appendChild(canvasEl);
        }
      }
      instance = {
        _seed: seed,
        _noiseSeed: seed,
        _looping: false,
        _rngState: seed >>> 0,
        canvas: canvasEl,
        width: 540,
        height: 960,
        createCanvas(w, h) {
          this.width = Number(w) || 540;
          this.height = Number(h) || 960;
          if (canvasEl) {
            canvasEl.width = this.width;
            canvasEl.height = this.height;
          }
          return canvasEl;
        },
        randomSeed(s) {
          this._seed = Number(s) || 0;
          this._rngState = (this._seed ^ 0x9e3779b9) >>> 0;
        },
        noiseSeed(s) {
          this._noiseSeed = Number(s) || 0;
        },
        noLoop() {
          this._looping = false;
        },
        random(min, max) {
          let x = this._rngState || 1;
          x ^= x << 13;
          x ^= x >>> 17;
          x ^= x << 5;
          this._rngState = x >>> 0;
          const u = (this._rngState % 1000000) / 1000000;
          if (min === undefined) return u;
          if (max === undefined) return u * Number(min);
          return Number(min) + u * (Number(max) - Number(min));
        },
        noise(x, y = 0, z = 0) {
          const n = Math.sin(x * 12.9898 + y * 78.233 + z * 37.719 + this._noiseSeed) * 43758.5453;
          return n - Math.floor(n);
        },
        clear() {
          if (ctx2d && typeof ctx2d.clearRect === "function") {
            ctx2d.clearRect(0, 0, this.width, this.height);
          }
        },
        background(c) {
          if (ctx2d && typeof ctx2d.fillRect === "function") {
            ctx2d.fillStyle = String(c);
            ctx2d.fillRect(0, 0, this.width, this.height);
          }
        },
        fill(c) {
          if (ctx2d) ctx2d.fillStyle = String(c);
        },
        stroke(c) {
          if (ctx2d) ctx2d.strokeStyle = String(c);
        },
        noStroke() {
          if (ctx2d) ctx2d.strokeStyle = "transparent";
        },
        noFill() {
          if (ctx2d) ctx2d.fillStyle = "transparent";
        },
        circle(x, y, d) {
          if (ctx2d && typeof ctx2d.beginPath === "function") {
            ctx2d.beginPath();
            ctx2d.arc(Number(x) || 0, Number(y) || 0, (Number(d) || 0) / 2, 0, Math.PI * 2);
            ctx2d.fill();
          }
        },
        ellipse(x, y, w, h) {
          this.circle(x, y, w || h);
        },
      };
      instance.randomSeed(seed);
      instance.noiseSeed(seed);
      instance.noLoop();
      if (typeof setupFn === "function") {
        setupFn(instance, ctx);
      }
    }

    function step(frame, stepCtx) {
      const activeCtx = stepCtx || ctx;
      const f = Number(frame) || 0;
      if (instance) {
        if (typeof instance.noLoop === "function") instance.noLoop();
        if (typeof instance.randomSeed === "function") instance.randomSeed(seed + f);
        if (typeof instance.noiseSeed === "function") instance.noiseSeed(seed);
      }
      if (typeof onFrameFn === "function") {
        onFrameFn(instance, f, activeCtx);
      }
    }

    if (ctx && typeof ctx.registerAdapterStep === "function") {
      ctx.registerAdapterStep(step);
    }

    return {
      p5: instance,
      seed,
      step,
    };
  }

  const EDOPI = (typeof window !== "undefined" && window.EDOPI) || (root && root.EDOPI);
  if (EDOPI && EDOPI.adapters) {
    EDOPI.adapters.useP5 = useP5;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = useP5;
  }
})(typeof globalThis !== "undefined" ? globalThis : typeof window !== "undefined" ? window : this);

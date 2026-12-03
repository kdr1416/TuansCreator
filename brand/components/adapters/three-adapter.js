/**
 * EDOPI Three.js Opt-in Deterministic Adapter — v0.1 (candidate)
 * Creates THREE.WebGLRenderer({ preserveDrawingBuffer: true, antialias: true }),
 * never calls requestAnimationFrame, and renders deterministically via renderer.render(scene, camera).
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

  function getThreeLib() {
    if (typeof window !== "undefined" && window.THREE) return window.THREE;
    if (root && root.THREE) return root.THREE;
    return null;
  }

  function useThree(containerOrSelector, options = {}, setupFn, onFrameFn, ctx) {
    if (typeof options === "function") {
      ctx = onFrameFn;
      onFrameFn = setupFn;
      setupFn = options;
      options = {};
    }

    const container = resolveElement(containerOrSelector);
    const THREE = getThreeLib();
    const width = Number((options && options.width) || 1080);
    const height = Number((options && options.height) || 1920);

    let renderer;
    let scene;
    let camera;

    if (THREE && typeof THREE.Scene === "function") {
      scene = new THREE.Scene();
      camera = new THREE.PerspectiveCamera(45, width / Math.max(1, height), 0.1, 1000);
      if (typeof THREE.WebGLRenderer === "function") {
        try {
          renderer = new THREE.WebGLRenderer(
            Object.assign(
              {
                preserveDrawingBuffer: true,
                antialias: true,
                alpha: true,
              },
              options || {}
            )
          );
          if (typeof renderer.setSize === "function") {
            renderer.setSize(width, height);
          }
        } catch (_e) {
          renderer = null;
        }
      }
    }

    if (!renderer) {
      let fallbackCanvas = null;
      if (typeof document !== "undefined" && typeof document.createElement === "function") {
        fallbackCanvas = document.createElement("canvas");
        fallbackCanvas.width = width;
        fallbackCanvas.height = height;
        fallbackCanvas.className = "edopi-three-canvas";
      }
      renderer = {
        preserveDrawingBuffer: true,
        antialias: true,
        domElement: fallbackCanvas,
        setSize(w, h) {
          if (this.domElement) {
            this.domElement.width = w;
            this.domElement.height = h;
          }
        },
        render(scn, cam) {
          if (this.domElement && typeof this.domElement.getContext === "function") {
            const ctx2d = this.domElement.getContext("2d");
            if (ctx2d && typeof ctx2d.clearRect === "function") {
              ctx2d.clearRect(0, 0, width, height);
              const children = (scn && scn.children) || [];
              for (let i = 0; i < children.length; i += 1) {
                const obj = children[i];
                if (obj && typeof ctx2d.fillRect === "function") {
                  ctx2d.save();
                  const rx = Number((obj.rotation && obj.rotation.x) || 0);
                  const ry = Number((obj.rotation && obj.rotation.y) || 0);
                  const rz = Number((obj.rotation && obj.rotation.z) || 0);
                  const px = Number((obj.position && obj.position.x) || 0);
                  const py = Number((obj.position && obj.position.y) || 0);
                  const pz = Number((obj.position && obj.position.z) || 0);
                  const cz = Number((cam && cam.position && cam.position.z) || 5);
                  ctx2d.translate(width / 2 + px * 50, height / 2 - py * 50);
                  ctx2d.rotate(rx + ry + rz);
                  const scale = Math.max(0.1, 5 / Math.max(0.5, cz - pz));
                  ctx2d.scale(scale, scale);
                  ctx2d.fillRect(-20, -20, 40, 40);
                  ctx2d.restore();
                }
              }
            }
          }
        },
      };
      if (!scene) scene = { children: [] };
      if (!camera) camera = { position: { x: 0, y: 0, z: 5 }, rotation: { x: 0, y: 0, z: 0 } };
    }

    if (container && renderer.domElement && typeof container.appendChild === "function") {
      container.appendChild(renderer.domElement);
    }

    const bundle = { THREE, renderer, scene, camera };
    if (typeof setupFn === "function") {
      setupFn(bundle, ctx);
    }

    function step(frame, stepCtx) {
      const activeCtx = stepCtx || ctx;
      if (typeof onFrameFn === "function") {
        onFrameFn(bundle, frame, activeCtx);
      }
      if (renderer && typeof renderer.render === "function") {
        renderer.render(scene, camera);
      }
    }

    if (ctx && typeof ctx.registerAdapterStep === "function") {
      ctx.registerAdapterStep(step);
    }

    return {
      renderer,
      scene,
      camera,
      step,
    };
  }

  const EDOPI = (typeof window !== "undefined" && window.EDOPI) || (root && root.EDOPI);
  if (EDOPI && EDOPI.adapters) {
    EDOPI.adapters.useThree = useThree;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = useThree;
  }
})(typeof globalThis !== "undefined" ? globalThis : typeof window !== "undefined" ? window : this);

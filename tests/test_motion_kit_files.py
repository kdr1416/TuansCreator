import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class MotionKitFilesTest(unittest.TestCase):
    def test_component_files_and_local_dependencies_exist(self):
        required_files = [
            ROOT / "package.json",
            ROOT / "brand/components/edopi-tokens.css",
            ROOT / "brand/components/edopi-motion-kit.js",
            ROOT / "brand/components/adapters/paper-adapter.js",
            ROOT / "brand/components/adapters/pixi-adapter.js",
            ROOT / "brand/components/adapters/three-adapter.js",
            ROOT / "brand/components/adapters/p5-adapter.js",
        ]
        for path in required_files:
            self.assertTrue(path.is_file(), f"Missing required file: {path}")

        pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        deps = pkg.get("dependencies", {})
        for lib in ("gsap", "paper", "pixi.js", "three", "p5"):
            self.assertIn(lib, deps, f"Missing dependency in package.json: {lib}")
            self.assertTrue(
                (ROOT / "node_modules" / lib).is_dir(),
                f"Missing installed node_modules/{lib}",
            )

    def test_edopi_tokens_css_has_wcag_palette_fonts_and_classes(self):
        css = (ROOT / "brand/components/edopi-tokens.css").read_text(encoding="utf-8")
        expected_tokens = {
            "--bg-top": "#F4FAF6",
            "--bg-bottom": "#E3F3EA",
            "--primary": "#1B8556",
            "--primary-light": "#2BA874",
            "--primary-dark": "#0F4D36",
            "--accent": "#F5A524",
            "--text-muted": "#3F5A4E",
            "--surface": "#FFFFFF",
            "--photo-surface": "#F3FAF6",
            # Layout v2 (Owner 2026-11-21): caption 340px from bottom, sides 108px.
            "--safe-top": "200px",
            "--safe-bottom": "556px",
            "--safe-left": "108px",
            "--safe-right": "108px",
            "--caption-bottom": "340px",
            "--block-gap": "48px",
        }
        for name, val in expected_tokens.items():
            self.assertIn(f"{name}: {val};", css)

        self.assertIn("@font-face", css)
        self.assertIn("Barlow-Regular.ttf", css)
        self.assertIn("Barlow-Bold.ttf", css)
        self.assertIn("1080px", css)
        self.assertIn("1920px", css)

        for cls in (
            ".edopi-scene",
            ".edopi-camera-rig",
            ".edopi-press-card",
            ".edopi-evidence-media",
            ".edopi-schematic-stage",
            ".edopi-clinical-metric",
            ".edopi-caption-bar",
        ):
            self.assertIn(cls, css)

    def test_brand_json_preserves_m1_compatibility_and_kit_candidate_metadata(self):
        brand_data = json.loads((ROOT / "brand/brand.json").read_text(encoding="utf-8"))
        for key in ("id", "name", "version", "style", "tokens", "components", "fonts", "assets"):
            self.assertIn(key, brand_data)
        self.assertEqual(brand_data["id"], "edopi-health")
        self.assertEqual(brand_data["version"], "0.1.0")
        self.assertEqual(brand_data["components"], "components")
        self.assertIn("kit", brand_data)
        self.assertEqual(brand_data["kit"]["version"], "0.1-candidate")
        self.assertEqual(brand_data["kit"]["status"], "candidate")
        self.assertIn("components/edopi-tokens.css", brand_data["kit"]["files"])
        self.assertIn("components/edopi-motion-kit.js", brand_data["kit"]["files"])

        proc = subprocess.run(
            [sys.executable, "-B", "-m", "harness.context", "--episode", "tai-kham", "--json"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        ctx = json.loads(proc.stdout)
        self.assertEqual([w for w in ctx["warnings"] if "version differs" not in w], [])  # old episodes keep their pin
        self.assertEqual(ctx["brand_id"], "edopi-health")

    def test_strict_lazy_loading_boundary_in_core_kit(self):
        kit_src = (ROOT / "brand/components/edopi-motion-kit.js").read_text(encoding="utf-8")
        for forbidden in (
            'require("paper")',
            'require("pixi.js")',
            'require("three")',
            'require("p5")',
            "from 'paper'",
            "from 'pixi.js'",
            "from 'three'",
            "from 'p5'",
            "paper-adapter.js",
            "pixi-adapter.js",
            "three-adapter.js",
            "p5-adapter.js",
        ):
            self.assertNotIn(forbidden, kit_src)

    def test_motion_kit_runtime_math_lifecycle_blocks_and_adapters_via_node(self):
        node_script = r"""
const assert = require("assert");
const path = require("path");

// Minimal deterministic DOM mock for Node verification
class MockElement {
  constructor(tagName) {
    this.tagName = String(tagName || "DIV").toUpperCase();
    this.className = "";
    this.attributes = {};
    this.dataset = {};
    this.style = {};
    this.children = [];
    this.textContent = "";
    this._innerHTML = "";
    this.parentNode = null;
  }
  set innerHTML(val) {
    this._innerHTML = String(val);
  }
  get innerHTML() {
    return this._innerHTML;
  }
  setAttribute(name, value) {
    const strVal = String(value);
    this.attributes[name] = strVal;
    if (name.startsWith("data-")) {
      const camel = name
        .slice(5)
        .replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      this.dataset[camel] = strVal;
    }
  }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name]
      : null;
  }
  appendChild(child) {
    if (child) {
      child.parentNode = this;
      this.children.push(child);
    }
    return child;
  }
  querySelector(selector) {
    for (const child of this.children) {
      if (matches(child, selector)) return child;
      if (child.querySelector) {
        const found = child.querySelector(selector);
        if (found) return found;
      }
    }
    return null;
  }
  querySelectorAll(selector) {
    const out = [];
    for (const child of this.children) {
      if (matches(child, selector)) out.push(child);
      if (child.querySelectorAll) {
        out.push(...child.querySelectorAll(selector));
      }
    }
    return out;
  }
  getTotalLength() {
    return 200;
  }
}

function matches(el, selector) {
  if (!el || !selector) return false;
  if (selector.startsWith(".")) {
    const cls = selector.slice(1);
    return (el.className || "").split(/\s+/).includes(cls);
  }
  if (selector.startsWith("#")) {
    return el.getAttribute && el.getAttribute("id") === selector.slice(1);
  }
  return el.tagName === selector.toUpperCase();
}

const mainEl = new MockElement("main");
mainEl.className = "edopi-scene";
const rigEl = new MockElement("div");
rigEl.className = "edopi-camera-rig";
mainEl.appendChild(rigEl);

global.window = global;
global.document = {
  createElement(tag) {
    return new MockElement(tag);
  },
  createElementNS(_ns, tag) {
    return new MockElement(tag);
  },
  querySelector(sel) {
    if (sel === "main" || sel === ".edopi-scene") return mainEl;
    return mainEl.querySelector(sel);
  },
};

const EDOPI = require(path.resolve("brand/components/edopi-motion-kit.js"));
assert.strictEqual(EDOPI.version, "0.1-candidate");
assert.strictEqual(EDOPI.status, "candidate");
assert.strictEqual(global.window.EDOPI, EDOPI);

// Strict lazy boundary: adapters object starts empty
assert.deepStrictEqual(Object.keys(EDOPI.adapters), []);

// Math functions
assert.strictEqual(EDOPI.math.clamp01(-0.5), 0);
assert.strictEqual(EDOPI.math.clamp01(1.5), 1);
assert.strictEqual(EDOPI.math.clamp01(0.25), 0.25);
assert.strictEqual(EDOPI.math.smoothOut(0), 0);
assert.strictEqual(EDOPI.math.smoothOut(1), 1);
assert.ok(EDOPI.math.smoothOut(0.5) > 0.5);
assert.strictEqual(EDOPI.math.gentleInOut(0), 0);
assert.ok(Math.abs(EDOPI.math.gentleInOut(0.5) - 0.5) < 1e-6);
assert.strictEqual(EDOPI.math.gentleInOut(1), 1);
assert.strictEqual(EDOPI.math.atFrame(10, 20, 40), 0);
assert.strictEqual(EDOPI.math.atFrame(40, 20, 40), 1);
assert.ok(EDOPI.math.stagger(25, 10, 30, 0, 6) > EDOPI.math.stagger(25, 10, 30, 1, 6));

// Traceable Blocks
// 1. clinicalMetric
assert.throws(
  () => EDOPI.blocks.clinicalMetric({ label: "BI-RADS", value: "3" }),
  /CLAIM_ID_REQUIRED/
);
assert.throws(
  () => EDOPI.blocks.clinicalMetric({ claimId: "C01", label: "Size", value: "13", countUp: true }),
  /NO_COUNT_UP_ALLOWED/
);
const metric = EDOPI.blocks.clinicalMetric({
  claimId: "C03",
  voiceCueId: "S03_Q1",
  label: "Kich thuoc",
  value: "13",
  unit: "mm",
  sublabel: "Sieu am",
  source: "FACTS.md",
});
assert.strictEqual(metric.getAttribute("data-claim-id"), "C03");
assert.strictEqual(metric.getAttribute("data-voice-cue-id"), "S03_Q1");
assert.strictEqual(metric.getAttribute("data-metric-value"), "13 mm");
metric.reveal(0.4);
assert.ok(metric.style.clipPath.includes("inset(0 60% 0 0 round 24px)"));
assert.strictEqual(metric.getAttribute("data-metric-value"), "13 mm");

// 2. pressCard
assert.throws(
  () => EDOPI.blocks.pressCard({ headline: "Test" }),
  /CLAIM_ID_REQUIRED/
);
const card = EDOPI.blocks.pressCard({
  claimId: "C01",
  assetId: "A0",
  voiceCueId: "S01_Q1",
  url: "https://vnexpress.net",
  outlet: "VnExpress",
  headline: "Tai kham",
  excerpt: "Theo bai viet...",
  highlightPhrase: "Tai kham",
});
assert.strictEqual(card.getAttribute("data-claim-id"), "C01");
assert.strictEqual(card.getAttribute("data-asset-id"), "A0");
assert.strictEqual(card.getAttribute("data-voice-cue-id"), "S01_Q1");
card.setHighlight(0.75);

// 3. evidenceMedia (including small crop <= 120px scale clamp)
assert.throws(
  () => EDOPI.blocks.evidenceMedia({ src: "test.png" }),
  /ASSET_ID_REQUIRED/
);
const mediaClamped = EDOPI.blocks.evidenceMedia({
  assetId: "F04",
  voiceCueId: "S03_Q2",
  src: "placeholder.png",
  naturalCropSize: [96, 86],
  displayBox: { width: 240, height: 215 },
  caption: "Crop nho",
  sourceLabel: "Nguon",
  maxScale: 1.5,
});
assert.strictEqual(mediaClamped.getAttribute("data-asset-id"), "F04");
assert.strictEqual(mediaClamped.getAttribute("data-voice-cue-id"), "S03_Q2");
assert.strictEqual(mediaClamped.getAttribute("data-scale-factor"), "2.50");
assert.strictEqual(mediaClamped.getAttribute("data-scale-clamped"), "true");

// 4. schematicStage
const schematic = EDOPI.blocks.schematicStage({
  claimId: "C03",
  voiceCueId: "S03_Q1",
  title: "So do minh hoa",
  svgContent: "<svg></svg>",
});
assert.strictEqual(schematic.getAttribute("data-claim-id"), "C03");
assert.strictEqual(schematic.getAttribute("data-voice-cue-id"), "S03_Q1");
// D-2026-11-22-02: no label by default; a label appears only when passed explicitly.
assert.strictEqual(schematic.querySelector(".edopi-schematic-badge"), null);
const labelled = EDOPI.blocks.schematicStage({ claimId: "C03", badge: "Hình minh hoạ", svgContent: "<svg></svg>" });
assert.ok(labelled.querySelector(".edopi-schematic-badge").textContent.includes("Hình minh hoạ"));

// 5. captionBar
assert.throws(
  () => EDOPI.blocks.captionBar({ segments: [{ text: "bad", startFrame: 0, endFrame: 30 }] }),
  /CLAIM_ID_REQUIRED|VOICE_CUE_ID_REQUIRED/
);
const captions = EDOPI.blocks.captionBar({
  segments: [
    { voiceCueId: "S03_Q1", claimId: "C03", text: "Doan 1", startFrame: 0, endFrame: 45 },
    { voiceCueId: "S03_Q2", claimId: "C04", text: "Doan 2", startFrame: 45, endFrame: 90 },
  ],
});
captions.atFrame(20);
assert.strictEqual(captions.getAttribute("data-active-claim-id"), "C03");
assert.strictEqual(captions.getAttribute("data-active-voice-cue-id"), "S03_Q1");
captions.atFrame(60);
assert.strictEqual(captions.getAttribute("data-active-claim-id"), "C04");
assert.strictEqual(captions.getAttribute("data-active-voice-cue-id"), "S03_Q2");

// Scene lifecycle & deterministic seek
let lastSeenFrame = -1;
const strokeTarget = new MockElement("path");
const pulseTarget = new MockElement("circle");
const scene = EDOPI.createScene({
  compositionId: "s03-test",
  rootSelector: "main",
  fps: 30,
  durationFrames: 135,
  cues: {
    S03_Q1: [15, 75],
    S03_Q2: { startFrame: 75, endFrame: 105 },
  },
  onFrame(frame, ctx) {
    lastSeenFrame = frame;
    const p1 = ctx.cueProgress("S03_Q1");
    ctx.camera.panTo({ x: 10 * p1, y: -5 * p1, scale: 1 + 0.05 * p1, rotateZ: 0 });
    ctx.drawStroke(strokeTarget, p1);
    ctx.radarPulse(pulseTarget, frame, { periodFrames: 45 });
  },
});

assert.ok(global.window.__timelines && global.window.__timelines["s03-test"]);
assert.strictEqual(typeof global.window.__edopiSeek, "function");
global.window.__edopiSeek(45);
assert.strictEqual(lastSeenFrame, 45);
const transformAt45 = rigEl.style.transform;
const dashOffsetAt45 = strokeTarget.style.strokeDashoffset;
const pulseRadiusAt45 = pulseTarget.getAttribute("r");

// Seek elsewhere and back to 45 -> must be 100% identical
scene.seek(120);
assert.strictEqual(lastSeenFrame, 120);
scene.seek(45);
assert.strictEqual(rigEl.style.transform, transformAt45);
assert.strictEqual(strokeTarget.style.strokeDashoffset, dashOffsetAt45);
assert.strictEqual(pulseTarget.getAttribute("r"), pulseRadiusAt45);

// Load 4 opt-in adapters and verify registration & deterministic frame hooks
require(path.resolve("brand/components/adapters/paper-adapter.js"));
require(path.resolve("brand/components/adapters/pixi-adapter.js"));
require(path.resolve("brand/components/adapters/three-adapter.js"));
require(path.resolve("brand/components/adapters/p5-adapter.js"));

assert.strictEqual(typeof EDOPI.adapters.usePaper, "function");
assert.strictEqual(typeof EDOPI.adapters.usePixi, "function");
assert.strictEqual(typeof EDOPI.adapters.useThree, "function");
assert.strictEqual(typeof EDOPI.adapters.useP5, "function");

let paperFrame = -1;
let pixiFrame = -1;
let threeFrame = -1;
let p5Frame = -1;
let p5SeedAtFrame = -1;

const paperRes = scene.ctx.usePaper(
  "main",
  (scope) => {
    assert.strictEqual(scope.view.autoUpdate, false);
  },
  (_scope, f) => {
    paperFrame = f;
  }
);
const pixiRes = scene.ctx.usePixi(
  "main",
  { width: 1080, height: 1920 },
  (app) => {
    assert.strictEqual(app.ticker.autoStart, false);
  },
  (_app, f) => {
    pixiFrame = f;
  }
);
const threeRes = scene.ctx.useThree(
  "main",
  { width: 1080, height: 1920 },
  ({ renderer }) => {
    assert.strictEqual(renderer.preserveDrawingBuffer, true);
  },
  (_bundle, f) => {
    threeFrame = f;
  }
);
const p5Res = scene.ctx.useP5(
  "main",
  { seed: 2026 },
  (p) => {
    assert.strictEqual(p._seed, 2026);
  },
  (p, f) => {
    p5Frame = f;
    p5SeedAtFrame = p._seed;
  }
);

scene.seek(33);
assert.strictEqual(paperFrame, 33);
assert.strictEqual(pixiFrame, 33);
assert.strictEqual(threeFrame, 33);
assert.strictEqual(p5Frame, 33);
assert.strictEqual(p5SeedAtFrame, 2026 + 33);
""";
        proc = subprocess.run(
            ["node", "-e", node_script],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime verification failed:\n{proc.stderr}\n{proc.stdout}")


if __name__ == "__main__":
    unittest.main()

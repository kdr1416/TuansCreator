"""Tests for static scene linter (tools.lint_scene) and good/bad fixture suite."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.lint_scene import lint_scene


ROOT = Path(__file__).resolve().parents[1]
FIXTURES_DIR = ROOT / "tests" / "fixtures" / "lint_scene"


class LintSceneTest(unittest.TestCase):
    def test_good_core_scene_passes_with_zero_blockers_and_warnings(self):
        result = lint_scene(
            FIXTURES_DIR / "good_core_scene",
            episode_id="tai-kham",
            scene_id="S03",
        )
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["sceneId"], "S03")
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["warnings"], [])
        self.assertIn("index.html", result["scannedFiles"])
        self.assertIn("cues.json", result["scannedFiles"])

    def test_good_adapter_scene_passes_with_opt_in_adapter(self):
        result = lint_scene(
            FIXTURES_DIR / "good_adapter_scene",
            episode_id="tai-kham",
            scene_id="S03",
        )
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["warnings"], [])

    def test_bad_missing_claim_trace_flags_claim_asset_and_cue_violations(self):
        result = lint_scene(
            FIXTURES_DIR / "bad_missing_claim_trace",
            episode_id="tai-kham",
            scene_id="S03",
        )
        self.assertEqual(result["status"], "blocked")
        codes = [b["code"] for b in result["blockers"]]
        self.assertIn("CLAIM_ID_TRACE", codes)
        details = " | ".join(b["detail"] for b in result["blockers"] if b["code"] == "CLAIM_ID_TRACE")
        # Must flag missing/invalid claimId, mismatched metric value ("15 × 12 mm" vs C05 "13 × 12 mm"),
        # invalid assetId, and missing voiceCueId in cues.json
        self.assertIn("15", details)
        self.assertIn("A99", details)
        self.assertIn("S03_MISSING_CUE", details)

    def test_bad_count_up_and_raw_raf_flags_count_up_and_deterministic_adapter_violations(self):
        result = lint_scene(
            FIXTURES_DIR / "bad_count_up_and_raw_raf",
            episode_id="tai-kham",
            scene_id="S03",
        )
        self.assertEqual(result["status"], "blocked")
        codes = {b["code"] for b in result["blockers"]}
        self.assertIn("NO_COUNT_UP_OR_RAW_COUNTER", codes)
        self.assertIn("DETERMINISTIC_ADAPTER_ONLY", codes)

    def test_bad_vendor_false_positive_check_ignores_node_modules_and_vendor_files(self):
        result = lint_scene(
            FIXTURES_DIR / "bad_vendor_false_positive_check",
            episode_id="tai-kham",
            scene_id="S03",
        )
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["warnings"], [])
        for scanned in result["scannedFiles"]:
            self.assertNotIn("node_modules", scanned)
            self.assertNotIn("fake-lib", scanned)

    def test_kit_import_required_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene_dir = Path(tmp)
            (scene_dir / "index.html").write_text(
                "<!doctype html><html><body><div>No kit imported</div></body></html>",
                encoding="utf-8",
            )
            (scene_dir / "cues.json").write_text(
                json.dumps({"sceneId": "S03", "fps": 30, "durationFrames": 150, "holdStartFrame": 115, "holdFrames": 35, "cues": []}),
                encoding="utf-8",
            )
            result = lint_scene(scene_dir, episode_id="tai-kham", scene_id="S03")
            self.assertEqual(result["status"], "blocked")
            codes = {b["code"] for b in result["blockers"]}
            self.assertIn("KIT_IMPORT_REQUIRED", codes)

    def test_schematic_badge_and_source_rule_for_unbadged_svg_and_small_crop_scale(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene_dir = Path(tmp)
            (scene_dir / "index.html").write_text(
                """<!doctype html>
<html>
<head>
  <link rel="stylesheet" href="/brand/components/edopi-tokens.css">
  <script src="/brand/components/edopi-motion-kit.js"></script>
</head>
<body>
  <main class="edopi-scene">
    <div class="edopi-camera-rig">
      <svg id="raw-anatomy" viewBox="0 0 100 100"><path d="M0 0 L50 50"/></svg>
    </div>
  </main>
  <script>
    const media = EDOPI.blocks.evidenceMedia({
      assetId: "A1",
      voiceCueId: "S03_CUE_METRIC_01",
      naturalCropSize: [84, 64],
      displayBox: { width: 200, height: 150 },
      maxScale: 2.0
    });
    const metric = EDOPI.blocks.clinicalMetric({
      claimId: "C05",
      voiceCueId: "S03_CUE_METRIC_01",
      label: "Kich thuoc",
      value: "13 × 12",
      unit: "mm"
    });
    EDOPI.createScene({
      compositionId: "s03",
      fps: 30,
      durationFrames: 150,
      onFrame(frame, ctx) {
        ctx.camera.panTo({ x: 0, y: 0, scale: 1 });
      }
    });
  </script>
</body>
</html>""",
                encoding="utf-8",
            )
            (scene_dir / "cues.json").write_text(
                json.dumps(
                    {
                        "sceneId": "S03",
                        "fps": 30,
                        "durationFrames": 150,
                        "holdStartFrame": 110,
                        "holdFrames": 40,
                        "cues": [
                            {
                                "voiceCueId": "S03_CUE_METRIC_01",
                                "claimId": "C05",
                                "kind": "medical_metric",
                                "startFrame": 60,
                                "endFrame": 110,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = lint_scene(scene_dir, episode_id="tai-kham", scene_id="S03")
            self.assertEqual(result["status"], "blocked")
            schematic_blockers = [b for b in result["blockers"] if b["code"] == "SCHEMATIC_BADGE_AND_SOURCE"]
            self.assertGreaterEqual(len(schematic_blockers), 2)

    def test_hold_duration_check_blocks_short_hold_and_respects_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene_dir = Path(tmp)
            # Keep the inline cue in sync with this test's cues.json (CUE_SINGLE_SOURCE).
            (scene_dir / "index.html").write_text(
                (FIXTURES_DIR / "good_core_scene" / "index.html")
                .read_text(encoding="utf-8")
                .replace("S03_CUE_METRIC_01: { startFrame: 83, endFrame: 145 }", "S03_CUE_METRIC_01: { startFrame: 70, endFrame: 110 }"),
                encoding="utf-8",
            )
            (scene_dir / "cues.json").write_text(
                json.dumps(
                    {
                        "sceneId": "S03",
                        "fps": 30,
                        "durationFrames": 130,
                        "holdStartFrame": 110,
                        "holdFrames": 20,
                        "cues": [
                            {
                                "voiceCueId": "S03_CUE_METRIC_01",
                                "claimId": "C05",
                                "kind": "medical_metric",
                                "startFrame": 70,
                                "endFrame": 110,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = lint_scene(scene_dir, episode_id="tai-kham", scene_id="S03")
            self.assertEqual(result["status"], "blocked")
            self.assertIn("HOLD_DURATION_CHECK", {b["code"] for b in result["blockers"]})

            # Now test with valid override in episode.json
            ep_json = Path(tmp) / "episode_override.json"
            ep_json.write_text(
                json.dumps(
                    {
                        "id": "tai-kham",
                        "overrides": [
                            {
                                "rule": "HOLD_DURATION_CHECK",
                                "scene": "S03",
                                "reason": "Fast cut transition approved for test",
                                "approved_by": "owner",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            overridden = lint_scene(
                scene_dir,
                episode_id="tai-kham",
                scene_id="S03",
                episode_path=ep_json,
            )
            self.assertEqual(overridden["status"], "pass")
            self.assertNotIn("HOLD_DURATION_CHECK", {b["code"] for b in overridden["blockers"]})

    def test_multi_layer_choreography_warning_strict_and_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene_dir = Path(tmp)
            # Only 1 visual/motion mechanism used: clinicalMetric
            (scene_dir / "index.html").write_text(
                """<!doctype html>
<html>
<head>
  <link rel="stylesheet" href="/brand/components/edopi-tokens.css">
  <script src="/brand/components/edopi-motion-kit.js"></script>
</head>
<body>
  <main class="edopi-scene"><div class="edopi-camera-rig"></div></main>
  <script>
    const metric = EDOPI.blocks.clinicalMetric({
      claimId: "C05",
      voiceCueId: "S03_CUE_METRIC_01",
      label: "Kich thuoc",
      value: "13 × 12",
      unit: "mm"
    });
    EDOPI.createScene({
      compositionId: "s03-single",
      fps: 30,
      durationFrames: 180,
      onFrame(frame) {
        metric.reveal(1);
      }
    });
  </script>
</body>
</html>""",
                encoding="utf-8",
            )
            (scene_dir / "cues.json").write_text(
                (FIXTURES_DIR / "good_core_scene" / "cues.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )

            # Default mode -> warning, status "pass_with_warnings"
            res_default = lint_scene(scene_dir, episode_id="tai-kham", scene_id="S03", strict=False)
            self.assertEqual(res_default["status"], "pass_with_warnings")
            self.assertEqual(res_default["blockers"], [])
            self.assertIn("MULTI_LAYER_CHOREOGRAPHY", {w["code"] for w in res_default["warnings"]})

            # Strict mode -> blocker, status "blocked"
            res_strict = lint_scene(scene_dir, episode_id="tai-kham", scene_id="S03", strict=True)
            self.assertEqual(res_strict["status"], "blocked")
            self.assertIn("MULTI_LAYER_CHOREOGRAPHY", {b["code"] for b in res_strict["blockers"]})

            # With override -> cleared in both default and strict mode
            ep_json = Path(tmp) / "episode_override.json"
            ep_json.write_text(
                json.dumps(
                    {
                        "id": "tai-kham",
                        "overrides": [
                            {
                                "rule": "MULTI_LAYER_CHOREOGRAPHY",
                                "scene": "S03",
                                "reason": "Minimal single-card breather scene",
                                "approved_by": "owner",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            res_override = lint_scene(
                scene_dir,
                episode_id="tai-kham",
                scene_id="S03",
                episode_path=ep_json,
                strict=True,
            )
            self.assertEqual(res_override["status"], "pass")
            self.assertEqual(res_override["blockers"], [])
            self.assertEqual(res_override["warnings"], [])

    def test_cli_exit_codes_0_and_2(self):
        good_proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "tools.lint_scene",
                "--episode",
                "tai-kham",
                "--scene",
                "S03",
                "--scene-dir",
                str(FIXTURES_DIR / "good_core_scene"),
                "--json",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(good_proc.returncode, 0, good_proc.stderr)
        good_payload = json.loads(good_proc.stdout)
        self.assertEqual(good_payload["blockers"], [])
        # Without playwright (.venv) the runtime part is skipped with a warning
        self.assertEqual([w for w in good_payload["warnings"] if w["code"] != "RUNTIME_CHECK_SKIPPED"], [])

        bad_proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "tools.lint_scene",
                "--episode",
                "tai-kham",
                "--scene",
                "S03",
                "--scene-dir",
                str(FIXTURES_DIR / "bad_missing_claim_trace"),
                "--json",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(bad_proc.returncode, 2, bad_proc.stderr)
        bad_payload = json.loads(bad_proc.stdout)
        self.assertEqual(bad_payload["status"], "blocked")



def _write_scene(tmp: Path, html: str, cues: dict) -> Path:
    (tmp / "index.html").write_text(html, encoding="utf-8")
    (tmp / "cues.json").write_text(json.dumps(cues), encoding="utf-8")
    return tmp


_KIT_HEAD = (
    '<link rel="stylesheet" href="/brand/components/edopi-tokens.css" />'
    '<script src="/brand/components/edopi-motion-kit.js"></script>'
)
_CUES = {
    "sceneId": "S03", "fps": 30, "durationFrames": 150, "holdStartFrame": 115, "holdFrames": 35,
    "cues": [{"voiceCueId": "S03_CUE_METRIC", "claimId": "C05", "startFrame": 60, "endFrame": 108}],
}


class LintSceneNewRulesTest(unittest.TestCase):
    """Rules added 2026-11-21: frame-driven numbers, cue single source, caption length."""

    def _lint(self, html: str, cues: dict | None = None) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            d = _write_scene(Path(tmp), html, cues or _CUES)
            return lint_scene(d, episode_id="tai-kham", scene_id="S03")

    def test_running_counter_text_is_blocked(self):
        html = _KIT_HEAD + "<script>EDOPI.createScene({onFrame(frame){ let clearedCount=0;" \
            " tag.textContent = `Đang kiểm tra (${clearedCount}/8)`; }});</script>"
        codes = {b["code"] for b in self._lint(html)["blockers"]}
        self.assertIn("NO_COUNT_UP_OR_RAW_COUNTER", codes)

    def test_canvas_number_from_progress_is_blocked(self):
        html = _KIT_HEAD + "<script>EDOPI.createScene({onFrame(frame){ const pMetric=0.5;" \
            " g.fillText(`${Math.round(13 * pMetric)} mm`, 0, 0); }});</script>"
        codes = {b["code"] for b in self._lint(html)["blockers"]}
        self.assertIn("NO_COUNT_UP_OR_RAW_COUNTER", codes)

    def test_single_fixed_number_is_allowed(self):
        html = _KIT_HEAD + "<script>EDOPI.createScene({onFrame(frame){" \
            ' tag.textContent = "8 mẫu"; g.fillText("13 mm", 0, 0); }});</script>'
        codes = {b["code"] for b in self._lint(html)["blockers"]}
        self.assertNotIn("NO_COUNT_UP_OR_RAW_COUNTER", codes)

    def test_inline_cue_mismatch_is_blocked(self):
        html = _KIT_HEAD + "<script>EDOPI.createScene({cues:{" \
            " S03_CUE_METRIC: { startFrame: 65, endFrame: 108 } }});</script>"
        result = self._lint(html)
        self.assertIn("CUE_SINGLE_SOURCE", {b["code"] for b in result["blockers"]})

    def test_caption_before_voice_cue_is_blocked(self):
        html = _KIT_HEAD + '<script>EDOPI.blocks.captionBar({segments:[{ voiceCueId: "S03_CUE_METRIC",' \
            ' claimId: "C05", text: "x", startFrame: 0, endFrame: 149 }]}); EDOPI.createScene({});</script>'
        result = self._lint(html)
        self.assertIn("CUE_SINGLE_SOURCE", {b["code"] for b in result["blockers"]})

    def test_stale_cues_js_is_blocked_and_fresh_passes(self):
        from tools.build_cues import build

        html = _KIT_HEAD + '<script src="cues.js"></script><script>EDOPI.createScene({});</script>'
        with tempfile.TemporaryDirectory() as tmp:
            d = _write_scene(Path(tmp), html, _CUES)
            build(d)
            fresh = lint_scene(d, episode_id="tai-kham", scene_id="S03")
            self.assertNotIn("CUE_SINGLE_SOURCE", {b["code"] for b in fresh["blockers"]})
            changed = dict(_CUES, holdFrames=40)
            (d / "cues.json").write_text(json.dumps(changed), encoding="utf-8")
            stale = lint_scene(d, episode_id="tai-kham", scene_id="S03")
            self.assertIn("CUE_SINGLE_SOURCE", {b["code"] for b in stale["blockers"]})

    def test_short_caption_span_warns(self):
        cues = dict(_CUES, cues=[
            {"voiceCueId": "S03_CUE_A", "claimId": "C05", "startFrame": 0, "endFrame": 40},
            {"voiceCueId": "S03_CUE_B", "claimId": "C05", "startFrame": 45, "endFrame": 108},
        ])
        result = self._lint(_KIT_HEAD + "<script>EDOPI.createScene({});</script>", cues)
        self.assertIn("CAPTION_MIN_DURATION", {w["code"] for w in result["warnings"]})



class LintEvidenceVideoTest(unittest.TestCase):
    """evidenceVideo rules (2026-11-22)."""

    def _lint(self, js: str, scene: str = "S01") -> dict:
        cues = {"sceneId": scene, "fps": 30, "durationFrames": 150, "holdStartFrame": 120, "holdFrames": 30,
                "cues": [{"voiceCueId": f"{scene}_CUE_A", "claimId": "C01", "startFrame": 0, "endFrame": 120}]}
        html = _KIT_HEAD + "<script>" + js + " EDOPI.createScene({});</script>"
        with tempfile.TemporaryDirectory() as tmp:
            d = _write_scene(Path(tmp), html, cues)
            return lint_scene(d, episode_id="tai-kham", scene_id=scene)

    def test_unknown_video_asset_is_blocked(self):
        r = self._lint('EDOPI.blocks.evidenceVideo({ assetId: "R99", src: "x.webm", naturalSize: [1920, 1080] });')
        self.assertIn("CLAIM_ID_TRACE", {b["code"] for b in r["blockers"]})

    def test_self_playing_video_is_blocked(self):
        r = self._lint('const v = document.querySelector("video"); v.play();')
        self.assertIn("DETERMINISTIC_ADAPTER_ONLY", {b["code"] for b in r["blockers"]})

    def test_video_asset_for_other_scene_is_blocked(self):
        r = self._lint('EDOPI.blocks.evidenceVideo({ assetId: "R01", src: "x.webm", naturalSize: [2046, 1080] });', scene="S03")
        details = " ".join(b["detail"] for b in r["blockers"])
        self.assertIn("not registered for scene S03", details)


if __name__ == "__main__":
    unittest.main()

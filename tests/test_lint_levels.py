"""Each taste rule has a level (off / warn / block) in rules.json or the style file."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tools.lint_edit as lint_edit_module
import tools.lint_scene as lint_scene_module
from test_lint_edit import LintEditFixture
from tools.lint_scene import lint_scene
from videocreator_harness.profile import check_levels


def write_rules(root: Path, profile: str, rules: dict, style: dict | None = None) -> None:
    folder = root / "core" / "profiles" / profile
    (folder / "styles").mkdir(parents=True, exist_ok=True)
    (folder / "rules.json").write_text(json.dumps(rules), encoding="utf-8")
    if style is not None:
        (folder / "styles" / "thu.json").write_text(json.dumps({"extends": profile, **style}), encoding="utf-8")


class LintEditLevelsTest(LintEditFixture, unittest.TestCase):
    def lint(self, levels: dict, style: dict | None = None, mutate=None, **options):
        write_rules(self.dir, "footage-edit", {"levels": levels}, style)
        if style is not None:
            (self.dir / "episode.json").write_text(
                json.dumps({"profile": "footage-edit", "style": "thu"}), encoding="utf-8")

        def change(edit):
            edit["sfx"] = [{"id": "A", "assetId": "B1", "segment": "E01", "start": 0.5},
                           {"id": "B", "assetId": "B1", "segment": "E01", "start": 0.8}]
            if mutate:
                mutate(edit)

        with mock.patch.object(lint_edit_module, "ROOT", self.dir):
            return self.run_lint(change, **options)

    def test_default_level_blocks_sfx_gap(self):
        self.assertIn("SFX_GAP", self.codes(self.lint({})))

    def test_level_off_hides_code(self):
        result = self.lint({"SFX_GAP": "off"})
        self.assertEqual(result["status"], "pass", result)

    def test_level_warn_moves_to_warnings(self):
        result = self.lint({"SFX_GAP": "warn"})
        self.assertIn("SFX_GAP", self.codes(result, "warnings"))
        self.assertEqual(result["status"], "pass_with_warnings", result)

    def test_level_wins_over_strict(self):
        self.assertIn("SFX_GAP", self.codes(self.lint({"SFX_GAP": "warn"}, strict=True), "warnings"))

    def test_level_block_promotes_warning(self):
        result = self.lint({"BROLL_HOLD": "block"}, mutate=lambda e: e["overlays"][1].pop("holdSec"))
        self.assertIn("BROLL_HOLD", self.codes(result))

    def test_blocking_a_taste_rule_keeps_the_planner_running(self):
        def change(edit):
            edit["segments"][0].update({"in": 1.25, "out": 1.62, "text": "tôi là"})
            edit["overlays"] = [{"id": "O3", "type": "text", "segment": "E02", "say": "siêu âm", "text": "Siêu âm"}]
        result = self.lint({"MIN_SEGMENT": "block", "SFX_GAP": "off"}, mutate=change)
        self.assertIn("MIN_SEGMENT", self.codes(result))
        self.assertNotIn("OVERLAY_RANGE", self.codes(result), result)

    def test_style_level_beats_profile(self):
        result = self.lint({"SFX_GAP": "off"}, style={"levels": {"SFX_GAP": "block"}})
        self.assertIn("SFX_GAP", self.codes(result))

    def test_bad_levels_are_reported(self):
        self.assertIn("PROFILE_RULES_INVALID", self.codes(self.lint({"CLAIM_ID_TRACE": "off"})))
        self.assertIn("INVALID_STYLE", self.codes(self.lint({}, style={"levels": {"CLAIM_ID_TRACE": "off"}})))


class CheckLevelsTest(unittest.TestCase):
    def test_lock_cannot_be_levelled(self):
        for code in ("CLAIM_ID_TRACE", "FLICKER_RATE", "EDIT_SCHEMA", "KHONG_CO"):
            self.assertIn(code, check_levels({"levels": {code: "off"}}, "footage-edit"))

    def test_unknown_level_is_rejected(self):
        self.assertIn("SFX_GAP", check_levels({"levels": {"SFX_GAP": "tat"}}, "footage-edit"))
        self.assertIsNotNone(check_levels({"levels": ["SFX_GAP"]}, "footage-edit"))
        self.assertIsNone(check_levels({}, "footage-edit"))


class LintSceneLevelsTest(unittest.TestCase):
    def lint(self, levels: dict):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_rules(root, "explainer", {"levels": levels})
            scene = root / "S03"
            scene.mkdir()
            (scene / "scene.js").write_text("const x = 1;", encoding="utf-8")
            (scene / "cues.json").write_text(json.dumps(
                {"sceneId": "S03", "fps": 30, "durationFrames": 130, "holdStartFrame": 120, "holdFrames": 10,
                 "cues": []}), encoding="utf-8")
            with mock.patch.object(lint_scene_module, "ROOT", root):
                return lint_scene(scene, episode_id="x", scene_id="S03", runtime=False)

    def test_lint_scene_uses_levels(self):
        def codes(result, kind):
            return {i["code"] for i in result[kind]}
        self.assertIn("HOLD_DURATION_CHECK", codes(self.lint({}), "blockers"))
        off = self.lint({"HOLD_DURATION_CHECK": "off"})
        self.assertNotIn("HOLD_DURATION_CHECK", codes(off, "blockers") | codes(off, "warnings"))
        self.assertIn("HOLD_DURATION_CHECK", codes(self.lint({"HOLD_DURATION_CHECK": "warn"}), "warnings"))
        self.assertIn("MULTI_LAYER_CHOREOGRAPHY",
                      codes(self.lint({"MULTI_LAYER_CHOREOGRAPHY": "block"}), "blockers"))


if __name__ == "__main__":
    unittest.main()

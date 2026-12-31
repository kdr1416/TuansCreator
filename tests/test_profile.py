import json
import tempfile
import unittest
from pathlib import Path

from tools.lint_scene import lint_scene
from videocreator_harness.profile import (DEFAULT_PROFILE, HARD_LINT_RULES, PROFILES, load_profile_rules,
                                          load_style_rules, read_profile)

ROOT = Path(__file__).resolve().parents[1]
TRIALS = ROOT / "episodes/tai-kham/review/kit-v01-trials"
TAI_KHAM_SCENES = (
    "S01-hook", "S02-evidence", "S03-metric", "S04-classification", "S05-biopsy",
    "S06-ct", "S07-schematic-surgery", "S08-timeline", "S09-cta",
)


class ReadProfileTest(unittest.TestCase):
    def write(self, folder, data):
        path = Path(folder) / "episode.json"
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return path

    def test_missing_file_or_field_defaults_to_explainer(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(read_profile(Path(folder) / "episode.json"), ("explainer", None))
            self.assertEqual(read_profile(self.write(folder, {"id": "x"})), ("explainer", None))
        self.assertEqual(DEFAULT_PROFILE, "explainer")

    def test_accepts_both_profiles(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in PROFILES:
                self.assertEqual(read_profile(self.write(folder, {"profile": name})), (name, None))

    def test_unknown_or_broken_file_falls_back_with_error(self):
        with tempfile.TemporaryDirectory() as folder:
            profile, error = read_profile(self.write(folder, {"profile": "vlog"}))
            self.assertEqual(profile, "explainer")
            self.assertIn("vlog", error)
            profile, error = read_profile(self.write(folder, "{not json"))
            self.assertEqual(profile, "explainer")
            self.assertTrue(error)

    def test_tai_kham_declares_explainer(self):
        self.assertEqual(read_profile(ROOT / "episodes/tai-kham/episode.json"), ("explainer", None))


class LintProfileTest(unittest.TestCase):
    def test_invalid_profile_blocks_lint(self):
        with tempfile.TemporaryDirectory() as folder:
            episode = Path(folder) / "episode.json"
            episode.write_text(json.dumps({"profile": "vlog"}), encoding="utf-8")
            result = lint_scene(TRIALS / "S09-cta", episode_id="tai-kham", episode_path=episode)
            self.assertIn("INVALID_PROFILE", [item["code"] for item in result["blockers"]])


@unittest.skipUnless(TRIALS.is_dir(), "tai-kham scenes not present")
class TaiKhamRegressionTest(unittest.TestCase):
    """Adding profiles must not change the tai-kham result: 9 scenes pass with no blockers."""

    def test_nine_scenes_still_pass_as_explainer(self):
        for name in TAI_KHAM_SCENES:
            with self.subTest(scene=name):
                result = lint_scene(TRIALS / name, episode_id="tai-kham")
                self.assertEqual(result["profile"], "explainer")
                self.assertEqual(result["blockers"], [])
                self.assertEqual(result["status"], "pass")


class ProfileDocsTest(unittest.TestCase):
    """Each profile has its workflow and style doc; shared docs stay under 12,000 characters."""

    def test_profile_docs_exist(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                self.assertTrue((ROOT / "core/profiles" / name / "PROFILE.md").is_file())
                self.assertTrue((ROOT / "brand/styles" / f"{name}.md").is_file())

    def test_profiles_share_five_headings(self):
        for path in sorted((ROOT / "core/profiles").glob("*/PROFILE.md")):
            with self.subTest(profile=path.parent.name):
                headings = [line[3:] for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]
                self.assertEqual(headings, ["Dùng khi nào", "Quy trình theo cổng", "Công cụ dựng", "Kiểm tra", "Trạng thái"])

    def test_docs_stay_under_size_limit(self):
        docs = [ROOT / "core/WORKFLOW.md", ROOT / "core/rules/workflow.md", ROOT / "brand/STYLE.md"]
        docs += sorted((ROOT / "core/profiles").glob("*/PROFILE.md")) + sorted((ROOT / "brand/styles").glob("*.md"))
        for path in docs:
            with self.subTest(doc=path.relative_to(ROOT).as_posix()):
                self.assertLess(len(path.read_text(encoding="utf-8")), 12000)


class ProfileRulesTest(unittest.TestCase):
    def test_explainer_keeps_every_rule_and_footage_edit_drops_hold(self):
        explainer, error = load_profile_rules(ROOT, "explainer")
        self.assertIsNone(error)
        self.assertEqual(explainer["lint_scene"]["disabled"], [])
        footage, error = load_profile_rules(ROOT, "footage-edit")
        self.assertIsNone(error)
        self.assertIn("HOLD_DURATION_CHECK", footage["lint_scene"]["disabled"])
        self.assertFalse(HARD_LINT_RULES.intersection(footage["lint_scene"]["disabled"]))

    def test_hard_rules_cannot_be_disabled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "core/profiles/explainer/rules.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"lint_scene": {"disabled": ["CLAIM_ID_TRACE"]}}), encoding="utf-8")
            rules, error = load_profile_rules(Path(folder), "explainer")
            self.assertEqual(rules, {})
            self.assertIn("CLAIM_ID_TRACE", error)

    def test_style_effects_are_a_known_list(self):
        rules, error = load_style_rules(ROOT, "footage-edit-punchy", "footage-edit")
        self.assertIsNone(error)
        self.assertIn("invert", rules["effects"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "core/profiles/footage-edit/styles/x.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"extends": "footage-edit", "effects": ["strobe"]}), encoding="utf-8")
            self.assertIn("effects", load_style_rules(Path(folder), "x", "footage-edit")[1])

    def test_footage_edit_profile_skips_hold_rule_in_lint_scene(self):
        with tempfile.TemporaryDirectory() as folder:
            scene = Path(folder) / "scene"
            scene.mkdir()
            for name in ("index.html", "cues.js", "cues.json"):
                (scene / name).write_bytes((TRIALS / "S06-ct" / name).read_bytes())
            cues = json.loads((scene / "cues.json").read_text(encoding="utf-8"))
            cues.update(holdFrames=6, holdStartFrame=cues["durationFrames"] - 6)
            (scene / "cues.json").write_text(json.dumps(cues), encoding="utf-8")
            episode = Path(folder) / "episode.json"
            episode.write_text(json.dumps({"profile": "explainer"}), encoding="utf-8")
            explainer = lint_scene(scene, episode_id="tai-kham", episode_path=episode)
            self.assertIn("HOLD_DURATION_CHECK", [b["code"] for b in explainer["blockers"]])
            episode.write_text(json.dumps({"profile": "footage-edit"}), encoding="utf-8")
            footage = lint_scene(scene, episode_id="tai-kham", episode_path=episode)
            self.assertNotIn("HOLD_DURATION_CHECK", [b["code"] for b in footage["blockers"]])
            self.assertIn("HOLD_DURATION_CHECK", footage["disabledRules"])


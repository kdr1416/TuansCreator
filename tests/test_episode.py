import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from videocreator_harness.episode import load_episode


ROOT = Path(__file__).resolve().parents[1]


class EpisodeFixture:
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.registration_path = self.root / "harness/episodes/tai-kham.json"
        self.registration_path.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "harness/episodes/tai-kham.json", self.registration_path)
        for name in (
            "review/scenes.json", "review/claims.csv", "review/assets.csv",
            "review/voicestudio/huong-dan-9-doan.txt", "review/SKILL-TRIALS.md",
            "review/KIEM-TOAN-WORKFLOW.md",
            "docs/harness/README.md",
        ):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path)

    def edit_json(self, path, edit):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        edit(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class EpisodeTest(EpisodeFixture, unittest.TestCase):
    def test_loads_nine_scenes_and_historical_s03(self):
        episode = load_episode(self.root, "tai-kham")
        self.assertEqual(episode.diagnostics, ())
        self.assertEqual(episode.data["script_revision"], "VS-09-r1")
        self.assertEqual(len(episode.scenes), 9)
        self.assertEqual(episode.history[0]["scene"], "S03")
        self.assertEqual(episode.history[0]["revisions"], ["v4", "v5"])
        self.assertIn("count-up", episode.history[1]["detail"])
        self.assertEqual(len(episode.trials), 4)
        self.assertEqual(set(episode.trials.values()), {"not_run"})

    def test_reports_duplicate_and_broken_references(self):
        def corrupt(data):
            data["scenes"][0]["claim_ids"].append("MISSING")
            data["scenes"].append(data["scenes"][0])
        self.edit_json(self.root / "review/scenes.json", corrupt)
        errors = {d.code for d in load_episode(self.root, "tai-kham").diagnostics}
        self.assertEqual(errors, {"duplicate_id", "unknown_reference"})

    def test_rejects_unknown_record_version(self):
        self.edit_json(self.registration_path, lambda data: data.update(version=999))
        episode = load_episode(self.root, "tai-kham")
        self.assertEqual(episode.diagnostics[0].code, "unsupported_version")
        self.assertFalse(episode.scenes)

    def test_preserves_active_and_archived_distinction(self):
        archive = self.root / "review/archive/piper/master.wav"
        archive.parent.mkdir(parents=True)
        archive.write_bytes(b"historical")
        episode = load_episode(self.root, "tai-kham")
        # The archived Piper master must never be picked up as the active master.
        self.assertNotEqual(episode.data["voice_master"], "archive/piper/master.wav")
        self.assertEqual(episode.history[2]["evidence"], "review/archive/piper/README.md")

    def test_only_approved_rule_entries_are_fingerprinted(self):
        file = self.root / "brand/components/title.html"
        file.parent.mkdir(parents=True)
        file.write_bytes(b"approved")
        expected = hashlib.sha256(b"approved").hexdigest()
        self.edit_json(self.registration_path, lambda data: data["rules"]["files"].append({
            "path": "rules/components/title.html", "status": "approved",  # old registrations keep their rules/ paths
            "sha256": expected, "actions": ["prototype"],
        }))
        rules = {rule.path: rule for rule in load_episode(self.root, "tai-kham").rules}
        self.assertEqual(rules["brand/components/title.html"].fingerprint, expected)
        self.assertIsNone(rules["brand/STYLE.md"].fingerprint)
        self.assertEqual(rules["brand/STYLE.md"].finding, "missing")

    def test_reports_asset_parent_cycles(self):
        ledger = self.root / "review/assets.csv"
        source = ledger.read_text(encoding="utf-8")
        ledger.write_text(source.replace('"A0","","', '"A0","A1","', 1), encoding="utf-8")
        errors = {d.code for d in load_episode(self.root, "tai-kham").diagnostics}
        self.assertIn("cyclic_reference", errors)

    def test_invalid_source_pointer_does_not_escape_validation(self):
        self.edit_json(self.registration_path, lambda data: data["sources"].update(scenes=123))
        episode = load_episode(self.root, "tai-kham")
        self.assertEqual(episode.sources, {})
        self.assertEqual(episode.diagnostics[0].code, "invalid_source")

    def test_rejects_duplicate_json_keys(self):
        scene_path = self.root / "review/scenes.json"
        content = scene_path.read_text(encoding="utf-8")
        scene_path.write_text(content.replace("{", '{"script_revision":"other",', 1), encoding="utf-8")
        issue = load_episode(self.root, "tai-kham").diagnostics[0]
        self.assertEqual(issue.source, "review/scenes.json")
        self.assertIn("duplicate JSON key", issue.detail)


class EpisodeProfileTest(EpisodeFixture, unittest.TestCase):
    def test_profile_defaults_to_explainer_without_episode_json(self):
        episode = load_episode(self.root, "tai-kham")
        self.assertEqual(episode.profile, "explainer")
        self.assertNotIn("invalid_profile", [item.code for item in episode.diagnostics])

    def test_reads_and_validates_profile(self):
        path = self.root / "episodes/tai-kham/episode.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"profile": "footage-edit"}), encoding="utf-8")
        self.assertEqual(load_episode(self.root, "tai-kham").profile, "footage-edit")
        path.write_text(json.dumps({"profile": "vlog"}), encoding="utf-8")
        episode = load_episode(self.root, "tai-kham")
        self.assertEqual(episode.profile, "explainer")
        self.assertIn("invalid_profile", [item.code for item in episode.diagnostics])


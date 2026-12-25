import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from videocreator_harness.episode import load_episode
from videocreator_harness.policy import evaluate

ROOT = Path(__file__).resolve().parents[1]
TIMING_CODES = {"edit_missing", "edit_approval_stale", "edit_scope_mismatch", "transcript_missing", "transcript_stale"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class FootageTimingTest(unittest.TestCase):
    """official-timing for footage-edit approves transcript + edit.json instead of a voice master."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("harness/episodes/tai-kham.json", "review/scenes.json", "review/claims.csv",
                     "review/assets.csv", "review/SKILL-TRIALS.md", "review/KIEM-TOAN-WORKFLOW.md"):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, self.root / name)
        self.ep = self.root / "episodes/tai-kham"
        (self.ep / "source").mkdir(parents=True)
        (self.ep / "episode.json").write_text(json.dumps({"profile": "footage-edit"}), encoding="utf-8")
        self.evidence = "review/KIEM-TOAN-WORKFLOW.md"

    def write_edit(self, clip="R03", revision="E-01"):
        (self.ep / "source/transcript.json").write_text(json.dumps({"clips": {clip: {"duration": 5, "words": []}}}),
                                                        encoding="utf-8")
        (self.ep / "edit.json").write_text(json.dumps({
            "revision": revision, "transcript": "source/transcript.json",
            "segments": [{"id": "E01", "clip": clip, "in": 0, "out": 2, "text": "", "noClaimReason": "test"}],
        }), encoding="utf-8")

    def approve(self):
        registration = self.root / "harness/episodes/tai-kham.json"
        data = json.loads(registration.read_text(encoding="utf-8-sig"))
        data["edit_decision"] = {"path": "episodes/tai-kham/edit.json", "revision": "E-01", "status": "approved",
                                 "sha256": sha(self.ep / "edit.json"), "evidence": self.evidence}
        data["transcript_decision"] = {"path": "episodes/tai-kham/source/transcript.json", "status": "approved",
                                       "sha256": sha(self.ep / "source/transcript.json"), "evidence": self.evidence}
        registration.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def check(self):
        episode = load_episode(self.root, "tai-kham")
        self.assertEqual(episode.profile, "footage-edit")
        result = evaluate(episode, "official-timing", None)
        return {d.code for d in result.blockers}, {d.code for d in result.warnings}

    def test_missing_edit_blocks_without_voice_master_checks(self):
        blockers, _ = self.check()
        self.assertIn("edit_missing", blockers)
        self.assertFalse({c for c in blockers if c.startswith("voice_master") or c == "script_approval_stale"})

    def test_approved_transcript_and_edit_clear_timing(self):
        self.write_edit()
        self.approve()
        blockers, warnings = self.check()
        self.assertFalse(TIMING_CODES & blockers, blockers)
        self.assertNotIn("consent_evidence_missing", warnings)

    def test_claims_may_point_at_edit_segments(self):
        claims = self.root / "review/claims.csv"
        rows = claims.read_text(encoding="utf-8-sig")
        first = rows.splitlines()[1].split(",")[1]
        claims.write_text(rows.replace(f",{first},", ",E01,", 1), encoding="utf-8")
        details = lambda: [d.detail for d in load_episode(self.root, "tai-kham").diagnostics]
        self.assertTrue(any("→ E01" in d for d in details()))
        self.write_edit()
        self.assertFalse(any("→ E01" in d for d in details()))

    def test_changes_after_approval_are_stale(self):
        self.write_edit()
        self.approve()
        (self.ep / "edit.json").write_text((self.ep / "edit.json").read_text() + " ", encoding="utf-8")
        self.assertIn("edit_approval_stale", self.check()[0])
        self.write_edit(revision="E-02")
        self.assertIn("edit_approval_stale", self.check()[0])

    def test_transcript_must_match_approval(self):
        self.write_edit()
        self.approve()
        (self.ep / "source/transcript.json").write_text('{"clips": {}}', encoding="utf-8")
        self.assertIn("transcript_stale", self.check()[0])
        (self.ep / "source/transcript.json").unlink()
        self.assertIn("transcript_missing", self.check()[0])

    def test_clip_without_consent_evidence_warns(self):
        self.write_edit(clip="A0")
        self.approve()
        self.assertIn("consent_evidence_missing", self.check()[1])

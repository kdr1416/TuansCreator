import csv
import hashlib
import json
import sys
import unittest
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # also runs as tests.test_policy
from test_episode import ROOT, EpisodeFixture
from videocreator_harness.episode import fingerprint_fields, load_episode
from videocreator_harness.policy import evaluate


class PolicyTest(EpisodeFixture, unittest.TestCase):
    def check(self, action, scope=None, **options):
        return evaluate(load_episode(self.root, "tai-kham"), action, scope, **options)

    def test_timing_requires_approved_master(self):
        # tai-kham now has an approved master; remove it here to test the gate itself.
        self.edit_json(self.root / "review/scenes.json", lambda data: data.update(voice_master=None))
        self.edit_json(self.registration_path, lambda data: data.update(voice_decision={}))
        result = self.check("official-timing")
        self.assertEqual(result.eligibility, "blocked")
        self.assertIn("voice_master_missing", {item.code for item in result.blockers})
        self.assertNotEqual(self.check("inspect").eligibility, "blocked")

    def test_authorized_prototype_with_neutral_placeholders(self):
        result = self.check("prototype", "s03-hyperframes-4s5")
        self.assertEqual(result.eligibility, "eligible_with_warnings")
        self.assertIn("placeholder_in_use", {item.code for item in result.warnings})
        self.assertIn("candidate_rule_missing", {item.code for item in result.warnings})

    def test_uncleared_asset_is_not_replaced_implicitly(self):
        result = self.check("prototype", "s03-hyperframes-4s5", asset_ids=("A1",))
        self.assertEqual(result.eligibility, "blocked")
        self.assertTrue(any(item.code == "asset_use_blocked" and "F02" in item.detail
                            for item in result.blockers))

    def test_selected_master_bytes_must_match_approval(self):
        voice = self.root / "review/master.wav"
        voice.write_bytes(b"reviewed")
        self.edit_json(self.root / "review/scenes.json", lambda data: data.update(voice_master="master.wav"))
        self.edit_json(self.registration_path, lambda data: data.update(voice_decision={
            "path": "review/master.wav", "revision": "VS-09-r1",
            "sha256": hashlib.sha256(b"reviewed").hexdigest(), "status": "approved",
            "evidence": "review/KIEM-TOAN-WORKFLOW.md",
        }))
        self.assertNotEqual(self.check("official-timing").eligibility, "blocked")
        self.assertIn("voice_scope_mismatch", {
            item.code for item in self.check("official-timing", "different-variant").blockers
        })
        voice.write_bytes(b"new bytes under the same name")
        self.assertIn("voice_master_stale", {item.code for item in self.check("official-timing").blockers})

    def test_historical_approval_does_not_allow_new_work(self):
        self.assertIn("authorization_missing", {d.code for d in self.check("prototype", "S03").blockers})
        self.assertIn("engine_trial_needed", {d.code for d in self.check("remotion-trial").blockers})
        self.assertIn("final_execution_unavailable", {d.code for d in self.check("final-render").blockers})

    def test_candidate_and_approved_rule_scopes(self):
        path = self.root / "brand/components/title.html"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"first")
        self.edit_json(self.registration_path, lambda data: data["rules"]["files"].append({
            "path": "brand/components/title.html", "status": "candidate",
        }))
        path.write_bytes(b"changed")
        self.assertEqual(self.check("prototype", "s03-hyperframes-4s5").eligibility, "eligible_with_warnings")
        self.edit_json(self.registration_path, lambda data: data["rules"]["files"][-1].update({
            "status": "approved", "sha256": hashlib.sha256(b"first").hexdigest(),
            "actions": ["prototype"],
        }))
        self.assertIn("approved_rule_mismatch", {
            d.code for d in self.check("prototype", "s03-hyperframes-4s5").blockers
        })
        self.assertFalse(self.check("inspect").blockers)

    def test_conflicting_authorization_is_blocked(self):
        self.edit_json(self.registration_path, lambda data: data["authorizations"].append({
            "action": "prototype", "scope": "s03-hyperframes-4s5",
            "status": "pending",
        }))
        self.assertIn("authorization_conflict", {
            d.code for d in self.check("prototype", "s03-hyperframes-4s5").blockers
        })

    def test_incomplete_engine_trial_does_not_open_remotion(self):
        path = self.root / "review/trial.json"
        path.write_text(json.dumps({
            "episode": "tai-kham", "result": "fail", "failure_kind": "engine_checklist",
            "criteria": {"vietnamese-font": {"result": "fail", "evidence": "review/scenes.json"}},
        }), encoding="utf-8")
        self.edit_json(self.registration_path, lambda data: data["trials"].update(
            {"hyperframes-s03": "review/trial.json"}
        ))
        self.assertIn("engine_trial_needed", {d.code for d in self.check("remotion-trial").blockers})

    def test_stale_review_authorization_does_not_open_preview(self):
        self.edit_json(self.registration_path, lambda data: data["authorizations"][0].update(revision="other"))
        self.assertIn("authorization_unverified", {
            d.code for d in self.check("prototype", "s03-hyperframes-4s5").blockers
        })

    def test_same_revision_scene_edit_invalidates_prototype_approval(self):
        self.edit_json(self.root / "review/scenes.json", lambda data: data["scenes"][2].update(
            on_screen="changed within the same revision"
        ))
        self.assertIn("authorization_unverified", {
            d.code for d in self.check("prototype", "s03-hyperframes-4s5").blockers
        })

    def test_explicit_cleared_fallback_preview_reports_substitution(self):
        self.clear_f02_for("preview")
        episode = load_episode(self.root, "tai-kham")
        self.edit_json(self.registration_path, lambda data: data["authorizations"].append({
            "action": "preview", "scope": "fallback-review", "status": "approved",
            "revision": "VS-09-r1", "scene": "S03", "reviewer_role": "owner",
            "date": "2026-11-20", "evidence": "review/KIEM-TOAN-WORKFLOW.md",
            "scene_sha256": fingerprint_fields(episode.scenes["S03"]),
        }))
        result = self.check("preview", "fallback-review", asset_ids=("F02",))
        self.assertFalse(result.blockers)
        self.assertIn("fallback_in_use", {d.code for d in result.warnings})

    def test_missing_ignored_spike_output_does_not_block_other_actions(self):
        destination = self.root / "review/trials/s03-hyperframes-4s5.json"
        destination.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "review/trials/s03-hyperframes-4s5.json", destination)
        result = self.check("prototype", "s03-hyperframes-4s5")
        self.assertIn("invalid_spike", {d.code for d in result.warnings})
        self.assertEqual(result.eligibility, "eligible_with_warnings")

    def test_archived_master_is_rejected_even_if_listed_as_approved(self):
        voice = self.root / "review/archive/piper/master.wav"
        voice.parent.mkdir(parents=True)
        voice.write_bytes(b"archived")
        self.edit_json(self.root / "review/scenes.json", lambda data: data.update(
            voice_master="archive/piper/master.wav"
        ))
        self.edit_json(self.registration_path, lambda data: data.update(voice_decision={
            "path": "review/archive/piper/master.wav", "revision": "VS-09-r1",
            "sha256": hashlib.sha256(b"archived").hexdigest(), "status": "approved",
            "evidence": "review/KIEM-TOAN-WORKFLOW.md",
        }))
        self.assertIn("voice_master_stale", {d.code for d in self.check("official-timing").blockers})

    def clear_f02_for(self, action):
        ledger = self.root / "review/assets.csv"
        with ledger.open(newline="", encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            if row["asset_id"] == "F02":
                row.update(rights_status="cleared", rights_evidence="owner-evidence", use_scope=action)
        with ledger.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    def test_placeholder_only_scope_rejects_even_cleared_assets(self):
        self.clear_f02_for("prototype")
        result = self.check("prototype", "s03-hyperframes-4s5", asset_ids=("F02",))
        self.assertEqual({d.code for d in result.blockers}, {"placeholder_only_scope"})

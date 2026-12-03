import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.lint_edit import lint_edit, normalize

ROOT = Path(__file__).resolve().parents[1]
WORDS = [  # faster-whisper style: leading spaces, seconds in the source clip
    (" Xin", 0.50, 0.70), (" chào,", 0.70, 1.00), (" tôi", 1.30, 1.45), (" là", 1.45, 1.60),
    (" bác", 1.60, 1.85), (" sĩ.", 1.85, 2.20), (" Hãy", 3.00, 3.20), (" siêu", 3.20, 3.50),
    (" âm", 3.50, 3.70), (" tuyến", 3.70, 4.00), (" vú", 4.00, 4.20), (" định", 4.20, 4.50),
    (" kỳ.", 4.50, 4.90),
]
CLAIMS = '"claim_id","medical_status","legal_status"\n"C01","approved","approved"\n"C02","pending","approved"\n'
ASSETS = ('"asset_id","rights_status","privacy_status","scene_ids"\n'
          '"V1","cleared","cleared","E01"\n"B1","cleared","not_applicable","E02"\n"B2","uncleared","pending","E02"\n')


class LintEditFixture:
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit"}), encoding="utf-8")
        (self.dir / "claims.csv").write_text("﻿" + CLAIMS, encoding="utf-8")
        (self.dir / "assets.csv").write_text("﻿" + ASSETS, encoding="utf-8")
        (self.dir / "source").mkdir()
        (self.dir / "source/transcript.json").write_text(json.dumps({"clips": {"V1": {
            "duration": 6.0, "words": [{"word": w, "start": a, "end": b} for w, a, b in WORDS]}}},
            ensure_ascii=False), encoding="utf-8")
        self.edit = {
            "transcript": "source/transcript.json",
            "segments": [
                {"id": "E01", "clip": "V1", "in": 0.4, "out": 2.3, "text": "Xin chào, tôi là bác sĩ.",
                 "noClaimReason": "lời chào"},
                {"id": "E02", "clip": "V1", "in": 2.9, "out": 5.0, "text": "Hãy siêu âm tuyến vú định kỳ.",
                 "claimIds": ["C01"]},
            ],
            "overlays": [
                {"id": "O1", "type": "lower-third", "segment": "E01", "start": 0.2, "end": 1.8, "text": "BS. Minh hoạ"},
                {"id": "O2", "type": "broll", "segment": "E02", "start": 0.0, "end": 1.5, "assetId": "B1",
                 "holdSec": 1.0},
                {"id": "O3", "type": "text", "segment": "E02", "start": 0.5, "end": 2.0, "text": "Siêu âm định kỳ"},
            ],
        }

    def run_lint(self, mutate=None, **options):
        edit = json.loads(json.dumps(self.edit))
        if mutate:
            mutate(edit)
        path = self.dir / "edit.json"
        path.write_text(json.dumps(edit, ensure_ascii=False), encoding="utf-8")
        return lint_edit(path, episode_path=self.dir / "episode.json", claims_path=self.dir / "claims.csv",
                         assets_path=self.dir / "assets.csv", **options)

    def codes(self, result, kind="blockers"):
        return {item["code"] for item in result[kind]}


class LintEditTest(LintEditFixture, unittest.TestCase):
    def test_valid_edit_passes(self):
        result = self.run_lint()
        self.assertEqual(result["status"], "pass", result)
        self.assertEqual(result["segments"], 2)
        self.assertAlmostEqual(result["durationSec"], 4.0)

    def test_cut_inside_a_word_is_blocked(self):
        result = self.run_lint(lambda e: e["segments"][1].update({"in": 3.35, "text": "siêu âm tuyến vú định kỳ."}))
        self.assertIn("WORD_BOUNDARY", self.codes(result))

    def test_text_must_match_kept_words(self):
        result = self.run_lint(lambda e: e["segments"][1].update({"text": "Không cần siêu âm tuyến vú."}))
        self.assertIn("TRANSCRIPT_MISMATCH", self.codes(result))
        self.assertEqual(normalize("Hãy  SIÊU âm, tuyến vú!"), "hãy siêu âm tuyến vú")

    def test_claims_are_required_and_traced(self):
        result = self.run_lint(lambda e: e["segments"][1].pop("claimIds"))
        self.assertIn("CLAIM_ID_TRACE", self.codes(result))
        result = self.run_lint(lambda e: e["segments"][1].update({"claimIds": ["C99"]}))
        self.assertIn("CLAIM_ID_TRACE", self.codes(result))
        result = self.run_lint(lambda e: e["segments"][1].update({"claimIds": ["C02"]}))
        self.assertIn("CLAIM_PENDING", self.codes(result, "warnings"))

    def test_range_and_short_segments(self):
        self.assertIn("IN_OUT_RANGE", self.codes(self.run_lint(lambda e: e["segments"][1].update({"out": 9.0}))))
        short = self.run_lint(lambda e: e["segments"][0].update({"in": 1.25, "out": 2.25, "text": "tôi là bác sĩ."}))
        self.assertNotIn("MIN_SEGMENT", self.codes(short, "warnings"))
        shorter = self.run_lint(lambda e: e["segments"][0].update({"in": 1.25, "out": 1.62, "text": "tôi là"}))
        self.assertIn("MIN_SEGMENT", self.codes(shorter, "warnings"))

    def test_sfx_cues_are_checked(self):
        cue = {"id": "S1", "assetId": "B1", "segment": "E02", "start": -0.2, "volume": 0.5, "length": 0.4}
        self.assertEqual(self.run_lint(lambda e: e.update(sfx=[cue]))["status"], "pass")
        self.assertIn("ASSET_UNKNOWN", self.codes(self.run_lint(lambda e: e.update(sfx=[dict(cue, assetId="S9")]))))
        self.assertIn("SFX_VOLUME", self.codes(self.run_lint(lambda e: e.update(sfx=[dict(cue, volume=1.5)]))))
        self.assertIn("SFX_RANGE", self.codes(self.run_lint(lambda e: e.update(sfx=[dict(cue, segment="E01", start=-0.1)]))))
        self.assertIn("EDIT_SCHEMA", self.codes(self.run_lint(lambda e: e.update(sfx=[dict(cue, segment="E9")]))))
        near = [cue, dict(cue, id="S2", start=0.5)]
        self.assertIn("SFX_GAP", self.codes(self.run_lint(lambda e: e.update(sfx=near))))
        self.assertEqual(self.run_lint(lambda e: e.update(sfx=[cue, dict(cue, id="S2", start=0.6)]))["status"], "pass")

    def test_assets_and_zoom(self):
        result = self.run_lint(lambda e: e["overlays"][1].update({"assetId": "B2"}))
        self.assertIn("ASSET_RIGHTS_PENDING", self.codes(result, "warnings"))
        result = self.run_lint(lambda e: e["overlays"][1].update({"assetId": "B9"}))
        self.assertIn("ASSET_UNKNOWN", self.codes(result))
        self.assertIn("ZOOM_LIMIT", self.codes(self.run_lint(lambda e: e["segments"][0].update({"zoom": 1.3})), "warnings"))
        self.assertIn("ZOOM_LIMIT", self.codes(self.run_lint(lambda e: e["segments"][0].update({"zoom": 1.6}))))

    def test_text_accent_density_and_length(self):
        def crowd(e):
            e["overlays"].append({"id": "O4", "type": "text", "segment": "E02", "start": 1.0, "end": 2.0, "text": "Định kỳ"})
            e["overlays"][2]["text"] = "Một dòng chữ nhấn quá dài để đọc kịp trên điện thoại"
        result = self.run_lint(crowd)
        self.assertTrue({"TEXT_OVERLAY_DENSITY", "TEXT_OVERLAY_LENGTH"} <= self.codes(result, "warnings"))
        self.assertEqual(self.run_lint(crowd, strict=True)["status"], "blocked")

    def test_paired_accents_skip_density(self):
        def pair(e, ref="O3"):
            e["overlays"].append({"id": "O4", "type": "text", "segment": "E02", "start": 1.0, "end": 2.0,
                                  "text": "Định kỳ", "pairWith": ref})
        self.assertNotIn("TEXT_OVERLAY_DENSITY", self.codes(self.run_lint(pair), "warnings"))
        self.assertIn("EDIT_SCHEMA", self.codes(self.run_lint(lambda e: pair(e, "O9"))))

    def test_broll_hold_and_footage_gap(self):
        no_hold = self.run_lint(lambda e: e["overlays"][1].pop("holdSec"))
        self.assertIn("BROLL_HOLD", self.codes(no_hold, "warnings"))
        short = self.run_lint(lambda e: e["overlays"][1].update({"holdSec": 0.5}))
        self.assertIn("BROLL_HOLD", self.codes(short, "warnings"))

        def two_runs(e):
            e["overlays"][1].update({"segment": "E01", "start": 0.0, "end": 0.5})
            e["overlays"].append({"id": "O5", "type": "broll", "segment": "E01", "start": 1.0, "end": 1.9,
                                  "assetId": "B1"})
        self.assertIn("BROLL_GAP", self.codes(self.run_lint(two_runs), "warnings"))

    def test_hold_clip_is_recognised_by_parent_asset(self):
        rows = ('"asset_id","parent_asset_id","rights_status","privacy_status","scene_ids"\n'
                '"V1","","cleared","cleared","E01"\n"B1","","cleared","not_applicable","E02"\n'
                '"B1H","B1","cleared","not_applicable","E02"\n')
        (self.dir / "assets.csv").write_text("﻿" + rows, encoding="utf-8")

        def hold_clip(e, length=1.0):
            e["overlays"][1].update({"end": 0.5})
            e["overlays"][1].pop("holdSec")
            e["overlays"].append({"id": "O2h", "type": "broll", "segment": "E02", "start": 0.5, "end": 0.5 + length,
                                  "assetId": "B1H"})
        self.assertNotIn("BROLL_HOLD", self.codes(self.run_lint(hold_clip), "warnings"))
        self.assertIn("BROLL_HOLD", self.codes(self.run_lint(lambda e: hold_clip(e, 0.6)), "warnings"))

    def test_schema_and_profile_mismatch(self):
        self.assertIn("EDIT_SCHEMA", self.codes(self.run_lint(lambda e: e.update({"segments": []}))))
        (self.dir / "episode.json").write_text(json.dumps({"profile": "explainer"}), encoding="utf-8")
        self.assertIn("PROFILE_MISMATCH", self.codes(self.run_lint(), "warnings"))

    def test_cli_exit_codes(self):
        path = self.dir / "edit.json"
        path.write_text(json.dumps(self.edit, ensure_ascii=False), encoding="utf-8")
        base = [sys.executable, "-m", "tools.lint_edit", "--edit", str(path), "--episode-json", str(self.dir / "episode.json"),
                "--claims", str(self.dir / "claims.csv"), "--assets", str(self.dir / "assets.csv"), "--json"]
        ok = subprocess.run(base, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["status"], "pass")
        bad = dict(self.edit, segments=[dict(self.edit["segments"][0], out=99.0)])
        path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
        blocked = subprocess.run(base, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(blocked.returncode, 2, blocked.stderr)

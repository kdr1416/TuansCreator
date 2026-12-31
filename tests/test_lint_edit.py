import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from unittest import mock

import tools.lint_edit as lint_edit_module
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

    def test_spelling_pairs_warn(self):
        spell = self.dir / "spelling.json"
        spell.write_text(json.dumps({"pairs": {"chào": "chao"}}, ensure_ascii=False), encoding="utf-8")
        with mock.patch.object(lint_edit_module, "SPELLING", spell):
            self.assertIn("TRANSCRIPT_SPELLING", self.codes(self.run_lint(), "warnings"))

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

    def test_heavy_sfx_kinds_have_a_limit_per_video(self):
        def codes(*files):
            media = {f"M{i}": f"source/sfx/{name}.wav" for i, name in enumerate(files)}
            return self.codes(self.run_lint(lambda e: e.update(media=media, sfx=[
                {"id": f"S{i}", "assetId": f"M{i}", "segment": "E02", "start": 0} for i in range(len(files))])))
        for at_most, over in [(["px-thud"] * 2, "sfx-rumble"), (["sfx-kick"] * 3, "px-808"), (["mx-bass"], "mx-bass")]:
            self.assertNotIn("SFX_KIND_MAX", codes(*at_most))
            self.assertIn("SFX_KIND_MAX", codes(*at_most, over))
        self.assertNotIn("SFX_KIND_MAX", codes(*["sfx-alert-bass"] * 4, *["sfx-reveal-bass"] * 4))  # not the bass hit

    def test_name_card_may_run_past_the_cut(self):  # E01 is 1.9 s, the whole edit 4.0 s
        self.assertNotIn("OVERLAY_RANGE", self.codes(self.run_lint(lambda e: e["overlays"][0].update({"end": 2.5}))))
        self.assertIn("OVERLAY_RANGE", self.codes(self.run_lint(lambda e: e["overlays"][0].update({"end": 4.5}))))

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

    def test_accent_follows_the_speech(self):  # "định kỳ" is said 1.30–2.00s into E02
        def accent(start, end, hot=None, yield_to=False):
            def mutate(e):
                e["overlays"][2].update(text="Siêu âm *định kỳ*", start=start, end=end)
                if hot is not None:
                    e["overlays"][2]["hotAt"] = hot
                if yield_to:
                    e["captionStyle"] = {"yieldTo": True}
            return self.codes(self.run_lint(mutate), "warnings")
        self.assertIn("TEXT_SPEECH_SYNC", accent(0.0, 2.0))
        self.assertNotIn("TEXT_SPEECH_SYNC", accent(0.0, 2.0, hot=1.2))
        self.assertIn("CAPTION_ECHO", accent(0.9, 1.6, yield_to=True))
        self.assertNotIn("CAPTION_ECHO", accent(0.9, 1.6))
        self.assertNotIn("CAPTION_ECHO", accent(0.9, 2.05, yield_to=True))

    def test_kept_captions_stay_on_broll_and_do_not_repeat(self):  # Owner G4 24/12/2026
        def kept(captions, broll=True):
            def mutate(edit):
                edit["captionStyle"] = {"size": 86, "top": 450, "phrase": True}
                edit["segments"][1]["captions"] = captions
                edit["overlays"][2].update(text="*Định kỳ*", say="*định kỳ*", keepCaptions=True)
                edit["overlays"][2].pop("start"), edit["overlays"][2].pop("end")
                if not broll:
                    edit["overlays"].pop(1)
            return self.codes(self.run_lint(mutate), "warnings") & {"KEEP_ON_FOOTAGE", "ACCENT_REPEATED"}
        self.assertEqual(kept(["Hãy siêu âm tuyến vú"]), set())
        self.assertEqual(kept(["Hãy siêu âm tuyến vú định kỳ."]), {"ACCENT_REPEATED"})
        self.assertEqual(kept(["Hãy siêu âm tuyến vú"], broll=False), {"KEEP_ON_FOOTAGE"})

    def test_neighbour_accents_vary_motion(self):
        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}),
                                               encoding="utf-8")
        def two(motion=None, pair=False, first=None):
            def mutate(e):
                e["overlays"].append({"id": "O4", "type": "text", "segment": "E01", "start": 1.2, "end": 1.9,
                                      "text": "*bác sĩ*", **({"motion": motion} if motion else {})})
                if first:
                    e["overlays"][2]["motion"] = first
                if pair:
                    e["overlays"][2]["pairWith"] = "O4"
            return self.codes(self.run_lint(mutate), "warnings")
        self.assertIn("MOTION_REPEAT", two())
        self.assertNotIn("MOTION_REPEAT", two("drop"))
        self.assertNotIn("MOTION_REPEAT", two(pair=True))
        self.assertIn("MOTION_REPEAT", two("warp", first="warp"))
        self.assertNotIn("MOTION_REPEAT", two("warp", first="press"))

    def test_style_overrides_density(self):
        def dense(e):
            e["overlays"].append({"id": "O4", "type": "text", "segment": "E02", "start": 1.6, "end": 2.0, "text": "Định kỳ"})
        self.assertIn("TEXT_OVERLAY_DENSITY", self.codes(self.run_lint(dense), "warnings"))
        episode = self.dir / "episode.json"
        episode.write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}), encoding="utf-8")
        result = self.run_lint(dense)
        self.assertEqual(result["style"], "footage-edit-punchy")
        self.assertNotIn("TEXT_OVERLAY_DENSITY", self.codes(result, "warnings"))
        episode.write_text(json.dumps({"profile": "footage-edit", "style": "khong-co"}), encoding="utf-8")
        self.assertIn("INVALID_STYLE", self.codes(self.run_lint()))

    def test_style_effects_need_the_style(self):
        def mono(e):
            e["overlays"].append({"id": "F1", "type": "fx", "fx": "mono", "segment": "E01", "start": 0.0, "end": 0.3})
            e["overlays"][2]["mark"] = "x"
        self.assertEqual(self.codes(self.run_lint(mono)), {"STYLE_EFFECT"})
        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}),
                                               encoding="utf-8")
        self.assertEqual(self.run_lint(mono)["status"], "pass")

    def test_invert_is_opt_in_per_episode(self):
        episode = self.dir / "episode.json"
        invert = lambda e: e["overlays"].append({"id": "F1", "type": "fx", "fx": "invert", "segment": "E01", "start": 0, "end": 0.3})
        episode.write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}), encoding="utf-8")
        self.assertIn("FX_OPT_IN", self.codes(self.run_lint(invert)))
        episode.write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy", "overrides": [
            {"rule": "brand:styles/footage-edit-punchy:invert", "reason": "khoảnh khắc sốc", "approved_by": "Owner"}]}),
            encoding="utf-8")
        self.assertNotIn("FX_OPT_IN", self.codes(self.run_lint(invert)))

    def test_punchy_once_length_overlap_and_flicker(self):
        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy", "overrides": [
            {"rule": "brand:styles/footage-edit-punchy:invert", "reason": "test", "approved_by": "Owner"}]}), encoding="utf-8")
        def fx(e, *items):
            for i, (name, seg, a, b) in enumerate(items):
                e["overlays"].append({"id": f"F{i}", "type": "fx", "fx": name, "segment": seg, "start": a, "end": b})
        self.assertIn("FX_ONCE", self.codes(self.run_lint(lambda e: fx(e, ("invert", "E01", 0, 0.3), ("invert", "E02", 1.5, 1.8)))))
        self.assertIn("FX_OVERLAP", self.codes(self.run_lint(lambda e: fx(e, ("mono", "E01", 0, 1.0), ("alert", "E01", 0.5, 1.5)))))
        spam = {"id": "S1", "type": "text", "motion": "spam", "segment": "E02", "start": 0.0, "end": 2.0, "text": "Sưng"}
        self.assertIn("FX_LENGTH", self.codes(self.run_lint(lambda e: e["overlays"].append(spam)), "warnings"))
        def flash(e):
            e["segments"][1]["transIn"] = "flash"
        self.assertIn("FX_OVERLAP", self.codes(self.run_lint(lambda e: (flash(e), fx(e, ("mono", "E02", 0.0, 1.0))))))
        # flash cut at 1.9s + invert (2 blinks) + alert inside one second = 4 flickers
        self.assertIn("FLICKER_RATE", self.codes(self.run_lint(lambda e: (flash(e), fx(e, ("invert", "E01", 1.0, 1.3), ("alert", "E01", 1.4, 1.6))))))
        self.assertNotIn("FLICKER_RATE", self.codes(self.run_lint(lambda e: fx(e, ("invert", "E01", 0.0, 0.3), ("alert", "E02", 0.5, 1.0)))))
        self.assertIn("FX_OVERLAP", self.codes(self.run_lint(lambda e: fx(e, ("shake", "E01", 0.0, 1.0), ("punchzoom", "E01", 0.5, 1.5)))))

    def test_lens_effects_and_removed_split(self):
        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}), encoding="utf-8")
        def fx(*items):
            return lambda e: e["overlays"].extend({"id": f"F{i}", "type": "fx", "fx": n, "segment": "E01", "start": a, "end": b} for i, (n, a, b) in enumerate(items))
        alone = self.codes(self.run_lint(lambda e: None))
        for name in ("dolly", "ghost", "focuspull", "spotlight", "lightleak"):
            self.assertLessEqual(self.codes(self.run_lint(fx((name, 0.0, 0.3)))), alone, name)
        self.assertIn("FX_OVERLAP", self.codes(self.run_lint(fx(("dolly", 0.0, 1.0), ("ghost", 0.5, 1.5)))))
        self.assertGreater(self.codes(self.run_lint(fx(("splitcut", 0.0, 0.3)))), alone)  # Owner 24/12/2026: removed

    def test_mood_effects_overlap_and_broll(self):
        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}), encoding="utf-8")
        def fx(e, *items):
            for i, (name, seg, a, b) in enumerate(items):
                e["overlays"].append({"id": f"F{i}", "type": "fx", "fx": name, "segment": seg, "start": a, "end": b})
        self.assertIn("FX_OVERLAP", self.codes(self.run_lint(lambda e: fx(e, ("warmglow", "E01", 0.0, 1.0), ("sunrays", "E01", 0.5, 1.5)))))
        self.assertNotIn("FX_OVERLAP", self.codes(self.run_lint(lambda e: fx(e, ("warmglow", "E01", 0.0, 0.8), ("stars", "E01", 0.0, 0.8)))))
        self.assertIn("FX_IN_BROLL", self.codes(self.run_lint(lambda e: fx(e, ("shockwave", "E02", 1.0, 1.5)))))
        self.assertIn("FX_IN_BROLL", self.codes(self.run_lint(lambda e: e["overlays"][2].update(motion="countup"))))

    def test_frame_effects_stay_off_broll(self):
        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}),
                                               encoding="utf-8")
        def fx(seg, a, b, drop_broll=False):  # B-roll O2 runs 1.9–3.4s on the output timeline
            def mutate(e):
                e["overlays"].append({"id": "F1", "type": "fx", "fx": "alert", "segment": seg, "start": a, "end": b})
                if drop_broll:
                    e["overlays"] = [o for o in e["overlays"] if o["type"] != "broll"]
            return mutate
        self.assertIn("FX_IN_BROLL", self.codes(self.run_lint(fx("E02", 1.0, 1.5))))
        self.assertIn("FX_BROLL_GAP", self.codes(self.run_lint(fx("E01", 0.5, 1.0)), "warnings"))
        result = self.run_lint(fx("E01", 0.5, 1.0, drop_broll=True))
        self.assertNotIn("FX_BROLL_GAP", self.codes(result, "warnings"))
        self.assertNotIn("FX_IN_BROLL", self.codes(result))
        # O3 sits over the B-roll: a plain accent is fine, burst/spam/stamp are not; drop/reveal are fine
        self.assertNotIn("FX_IN_BROLL", self.codes(self.run_lint(lambda e: e["overlays"][2].update(motion="sparkle"))))
        self.assertIn("FX_IN_BROLL", self.codes(self.run_lint(lambda e: e["overlays"][2].update(motion="burst"))))
        self.assertIn("FX_IN_BROLL", self.codes(self.run_lint(lambda e: e["overlays"][2].update(motion="stamp"))))
        self.assertNotIn("FX_IN_BROLL", self.codes(self.run_lint(lambda e: e["overlays"][2].update(motion="drop"))))
        self.assertNotIn("FX_IN_BROLL", self.codes(self.run_lint(lambda e: e["overlays"][2].update(motion="reveal"))))


        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}),
                                               encoding="utf-8")
        self.assertIn("EDIT_SCHEMA", self.codes(self.run_lint(lambda e: e["overlays"][0].update(mark="x"))))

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
        near_cut = self.run_lint(lambda e: e["overlays"][1].update({"segment": "E01", "start": 0.0, "end": 1.4}))
        self.assertIn("BROLL_CUT_GAP", self.codes(near_cut, "warnings"))  # 0.5s of footage, then the cut
        at_cut = self.run_lint(lambda e: e["overlays"][1].update({"segment": "E01", "start": 0.0, "end": 1.9}))
        self.assertNotIn("BROLL_CUT_GAP", self.codes(at_cut, "warnings"))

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

    def test_static_drawing_warns_until_stepped(self):
        rows = ('"asset_id","parent_asset_id","asset","license","rights_status","privacy_status","scene_ids"\n'
                '"V1","","v1.mp4","owner-footage","cleared","cleared","E01"\n'
                '"H1","","H1.png","self-made","cleared","not_applicable","E02"\n'
                '"H1-s0","H1","H1-s0.png","self-made","cleared","not_applicable","E02"\n')
        (self.dir / "assets.csv").write_text("﻿" + rows, encoding="utf-8")

        real = lint_edit_module.load_profile_rules
        rules = lambda *a: (lambda r: ({**r[0], "lint_edit": {**r[0].get("lint_edit", {}), "broll_static_max_sec": 1.0}}, r[1]))(real(*a))
        with mock.patch.object(lint_edit_module, "load_profile_rules", rules):
            def still(e, length):
                e["overlays"][1].update({"start": 0.0, "end": length, "assetId": "H1"})
            self.assertIn("BROLL_STATIC", self.codes(self.run_lint(lambda e: still(e, 1.5)), "warnings"))
            self.assertNotIn("BROLL_STATIC", self.codes(self.run_lint(lambda e: still(e, 0.9)), "warnings"))

            def stepped(e):
                e["overlays"][1].update({"start": 0.0, "end": 0.5, "assetId": "H1-s0"})
                e["overlays"].append({"id": "O2b", "type": "broll", "segment": "E02", "start": 0.5, "end": 2.0, "assetId": "H1"})
            self.assertNotIn("BROLL_STATIC", self.codes(self.run_lint(stepped), "warnings"))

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

"""desk/onboard: the eight questions, what they change, and the clips beside them."""
import shutil
import tempfile
import unittest
from pathlib import Path

from test_desk_settings import PUNCHY, ROOT, make_root

from desk.common import store
from desk.common.store import StoreError
from desk.library import items
from desk.onboard import taste
from desk.settings import values
from videocreator_harness.profile import STYLE_EFFECTS

WANT = {"lint.sfx_min_gap_sec": (0.8, 2), "lint.sfx_kind_max.thud": (2, 0), "lint.zoom_max": (1.5, 1.2), "lint.text_overlay_min_gap_sec": (1, 4),
        "lint.text_overlay_max_chars": (32, 18), "lint.broll_hold_min_sec": (1, 2), "lint.broll_footage_gap_min_sec": (2.5, 5), "lint.fx_broll_gap_min_sec": (1.5, 3)}


class TasteTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "Video của tôi"
        make_root(self.root)

    def now(self, style=PUNCHY):
        return {item["id"]: item["value"] for group in values.list_settings(self.root, style) for item in group["items"] if item["id"] in WANT}

    def files(self):
        return {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

    def test_each_pair_points_at_a_real_setting_within_its_range(self):
        rows = {item["id"]: item for group in values.list_settings(self.root, PUNCHY) for item in group["items"]}
        self.assertEqual({pair["setting"]: (pair["a"], pair["b"]) for pair in taste.PAIRS}, WANT)
        for pair in taste.PAIRS:
            for value in (pair["a"], pair["b"]):
                self.assertTrue(rows[pair["setting"]]["min"] <= value <= rows[pair["setting"]]["max"], pair)

    def test_all_b_is_one_save_and_one_undo_takes_it_back(self):
        before = self.now()
        taste.save(self.root, PUNCHY, {pair["id"]: "b" for pair in taste.PAIRS}, values.sha(self.root, PUNCHY))
        self.assertEqual(self.now(), {setting: b for setting, (_, b) in WANT.items()})
        store.undo(self.root)
        self.assertEqual(self.now(), before)
        self.assertIsNone(store.last(self.root))

    def test_only_answered_questions_change(self):
        before = self.now()
        taste.save(self.root, PUNCHY, {"zoom": "b"}, values.sha(self.root, PUNCHY))
        self.assertEqual(self.now(), {**before, "lint.zoom_max": 1.2})

    def test_first_answers_stay_in_their_kind(self):
        def others():
            return [values.list_settings(self.root, "explainer"), (self.root / "brand/settings.json").read_bytes()]

        before = others()
        taste.save(self.root, PUNCHY, {pair["id"]: "b" for pair in taste.PAIRS}, values.sha(self.root, PUNCHY))
        self.assertEqual(others(), before)

    def test_leaving_halfway_changes_no_rule(self):
        before = self.files()
        taste.questions(self.root, PUNCHY)
        self.assertEqual(self.files(), before)
        self.assertFalse(taste.questions(self.root, PUNCHY)["asked"])

    def test_skipping_is_remembered_and_changes_no_rule(self):
        before = self.now()
        taste.skip(self.root)
        self.assertTrue(taste.questions(self.root, PUNCHY)["asked"])
        self.assertEqual((self.now(), store.last(self.root)), (before, None))

    def test_answers_from_an_old_page_or_an_unknown_choice_are_refused(self):
        before = self.files()
        for picks, seen in (({"zoom": "b"}, "cũ"), ({"zoom": "c"}, values.sha(self.root, PUNCHY)), ({"khác": "a"}, values.sha(self.root, PUNCHY))):
            with self.subTest(picks=picks, seen=seen), self.assertRaises(StoreError):
                taste.save(self.root, PUNCHY, picks, seen)
        self.assertEqual(self.files(), before)

    def test_a_missing_clip_leaves_the_words(self):
        clip = self.root / taste.CLIPS / "zoom-b.mp4"
        clip.parent.mkdir(parents=True)
        clip.write_bytes(b"x")
        found = {pair["id"]: pair for pair in taste.questions(self.root, PUNCHY)["pairs"]}
        self.assertEqual(found["zoom"]["b"], {"name": "Nhẹ", "file": f"{taste.CLIPS}/zoom-b.mp4"})
        self.assertEqual(found["zoom"]["a"]["file"], "")

    def test_library_shows_the_clip_of_an_effect(self):
        shutil.copy(ROOT / "brand/assets/sfx/sfx.csv", self.root / "brand/assets/sfx/sfx.csv")
        clip = self.root / items.PREVIEWS / "shake.mp4"
        clip.parent.mkdir(parents=True)
        clip.write_bytes(b"x")
        found = {effect["id"]: effect["file"] for effect in items.list_library(self.root, PUNCHY)["effects"]}
        self.assertEqual((found["shake"], found["mono"]), (f"{items.PREVIEWS}/shake.mp4", ""))

    def test_every_effect_and_every_choice_has_its_clip(self):
        """The clips are media, so a plain checkout has none: staff/previews/make.py draws them."""
        effects, choices = ROOT / items.PREVIEWS, ROOT / taste.CLIPS
        if not (any(effects.glob("*.mp4")) or any(choices.glob("*.mp4"))):
            self.skipTest("no clips in this checkout")
        self.assertEqual({path.stem for path in effects.glob("*.mp4")}, {*items.SHARED, *STYLE_EFFECTS})
        self.assertEqual({path.stem for path in choices.glob("*.mp4")}, {f"{pair['id']}-{side}" for pair in taste.PAIRS for side in "ab"})
        self.assertLess(sum(path.stat().st_size for folder in (effects, choices) for path in folder.glob("*.mp4")), 40e6)


if __name__ == "__main__":
    unittest.main()

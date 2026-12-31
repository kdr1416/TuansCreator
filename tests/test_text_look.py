"""Caption font, accent height and the two text colours follow brand/settings.json, brand/fonts/fonts.json and the tokens."""
import json
import re
import unittest
from pathlib import Path

from test_settings import with_settings

from videocreator_harness import settings

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "brand" / "fonts"
SRC = ROOT / "engines" / "remotion" / "src"
VIETNAMESE = "aăâbcdđeêghiklmnoôơpqrstuưvxyàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ0123456789.,?!%:-"
BUILD = """
import json, tempfile
from pathlib import Path
from tools import build_edit
root = Path(tempfile.mkdtemp()); ep = root / "episodes" / "demo"; (ep / "source" / "media").mkdir(parents=True)
(ep / "source/media/approved-candidates").mkdir()
(ep / "source/media/approved-candidates/V1.mp4").write_bytes(b"x")
words = [{"word": w, "start": i * 0.4, "end": i * 0.4 + 0.3} for i, w in enumerate("xin chào các bạn hôm nay".split())]
(ep / "source/transcript.json").write_text(json.dumps({"clips": {"V1": {"duration": 6.0, "words": words}}}), encoding="utf-8")
(ep / "edit.json").write_text(json.dumps({"revision": "E", "transcript": "source/transcript.json",
    "segments": [{"id": "E01", "clip": "V1", "in": 0, "out": 5, "text": "xin chào các bạn hôm nay", "noClaimReason": "x"}],
    "overlays": [{"id": "A", "type": "text", "segment": "E01", "start": 0, "end": 1.5, "text": "một"},
                 {"id": "B", "type": "text", "segment": "E01", "start": 2, "end": 4, "text": "hai", "top": 700}]}), encoding="utf-8")
build_edit.ROOT = root
props = build_edit.build_props("demo")
import shutil; shutil.rmtree(root)
"""


class TextLookTests(unittest.TestCase):
    def test_accent_top_reaches_accents_without_their_own(self):
        code = BUILD + "print(json.dumps([o.get('top') for o in props['overlays']]))"
        self.assertEqual(json.loads(with_settings(code)), [None, 700])
        self.assertEqual(json.loads(with_settings(code, accent__top=400)), [400, 700])
        self.assertEqual(with_settings("from tools import plan_edit as p; print(p.accent_box({'text': 'một'}, 400)[0])").strip(), "400.0")

    def test_caption_font_reaches_the_engine_and_the_measuring(self):
        code = BUILD + "print(json.dumps(props.get('captionFont')))"
        self.assertIsNone(json.loads(with_settings(code)))
        font = json.loads(with_settings(code, caption__font="barlow"))
        self.assertEqual(font["file"], "brand/fonts/barlow/Barlow-Bold.ttf")
        self.assertEqual(font["family"], "Barlow")
        lines = "from tools import plan_edit as p; print(p.caption_lines('Bao xơ dày lên và bóp chặt túi ngực lại, ngực cứng dần và lệch lên trên', 86))"
        self.assertLess(int(with_settings(lines)), int(with_settings(lines, caption__font="barlow")))
        self.assertIn("Barlow-Bold.ttf", with_settings("from tools import frame_kit; print(frame_kit.CSS)", caption__font="barlow"))

    def test_unknown_font_is_named(self):
        with self.assertRaisesRegex(AssertionError, "caption.font.*comic"):
            with_settings("from tools import plan_edit", caption__font="comic")

    def test_every_listed_font_exists_and_has_vietnamese(self):
        from PIL import ImageFont
        fonts = json.loads((FONTS / "fonts.json").read_text(encoding="utf-8"))
        self.assertEqual([f["id"] for f in fonts], ["bebas", "barlow", "be-vietnam-pro", "montserrat"])
        if not (FONTS / "barlow").is_dir():
            self.skipTest("font files are not in git")
        base = None
        for item in fonts:
            font = ImageFont.truetype(str(ROOT / item["file"]), 100)
            if item.get("weight"):
                font.set_variation_by_axes([item["weight"]])
            missing = font.getmask("\U0010ffff").getbbox(), bytes(font.getmask("\U0010ffff"))
            for char in VIETNAMESE + VIETNAMESE.upper():
                mask = font.getmask(char)
                self.assertNotEqual((mask.getbbox(), bytes(mask)), missing, f"{item['id']} has no {char}")
            width = font.getlength(VIETNAMESE.upper())
            base = base or width
            self.assertAlmostEqual(item.get("wide", 1), width / base, delta=0.12, msg=item["id"])

    def test_text_layers_have_no_fixed_red_or_green(self):
        for name in ("Episode.tsx", "layers/Meaning.tsx", "layers/Mood.tsx", "layers/Overlays.tsx", "layers/Punchy.tsx"):
            self.assertIsNone(re.search("#D7261E|#1B8556", (SRC / name).read_text(encoding="utf-8")), name)


if __name__ == "__main__":
    unittest.main()

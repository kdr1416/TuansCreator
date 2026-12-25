import tempfile
import unittest
from pathlib import Path

from tools.still_sheet import bundle_key, link_media, moments

PROPS = {"fps": 30, "durationInFrames": 300, "segments": [{"id": "E01", "startFrame": 0, "durationFrames": 300}],
         "overlays": [{"id": "O1", "startFrame": 60, "durationFrames": 60}, {"id": "O2", "startFrame": 200, "durationFrames": 3}], "sfx": [{"id": "S1", "startFrame": 5}]}


class StillSheetTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_moments_stay_inside_the_item(self):
        self.assertEqual(moments(PROPS, ["O1", "S1"]), [(63, "0:02.1 O1"), (89, "0:03.0 O1"), (116, "0:03.9 O1")])
        short = [f for f, _ in moments(PROPS, ["O2"])]
        self.assertTrue(short and all(200 <= f <= 202 for f in short))
        self.assertEqual(moments(PROPS, [], [1.5, 99]), [(45, "0:01.5"), (299, "0:10.0")])

    def test_key_follows_the_source(self):
        file = self.root / "src" / "a.tsx"
        file.parent.mkdir()
        file.write_text("1")
        before = bundle_key([self.root / "src"])
        self.assertEqual(before, bundle_key([self.root / "src"]))
        file.write_text("2")
        self.assertNotEqual(before, bundle_key([self.root / "src"]))

    def test_media_of_the_last_episode_is_replaced(self):
        public = self.root / "public"
        for name in ("one", "two"):
            source = self.root / name / "V1.mp4"
            source.parent.mkdir()
            source.write_text(name)
            link_media(source.parent, {"media/V1.mp4": "V1.mp4"}, public)
            self.assertEqual((public / "media/V1.mp4").read_text(), name)
        self.assertEqual((self.root / "one" / "V1.mp4").read_text(), "one")


if __name__ == "__main__":
    unittest.main()

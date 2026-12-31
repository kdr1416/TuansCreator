import tempfile
import unittest
from pathlib import Path

from tools.frame_kit import Frames, callout, stage
from tools.frame_kit.check import judge


def block(text, line, pill=None):
    return {"text": text, "lines": [line], "pill": pill}


class JudgeTest(unittest.TestCase):
    def test_codes(self) -> None:
        self.assertEqual(judge([block("a", [100, 100, 300, 200]), block("b", [100, 210, 300, 300])]), [])
        self.assertEqual([c for c, _ in judge([block("a", [100, 100, 300, 200]), block("b", [200, 150, 400, 250])])], ["TEXT_OVERLAP"])
        self.assertEqual([c for c, _ in judge([block("a", [900, 100, 1100, 200])])], ["TEXT_OUT"])
        self.assertEqual([c for c, _ in judge([block("a", [100, 100, 300, 140], [120, 90, 280, 150])])], ["LABEL_OVERFLOW"])


class FramesTest(unittest.TestCase):
    def test_shoot_reports_and_makes_the_sheet(self) -> None:
        try:
            import playwright.sync_api  # noqa: F401
            from PIL import Image
        except ImportError:
            self.skipTest("playwright or pillow missing")
        with tempfile.TemporaryDirectory() as tmp:
            f = Frames(Path(tmp))
            card = '<rect x="100" y="300" width="800" height="700" fill="#fff"/><text x="500" y="600" font-size="40">trong thẻ</text>'
            f.br("V1", ("BAO XƠ", 150), stage(card + callout(540, 200, 540, 150, "Bao xơ dày")), "lời đang nói", "A1 · bước")
            f.br("V2", None, stage(callout(300, 300, 500, 500, "Túi trái") + callout(300, 700, 560, 520, "Túi phải")), "lời", "A2")
            found = f.shoot(["V1", "V2"], sheet="sheet.jpg", cols=2)
            self.assertEqual([line.split()[:2] for line in found], [["V2:", "TEXT_OVERLAP"]])
            with Image.open(Path(tmp) / "V1.png") as shot, Image.open(Path(tmp) / "sheet.jpg") as sheet:
                self.assertEqual(shot.size, (1080, 1920))
                self.assertEqual(sheet.size, (630, 553))

    def test_front_view_draws(self) -> None:
        from tools.frame_kit import front

        self.assertIn("<path", front.body())

    def test_motion_helpers_hold_their_ends(self) -> None:
        from tools.frame_kit import motion as m

        self.assertEqual([m.ease(t, 1, 2) for t in (0, 1, 1.5, 2, 9)], [0, 0, .5, 1, 1])
        self.assertEqual((m.mix((0, 10), (10, 20), .5), m.mix(0, 4, .25)), ((5, 15), 1))
        self.assertEqual(m.pop(0, 1, 5, 5, "<x/>"), "")  # chưa tới giây hiện
        self.assertIn("scale(1.000)", m.pop(9, 1, 5, 5, "<x/>"))


if __name__ == "__main__":
    unittest.main()

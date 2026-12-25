import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.lint_media import check_media

SEG = {"id": "E1", "clip": "V1", "in": 0.0, "out": 2.4}


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


class LintMediaTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.found: list[tuple[str, str]] = []

    def run_lint(self, segments: list[dict], covered=(), **media: str) -> list[str]:
        self.found.clear()
        check_media(self.root, {"segments": segments}, media.get, list(covered), {}, lambda c, d: self.found.append((c, d)))
        return [c for c, _ in self.found]

    def test_source_cut_just_before_the_edit_cut(self) -> None:
        # a real case: the clip changed shot 0.13 s from our own cut
        ffmpeg("-f", "lavfi", "-i", "color=black:s=54x96:r=30:d=2", "-f", "lavfi", "-i", "color=white:s=54x96:r=30:d=2",
               "-filter_complex", "[0][1]concat=n=2:v=1:a=0", str(self.root / "v.mp4"))
        self.assertEqual(self.run_lint([SEG], V1="v.mp4"), ["SOURCE_CUT"])
        self.assertEqual(self.run_lint([SEG], covered=[(1.5, 2.4)], V1="v.mp4"), [])
        self.assertEqual(self.run_lint([{**SEG, "out": 3.5}], V1="v.mp4"), [])

    def test_inbox_file_nobody_used(self) -> None:
        (self.root / "voice" / "inbox").mkdir(parents=True)
        (self.root / "source").mkdir()
        (self.root / "voice" / "inbox" / "hai-dang.wav").touch()
        self.assertEqual(self.run_lint([SEG]), ["INBOX_UNUSED"])
        (self.root / "source" / "assets.csv").write_text("VO-AI,from voice/inbox/hai-dang.wav", encoding="utf-8")
        self.assertEqual(self.run_lint([SEG]), [])

    def test_quiet_narrator(self) -> None:
        ffmpeg("-f", "lavfi", "-i", "sine=300:d=3", "-af", "volume=-6dB", str(self.root / "a.wav"))
        ffmpeg("-f", "lavfi", "-i", "color=gray:s=54x96:r=30:d=3", "-f", "lavfi", "-i", "sine=300:d=3", str(self.root / "v.mp4"))
        cut = [{"id": "A1", "clip": "A1", "in": 0.0, "out": 2.4}, SEG]
        self.assertEqual(self.run_lint(cut, A1="a.wav", V1="v.mp4"), ["VOICE_LEVEL"])
        self.assertIn("raise the narrator", self.found[0][1])
        ffmpeg("-f", "lavfi", "-i", "sine=300:d=3", str(self.root / "b.wav"))
        self.assertEqual(self.run_lint(cut, A1="b.wav", V1="v.mp4"), [])


if __name__ == "__main__":
    unittest.main()

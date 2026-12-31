import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import check_render, render_edit


class RenderEditTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_chunks_cover_every_frame_once(self) -> None:
        for total in (1, 449, 700, 1832):
            spans = render_edit.split_frames(total)
            self.assertEqual([f for a, b in spans for f in range(a, b + 1)], list(range(total)))

    def test_media_of_another_episode_is_replaced(self) -> None:
        (self.root / "ep").mkdir()
        (self.root / "ep" / "V1.mp4").write_bytes(b"mine")
        public = self.root / "public"
        (public / "media").mkdir(parents=True)
        (public / "media" / "V1.mp4").write_bytes(b"else")
        render_edit.put_media(self.root / "ep", {"media/V1.mp4": "V1.mp4"}, public)
        self.assertEqual((public / "media" / "V1.mp4").read_bytes(), b"mine")
        with mock.patch.object(shutil, "copyfile", lambda a, b: b.write_bytes(b"else")):
            with self.assertRaises(render_edit.RenderError):
                render_edit.put_media(self.root / "ep", {"media/V1.mp4": "V1.mp4"}, public)

    def test_failed_chunk_stops_even_with_exit_code_zero(self) -> None:
        with mock.patch.object(render_edit, "remotion", return_value=0) as run:
            with self.assertRaises(render_edit.RenderError):
                render_edit.render_chunk(self.root, self.root, self.root / "c.mp4", (0, 9), 1, self.root / "x.log")
        self.assertEqual(run.call_count, 2)

    def test_full_disk_stops_before_rendering(self) -> None:
        with self.assertRaises(render_edit.RenderError):
            render_edit.need_space(self.root, {}, 10**9)

    def test_history_holds_one_previous_draft_and_every_final(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            history = Path(tmp) / "history"
            for name, stamp in (("draft-g4", 1e9), ("draft-g4", 1.1e9), ("final", 1e9), ("final", 1.1e9)):
                out = Path(tmp) / f"{name}.mp4"
                out.write_text("x")
                os.utime(out, (stamp, stamp))
                render_edit.keep_old(out, history)
            self.assertEqual([len(list(history.glob(f"{n}-*.mp4"))) for n in ("draft-g4", "final")], [1, 2])

    def test_edit_changed_during_the_render_leaves_the_draft_old(self) -> None:
        edit, out = self.root / "edit.json", self.root / "draft.mp4"
        for edited, older in ((900, False), (1500, True)):
            edit.write_text("x"), out.write_text("x")
            os.utime(edit, (edited, edited)), os.utime(out, (2000, 2000))
            render_edit.keep_stale(edit, out, 1000)
            self.assertEqual(out.stat().st_mtime < edit.stat().st_mtime, older)


class CheckRenderTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.make("mine.mp4", "testsrc=s=216x384:r=30:d=2")
        self.make("other.mp4", "mandelbrot=s=216x384:r=30", "-t", "2")
        self.props = {"fps": 30, "durationInFrames": 60, "overlays": [], "media": {"media/V1.mp4": "mine.mp4"}, "segments": [
            {"id": "E1", "src": "media/V1.mp4", "startFrame": 0, "durationFrames": 60, "sourceStartFrame": 0, "zoom": 1}]}

    def make(self, name: str, source: str, *extra: str) -> None:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", source, *extra, str(self.root / name)], check=True)

    def codes(self, video: str) -> tuple[list[str], list[str]]:
        result = check_render.check(self.root, self.props, self.root / video)
        json.dumps(result)
        return [c for c, _ in result["blockers"]], [c for c, _ in result["warnings"]]

    def test_right_clip_passes_and_wrong_clip_blocks(self) -> None:
        self.assertEqual(self.codes("mine.mp4"), ([], []))
        self.assertEqual(self.codes("other.mp4")[0], ["WRONG_MEDIA"])  # draft v3 showed another episode's V1

    def test_two_cuts_in_a_row_and_dark_frames(self) -> None:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=216x384:r=30:d=2", "-vf",
                        "drawbox=color=white:t=fill:enable='between(n,20,34)',drawbox=color=black:t=fill:enable='gte(n,50)'",
                        str(self.root / "cuts.mp4")], check=True)
        blockers, warnings = self.codes("cuts.mp4")
        self.assertIn("DOUBLE_CUT", warnings)
        self.assertIn("DARK_FRAME", warnings)
        self.assertEqual(blockers, [])

    def test_voice_level_follows_the_settings(self) -> None:
        rules = self.root / "core" / "profiles" / "footage-edit" / "rules.json"
        rules.parent.mkdir(parents=True)
        for number, level, expected in ((2.5, "warn", ([], ["VOICE_LEVEL"])), (5, "warn", ([], [])), (2.5, "off", ([], [])), (2.5, "block", (["VOICE_LEVEL"], []))):
            rules.write_text(json.dumps({"lint_edit": {"voice_level_max_lu": number}, "levels": {"VOICE_LEVEL": level}}), encoding="utf-8")
            with self.subTest(number=number, level=level), mock.patch.object(check_render, "ROOT", self.root), \
                    mock.patch.object(check_render, "lufs", side_effect=[-14.0, -18.0]):
                self.assertEqual(self.codes("mine.mp4"), expected)


if __name__ == "__main__":
    unittest.main()

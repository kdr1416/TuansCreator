import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

import tools.cut_breath as cb

from tools.cut_breath import HOP, quiet_at, suggest, tight


def track(*parts):
    """parts: (seconds, dB) runs → 10 ms loudness frames."""
    return [db for sec, db in parts for _ in range(round(sec / HOP))]


class CutBreathTests(unittest.TestCase):
    def test_tail_keeps_decay_and_breath(self):
        db = track((1.0, -50), (2.0, -10), (0.05, -20), (1.0, -50), (1.0, -10))  # speech 1–3 s, decay to 3.05 s
        new_in, new_out = suggest(db, 1.0, 3.0)
        self.assertAlmostEqual(new_out, 3.2, places=2)  # decay 0.05 s + breath 0.15 s
        self.assertIsNone(tight(db, new_in, new_out))
        self.assertAlmostEqual(new_in, 0.94, places=2)  # short lead through silence
        self.assertTrue(quiet_at(db, 1.0, 3.0, 3.25))

    def test_next_sound_is_not_kept(self):
        db = track((1.0, -50), (2.0, -10), (0.3, -15), (1.0, -50))  # 0.3 s more sound after the cut: not a decay
        self.assertAlmostEqual(suggest(db, 1.0, 3.0)[1], 3.0, places=2)

    def test_leftover_head_is_cut_after_the_pause(self):
        db = track((1.0, -12), (0.2, -50), (2.0, -10), (1.0, -50))  # cut at 0.8 s keeps the previous word's tail
        new_in, _ = suggest(db, 0.8, 3.2)
        self.assertAlmostEqual(new_in, 1.14, places=2)  # pause, lead 0.06 s before the real onset at 1.2 s

    def test_continuous_speech_and_loose_cut_are_left_alone(self):
        db = track((1.0, -10), (2.0, -12), (1.0, -10))
        self.assertEqual(suggest(db, 1.0, 3.0), (1.0, 3.0))
        db = track((1.0, -50), (2.0, -10), (1.0, -50))
        self.assertIsNone(tight(db, 0.94, 3.1))


    def test_voice_segment_files_flag_clipped_edges(self):  # explainer: each segment wav is one cut
        tracks = {"S01": track((0.2, -50), (1.0, -10), (0.6, -50)), "S02": track((0.2, -50), (1.0, -10))}
        with tempfile.TemporaryDirectory() as d:
            files = []
            for name in tracks:
                files.append(Path(d) / f"{name}.wav")
                with wave.open(str(files[-1]), "wb") as w:
                    w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
            with mock.patch.object(cb, "load_db", lambda f: tracks[f.stem]):
                self.assertEqual(cb._check_files(files[:1]), 0)  # lead + hold in silence
                self.assertEqual(cb._check_files(files), 1)  # S02 ends on speech


if __name__ == "__main__":
    unittest.main()

import unittest

from tools.listen_cuts import clean, missed, report, windows


class ListenCutsTest(unittest.TestCase):
    def test_invented_sentence_is_dropped_and_spelling_fixed(self) -> None:
        self.assertEqual(clean(["Túi bị sệ.", "Hãy subscribe cho kênh Ghiền Mì Gõ!"], {"sệ": "xệ"}), ["túi", "bị", "xệ"])

    def test_windows_hear_every_join_but_not_across_speakers(self) -> None:
        runs = windows([6.0, 8.0, 2.0, 4.0, 5.0, 3.0], [True, True, False, False, False, False])
        self.assertEqual(runs, [range(0, 2), range(2, 4), range(3, 5), range(4, 6)])
        self.assertEqual(windows([30.0], [False]), [range(0, 1)])

    def test_lost_unsure_and_mostly_heard(self) -> None:
        words = [("E1", w) for w in "không phải vậy đâu em".split()]
        want = [w for _, w in words]
        span = range(5)
        hearings = [(span, missed(want, h.split())) for h in
                    ("không bao giờ đâu em", "không bao giờ em", "không bao giờ anh")]
        found = [(d["code"], d["want"]) for d in report(words, hearings)]
        self.assertEqual(found, [("LOST", "phải vậy"), ("UNSURE", "đâu")])


if __name__ == "__main__":
    unittest.main()

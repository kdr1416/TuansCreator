import unittest

from tools import plan_edit

FPS = 30


def W(*items):
    return [{"word": f" {w}", "start": s, "end": e} for w, s, e in items]


WORDS = W(("không", 0.2, 0.4), ("dễ", 0.5, 0.7), ("chịu", 0.7, 0.9), ("à", 1.0, 1.1), ("dễ", 1.35, 1.5),
          ("chịu", 1.5, 1.7), ("con", 2.0, 2.2), ("sợ", 2.3, 2.5), ("hết", 2.5, 2.8))


def edit_with(overlays, length=4.0, phrase=False, captions=None):
    seg = {"id": "E01", "clip": "V1", "in": 10.0, "out": 10.0 + length}
    if captions:
        seg["captions"] = captions
    edit = {"segments": [seg], "overlays": overlays}
    if phrase:
        edit["captionStyle"] = {"phrase": True}
    return edit


TRANSCRIPT = {"clips": {"V1": {"words": [{**w, "start": w["start"] + 10, "end": w["end"] + 10} for w in WORDS]}}}


class FindSaidTest(unittest.TestCase):
    def test_context_words_anchor_but_do_not_time(self):
        first, last, hot = plan_edit.find_said("(không) dễ chịu", WORDS)
        self.assertEqual((first["start"], last["end"], hot), (0.5, 0.9, None))

    def test_fillers_skip_and_hot_word_found(self):
        first, last, hot = plan_edit.find_said("chịu con *sợ* hết", WORDS[5:])
        self.assertEqual((first["start"], hot["start"], last["end"]), (1.5, 2.3, 2.8))

    def test_unspoken_phrase(self):
        self.assertIsNone(plan_edit.find_said("đau lắm", WORDS))


class ResolveAccentsTest(unittest.TestCase):
    def resolve(self, ov, length=4.0):
        segs = {"E01": plan_edit.split_words(TRANSCRIPT["clips"]["V1"]["words"])}
        return plan_edit.resolve_accents(edit_with([ov], length), segs, FPS)

    def test_text_accent_on_first_word_with_min_and_beat(self):
        (ov,), issues = self.resolve({"id": "T", "type": "text", "segment": "E01", "text": "CON *SỢ HẾT*",
                                      "say": "con *sợ* hết", "hotAt": 9})
        self.assertEqual((ov["start"], ov["end"], ov["beats"]), (2.0, 3.2, [0.0, 0.3]))
        self.assertNotIn("hotAt", ov)
        self.assertEqual(issues, [])

    def test_lead_waits_for_its_word_and_runs_follow_speech(self):
        (ov,), _ = self.resolve({"id": "T", "type": "text", "segment": "E01", "lead": "DỄ CHỊU",
                                 "text": "CON *SỢ*", "say": "dễ chịu con *sợ*"})
        self.assertEqual((ov["start"], ov["leadAt"], ov["beats"]), (1.35, 0.0, [0.65, 0.95]))

    def test_spoken_words_land_when_said_and_paraphrase_follows(self):
        (ov,), _ = self.resolve({"id": "T", "type": "text", "segment": "E01", "text": "RẤT DỄ *SỢ HẾT*", "motion": "warp",
                                 "say": "dễ chịu con *sợ hết*"})
        self.assertEqual((ov["start"], ov["wordAt"]), (1.35, [0.0, 0.1, 0.95, 1.15]))

    def test_short_phrase_stretches_to_minimum(self):
        (ov,), _ = self.resolve({"id": "T", "type": "text", "segment": "E01", "text": "SỢ", "say": "sợ"})
        self.assertAlmostEqual(ov["end"] - ov["start"], plan_edit.ACCENT_MIN_SEC)
        self.assertEqual(ov["beats"], [0.0])

    def test_icon_stays_in_its_segment(self):
        (ov,), _ = self.resolve({"id": "I", "type": "icon", "segment": "E01", "say": "hết"}, length=2.9)
        self.assertEqual(ov["end"], 2.9)

    def test_hold_until_broll_end(self):
        segs = {"E01": plan_edit.split_words(TRANSCRIPT["clips"]["V1"]["words"])}
        edit = edit_with([{"id": "T", "type": "text", "segment": "E01", "text": "SỢ", "say": "sợ", "holdUntil": "B"},
                          {"id": "B", "type": "broll", "segment": "E01", "start": 0, "end": 3.9}])
        (ov, _), issues = plan_edit.resolve_accents(edit, segs, FPS)
        self.assertEqual((ov["end"], issues), (3.9, []))
        edit["overlays"][0]["holdUntil"] = "X"
        _, issues = plan_edit.resolve_accents(edit, segs, FPS)
        self.assertEqual(issues[0][0], "HOLD_UNTIL")

    def test_hold_until_segment_end(self):
        (ov,), issues = self.resolve({"id": "T", "type": "text", "segment": "E01", "text": "SỢ", "say": "sợ", "holdUntil": "E01"})
        self.assertEqual((ov["end"], issues), (4.0, []))

    def test_unspoken_say_is_an_issue(self):
        _, issues = self.resolve({"id": "T", "type": "text", "segment": "E01", "text": "X", "say": "đau lắm"})
        self.assertEqual(issues[0][0], "SAY_NOT_SPOKEN")


class PlanCaptionsTest(unittest.TestCase):
    def plan(self, captions, overlays=()):
        return plan_edit.plan(edit_with(list(overlays), phrase=True, captions=captions), TRANSCRIPT, FPS)

    def test_short_cards_merge_and_start_on_first_word(self):
        got = self.plan(["không dễ chịu | à dễ chịu", "con sợ hết"])
        self.assertEqual([c["text"] for c in got["captions"]], ["không dễ chịu à dễ chịu", "con sợ hết"])
        self.assertEqual(got["captions"][0]["startFrame"], 6)  # "không" at 0.2 s, no lead
        self.assertEqual(got["issues"], [])

    def test_card_shown_by_accent_is_dropped(self):
        ov = {"id": "T", "type": "text", "segment": "E01", "text": "CON *SỢ HẾT*", "say": "con *sợ* hết"}
        got = self.plan(["không dễ chịu à dễ chịu", "con sợ hết"], [ov])
        self.assertEqual([c["text"] for c in got["captions"]], ["không dễ chịu à dễ chịu"])
        self.assertLess(got["captions"][0]["endFrame"], 60)  # leaves before the accent

    def test_accent_inside_a_card_is_an_error(self):
        ov = {"id": "T", "type": "text", "segment": "E01", "text": "SỢ", "say": "sợ"}
        got = self.plan(["không dễ chịu à dễ chịu con sợ hết"], [ov])
        self.assertIn("CAPTION_UNDER_ACCENT", [code for code, _ in got["issues"]])

    def test_patient_answer_is_the_short_exception(self):
        got = self.plan(["không dễ chịu à", "BN: dễ chịu", "con sợ hết"])
        self.assertEqual(got["captions"][1]["speaker"], "patient")
        self.assertNotIn("CAPTION_SHORT", [code for code, _ in got["issues"]])


class AlignCardsLevel1Test(unittest.TestCase):
    SPEECH = W(("đau", 0.0, 0.2), ("hông", 0.2, 0.4), ("con", 0.6, 0.8), ("có", 0.8, 0.9), ("đồng", 0.9, 1.0),
               ("ý", 1.0, 1.1), ("hông", 1.1, 1.3), ("dạ", 1.6, 1.7), ("không", 1.7, 1.9), ("đau", 1.9, 2.1),
               ("12", 2.3, 2.5), ("năm", 2.5, 2.7), ("rồi", 2.7, 2.8), ("đó", 2.8, 3.0))

    def align(self, cards):
        dropped = []
        return plan_edit.align_cards(cards, self.SPEECH, "E01", dropped), dropped

    def test_filler_sentence_and_tail_drop_without_aliases(self):
        cards, dropped = self.align(["Đau không?", "Dạ không đau", "12 năm"])
        self.assertEqual([c[0] for c in cards], ["Đau không?", "Dạ không đau", "12 năm"])
        self.assertEqual(cards[1][2]["start"], 1.6)  # not the "con có đồng ý hông" before it
        self.assertEqual(dropped, [])

    def test_negation_dropped_inside_a_card_is_reported(self):
        _, dropped = self.align(["Dạ đau", "12 năm"])
        self.assertEqual(len(dropped), 1)
        self.assertIn("'không'", dropped[0])

    def test_number_dropped_anywhere_is_reported(self):
        _, dropped = self.align(["Dạ không đau"])
        self.assertIn("'12'", dropped[0])

    def test_order_and_unspoken_words_still_fail(self):
        for cards in (["không đau", "đau hông"], ["đau lắm"]):
            with self.assertRaises(ValueError):
                self.align(cards)


if __name__ == "__main__":
    unittest.main()


class FitAndSfxTest(unittest.TestCase):
    CAPS = [{"startFrame": 30, "endFrame": 59}, {"startFrame": 120, "endFrame": 149}]

    def test_text_accent_holds_until_the_next_caption(self):
        ov = {"id": "T", "type": "text", "segment": "E01", "start": 2.0, "end": 3.0}
        plan_edit.fit_to_captions([ov], self.CAPS, {"E01": 0.0}, FPS)
        self.assertEqual(ov["end"], 4.0)

    def test_text_accent_leaves_before_the_next_accent_across_a_cut(self):
        a = {"id": "A", "type": "text", "segment": "E01", "start": 0.5, "end": 3.0}
        b = {"id": "B", "type": "text", "segment": "E02", "start": 0.0, "end": 1.5}
        plan_edit.fit_to_captions([a, b], [], {"E01": 0.0, "E02": 2.0}, FPS)
        self.assertEqual(a["end"], 2.0)

    def test_text_accent_stops_at_its_own_cut(self):
        ov = {"id": "A", "type": "text", "segment": "E01", "start": 0.3, "end": 1.5}
        plan_edit.fit_to_captions([ov], [{"startFrame": 150, "endFrame": 180}], {"E01": 0.0, "E02": 3.0}, FPS)
        self.assertEqual(ov["end"], 3.0)

    def test_accent_into_broll_stays_its_minimum_there(self):
        b = {"id": "B", "type": "broll", "segment": "E02", "start": 0.0, "end": 3.0}
        a = {"id": "A", "type": "text", "segment": "E01", "start": 1.0, "end": 2.2}
        plan_edit.hold_on_broll([a, b], {"E01": 0.0, "E02": 2.0}, FPS)
        self.assertEqual(a["end"], 3.2)  # 1.2 s over the B-roll

    def test_accent_on_broll_gives_way_to_the_next_accent(self):
        b = {"id": "B", "type": "broll", "segment": "E02", "start": 0.0, "end": 3.0}
        a = {"id": "A", "type": "text", "segment": "E01", "start": 1.0, "end": 2.2}
        n = {"id": "N", "type": "text", "segment": "E02", "start": 0.6, "end": 2.0}
        plan_edit.hold_on_broll([a, b, n], {"E01": 0.0, "E02": 2.0}, FPS)
        self.assertEqual(a["end"], 2.6)

    def test_punchzoom_holds_to_the_cut(self):
        ov = {"id": "Z", "type": "fx", "fx": "punchzoom", "segment": "E01", "start": 1.0, "end": 2.0}
        plan_edit.hold_to_cut(edit_with([]), [ov])
        self.assertEqual(ov["end"], 4.0)

    def test_caption_icon_takes_its_card_frames(self):
        ov = {"id": "I", "type": "icon", "anchor": "caption", "segment": "E01", "start": 1.1, "end": 1.5}
        plan_edit.fit_to_captions([ov], self.CAPS, {"E01": 0.0}, FPS)
        self.assertEqual((ov["start"], ov["end"]), (1.0, 2.0))

    def test_sfx_on_overlay_lands_on_last_beat(self):
        ovs = [{"id": "T", "segment": "E02", "start": 1.0, "beats": [0.0, 0.5]}]
        edit = {"sfx": [{"id": "S", "on": "T", "start": 0.1}, {"id": "S2", "on": "T", "beat": 0}, {"id": "S3", "segment": "E01", "start": 2}]}
        out = plan_edit.resolve_sfx(edit, ovs, FPS)
        self.assertEqual([(c["segment"], c["start"]) for c in out], [("E02", 1.6), ("E02", 1.0), ("E01", 2)])

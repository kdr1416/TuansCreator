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
        return plan_edit.resolve_accents(edit_with([ov], length), segs, FPS, 1.2)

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
        self.assertAlmostEqual(ov["end"] - ov["start"], 1.2)
        self.assertEqual(ov["beats"], [0.0])

    def test_icon_stays_in_its_segment(self):
        (ov,), _ = self.resolve({"id": "I", "type": "icon", "segment": "E01", "say": "hết"}, length=2.9)
        self.assertEqual(ov["end"], 2.9)

    def test_hold_until_broll_end(self):
        segs = {"E01": plan_edit.split_words(TRANSCRIPT["clips"]["V1"]["words"])}
        edit = edit_with([{"id": "T", "type": "text", "segment": "E01", "text": "SỢ", "say": "sợ", "holdUntil": "B"},
                          {"id": "B", "type": "broll", "segment": "E01", "start": 0, "end": 3.9}])
        (ov, _), issues = plan_edit.resolve_accents(edit, segs, FPS, 1.2)
        self.assertEqual((ov["end"], issues), (3.9, []))
        edit["overlays"][0]["holdUntil"] = "X"
        _, issues = plan_edit.resolve_accents(edit, segs, FPS, 1.2)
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


class CaptionsForgottenTest(unittest.TestCase):
    SAY = {"id": "T", "type": "text", "segment": "E01", "text": "*SỢ HẾT*", "say": "sợ hết"}

    def codes(self, segment, overlays):
        edit = edit_with(overlays, phrase=True)
        edit["segments"][0].update(segment)
        return [code for code, _ in plan_edit.plan(edit, TRANSCRIPT, FPS)["issues"]]

    def test_accent_over_automatic_captions_stops(self):  # nothing hides them, so they would be drawn over each other
        self.assertEqual(self.codes({}, [self.SAY]), ["CAPTION_MISSING"])

    def test_none_wanted_and_no_accent_are_fine(self):
        self.assertEqual(self.codes({"captions": []}, [self.SAY]), [])
        self.assertEqual(self.codes({}, []), [])
        self.assertEqual(self.codes({}, [{**self.SAY, "keepCaptions": True}]), [])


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


class TextOverlapTest(unittest.TestCase):
    """Text on text, seen only in rendered frames until now (28/12/2026): judged on the planned frames."""
    SAID = "chạm vào thấy mềm mại như là ngực thật"

    def codes(self, overlays, captions=None):
        words = [{"word": w, "start": 12.1 + 0.2 * i, "end": 12.3 + 0.2 * i} for i, w in enumerate(self.SAID.split())]
        edit = {"captionStyle": {"phrase": True, "size": 86, "top": 450}, "overlays": overlays, "segments": [
            {"id": "E01", "clip": "V1", "in": 10.0, "out": 12.0},
            {"id": "E02", "clip": "V1", "in": 12.0, "out": 16.0, "captions": [captions or self.SAID]}]}
        return [code for code, _ in plan_edit.plan(edit, {"clips": {"V1": {"words": words}}}, FPS)["issues"]]

    @staticmethod
    def text(oid, seg, start, end, **more):
        return {"id": oid, "type": "text", "segment": seg, "text": "CON *MẮT*", "start": start, "end": end, **more}

    def test_two_accents_in_the_same_place(self):
        broll = {"id": "B", "type": "broll", "segment": "E02", "start": 0.0, "end": 4.0}
        a = self.text("A", "E02", 0.0, 2.0, keepCaptions=True)
        for b, want in ((self.text("N", "E02", 1.5, 3.5, keepCaptions=True), ["ACCENT_OVERLAP"]),
                        (self.text("N", "E02", 1.5, 3.5, keepCaptions=True, top=600), []),
                        (self.text("N", "E02", 2.0, 3.5, keepCaptions=True), [])):
            self.assertEqual(self.codes([broll, a, b]), want)

    def test_accent_box_wraps_where_the_browser_does(self):  # rendered frames: one line, not the two of fitSize's margin
        self.assertEqual(plan_edit.accent_box({"text": "Con mắt *y chang*", "size": 88, "top": 190}, 260), (190, 278))
        self.assertEqual(plan_edit.accent_box({"text": "Chỉnh\ngóc ngoài", "size": 116, "top": 190}, 260), (190, 428))

    def test_caption_over_the_fading_accent_is_fine(self):
        broll = {"id": "B", "type": "broll", "segment": "E02", "start": 0.0, "end": 0.1}
        for end, want in ((2.16, []), (2.3, ["CAPTION_ON_ACCENT"])):  # the caption comes in at 2.1 s
            self.assertEqual(self.codes([broll, self.text("A", "E01", 0.5, end, keepCaptions=True, top=190)]), want)

    def test_accent_tail_held_over_broll_hides_its_captions(self):
        broll = {"id": "B", "type": "broll", "segment": "E02", "start": 0.0, "end": 4.0}
        self.assertEqual(self.codes([broll, self.text("A", "E01", 0.5, 2.1)]), ["ACCENT_TAIL_ON_BROLL"])
        self.assertEqual(self.codes([broll, self.text("A", "E01", 0.5, 2.0)]), [])

    def test_two_line_caption_after_broll_grows_into_the_accent(self):
        def codes(broll_end, captions=None):
            return self.codes([{"id": "B", "type": "broll", "segment": "E02", "start": 0.0, "end": broll_end},
                               self.text("A", "E01", 0.5, 2.2, keepCaptions=True, top=190)], captions)
        self.assertEqual(codes(0.2), ["CAPTION_ON_ACCENT"])
        self.assertEqual(codes(0.2, "chạm vào thấy mềm mại"), [])  # one line stays below it
        self.assertEqual(codes(4.0), [])  # over B-roll the caption sits in the bottom zone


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

    def test_accent_across_a_cut_stops_at_the_next_cut(self):
        ov = {"id": "O1", "type": "text", "segment": "E01", "start": 1.0, "end": 3.0}
        plan_edit.fit_to_captions([ov], [{"startFrame": 135, "endFrame": 180}], {"E01": 0.0, "E02": 2.0, "E03": 4.0}, FPS)
        self.assertEqual(ov["end"], 4.0)

    def test_accent_into_broll_stays_its_minimum_there(self):
        b = {"id": "B", "type": "broll", "segment": "E02", "start": 0.0, "end": 3.0}
        a = {"id": "A", "type": "text", "segment": "E01", "start": 1.0, "end": 2.2}
        plan_edit.hold_on_broll([a, b], {"E01": 0.0, "E02": 2.0}, FPS, 1.2)
        self.assertEqual(a["end"], 3.2)  # 1.2 s over the B-roll

    def test_one_clip_across_segments_is_one_broll(self):
        b1 = {"id": "B1", "type": "broll", "segment": "E01", "assetId": "BR", "sourceIn": 0, "start": 0.5, "end": 2.0}
        b2 = {"id": "B2", "type": "broll", "segment": "E02", "assetId": "BR", "sourceIn": 1.5, "start": 0.0, "end": 3.0}
        a = {"id": "A", "type": "text", "segment": "E01", "start": 0.9, "end": 2.2}
        plan_edit.hold_on_broll([a, b1, b2], {"E01": 0.0, "E02": 2.0}, FPS, 1.2)
        self.assertEqual(a["end"], 2.2)
        plan_edit.hold_on_broll([a, b1, {**b2, "assetId": "BR9"}], {"E01": 0.0, "E02": 2.0}, FPS, 1.2)
        self.assertEqual(a["end"], 3.2)

    def test_accent_on_broll_gives_way_to_the_next_accent(self):
        b = {"id": "B", "type": "broll", "segment": "E02", "start": 0.0, "end": 3.0}
        a = {"id": "A", "type": "text", "segment": "E01", "start": 1.0, "end": 2.2}
        n = {"id": "N", "type": "text", "segment": "E02", "start": 0.6, "end": 2.0}
        plan_edit.hold_on_broll([a, b, n], {"E01": 0.0, "E02": 2.0}, FPS, 1.2)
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

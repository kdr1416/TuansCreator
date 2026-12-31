import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import tools.build_edit as build_edit
from tools.transcribe import timecode, words_from_segments

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engines/remotion"
WORDS = [(" Xin", 0.50, 0.70), (" chào,", 0.70, 1.00), (" tôi", 1.30, 1.45), (" là", 1.45, 1.60),
         (" bác", 1.60, 1.85), (" sĩ.", 1.85, 2.20), (" Hãy", 3.00, 3.20), (" siêu", 3.20, 3.50),
         (" âm", 3.50, 3.70), (" tuyến", 3.70, 4.00), (" vú", 4.00, 4.20), (" định", 4.20, 4.50), (" kỳ.", 4.50, 4.90)]


class BuildEditTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        patch = mock.patch.object(build_edit, "ROOT", self.root)
        patch.start()
        self.addCleanup(patch.stop)
        self.ep = self.root / "episodes/demo"
        media = self.ep / "source/media/approved-candidates"
        media.mkdir(parents=True)
        for name in ("V1.mp4", "B1.webp"):
            (media / name).write_bytes(b"x")
        (self.ep / "source/transcript.json").write_text(json.dumps({"clips": {"V1": {"duration": 6.0, "words": [
            {"word": w, "start": a, "end": b} for w, a, b in WORDS]}}}, ensure_ascii=False), encoding="utf-8")
        self.edit = {"revision": "E-01", "transcript": "source/transcript.json", "segments": [
            {"id": "E01", "clip": "V1", "in": 0.4, "out": 2.3, "text": "Xin chào, tôi là bác sĩ.", "noClaimReason": "chào"},
            {"id": "E02", "clip": "V1", "in": 2.9, "out": 5.0, "text": "Hãy siêu âm tuyến vú định kỳ.", "claimIds": ["C01"]},
        ], "overlays": [
            {"id": "O1", "type": "broll", "segment": "E02", "start": 0.0, "end": 1.5, "assetId": "B1"},
            {"id": "O2", "type": "text", "segment": "E02", "start": 0.5, "end": 2.0, "text": "Siêu âm định kỳ"},
        ]}

    def build(self):
        (self.ep / "edit.json").write_text(json.dumps(self.edit, ensure_ascii=False), encoding="utf-8")
        return build_edit.build_props("demo")

    def test_frames_are_cumulative_and_map_to_source(self):
        props = self.build()
        a, b = props["segments"]
        self.assertEqual((a["startFrame"], a["durationFrames"], a["sourceStartFrame"]), (0, 57, 12))
        self.assertEqual((b["startFrame"], b["durationFrames"], b["sourceStartFrame"]), (57, 63, 87))
        self.assertEqual(b["sourceEndFrame"] - b["sourceStartFrame"], b["durationFrames"])
        self.assertEqual(props["durationInFrames"], a["durationFrames"] + b["durationFrames"])
        self.assertEqual(a["src"], "media/V1.mp4")

    def test_captions_follow_kept_words_and_claims(self):
        captions = self.build()["captions"]
        self.assertEqual([c["text"] for c in captions], ["Xin chào, tôi là bác sĩ.", "Hãy siêu âm tuyến vú định kỳ."])
        self.assertEqual([c["claimId"] for c in captions], ["NO-CLAIM", "C01"])
        self.assertEqual(captions[0]["endFrame"], 56)
        self.assertEqual(captions[1]["startFrame"], 57)

    def test_overlays_and_media_map(self):
        props = self.build()
        broll, text = props["overlays"]
        self.assertEqual((broll["startFrame"], broll["durationFrames"], broll["src"]), (57, 45, "media/B1.webp"))
        self.assertEqual((text["startFrame"], text["text"]), (72, "Siêu âm định kỳ"))
        self.assertEqual(props["media"], {"media/B1.webp": "source/media/approved-candidates/B1.webp",
                                          "media/V1.mp4": "source/media/approved-candidates/V1.mp4"})

    def test_broll_fade_is_opt_in(self):
        self.assertNotIn("fadeIn", self.build()["overlays"][0])
        self.edit["overlays"][0].update({"fadeIn": True, "fadeOut": False})
        broll = self.build()["overlays"][0]
        self.assertTrue(broll["fadeIn"])
        self.assertNotIn("fadeOut", broll)

    def test_anim_runs_under_next_broll(self):  # no footage flash between an anim and the B-roll after it
        b = self.edit["overlays"][0]
        self.edit["overlays"].insert(0, {"id": "A0", "type": "anim", "scene": "breast", "segment": b["segment"], "start": 0.0,
                                         "end": b["start"], "keys": [{"t": 0}]})
        b["fadeIn"] = True
        anim, broll = self.build()["overlays"][:2]
        self.assertEqual(anim["startFrame"] + anim["durationFrames"], broll["startFrame"] + 7)

    def test_text_note_passes_through(self):
        self.edit["overlays"].append({"id": "T1", "type": "text", "segment": self.edit["segments"][0]["id"],
                                      "start": 0.0, "end": 1.0, "text": "5.500 USD", "note": "theo lời người bệnh"})
        accent = self.build()["overlays"][-1]
        self.assertEqual((accent["text"], accent["note"]), ("5.500 USD", "theo lời người bệnh"))

    def test_hand_written_captions_align_to_speech(self):
        self.edit["segments"][1]["captions"] = ["Hãy siêu âm", "tuyến vú *định kỳ*."]
        a, b = self.build()["captions"][1:]
        self.assertEqual((a["text"], a["startFrame"], a.get("spans")), ("Hãy siêu âm", 57, None))
        self.assertEqual((b["text"], b["spans"]), ("tuyến vú định kỳ.", [["tuyến vú ", False], ["định kỳ", True], [".", False]]))
        self.assertEqual(b["startFrame"], 57 + round((3.70 - 2.9) * 30))

    def test_captions_may_drop_but_not_change_speech(self):
        self.edit["segments"][1]["captions"] = ["Hãy siêu âm tuyến vú thường xuyên."]
        with self.assertRaises(ValueError):
            self.build()
        self.edit["segments"][1]["captions"] = ["tuyến vú Hãy siêu âm"]  # out of spoken order
        with self.assertRaises(ValueError):
            self.build()
        self.edit["segments"][1]["captions"] = ["Hãy siêu âm tuyến vú."]  # Mức 1: dropping words is allowed
        self.assertEqual(self.build()["captions"][-1]["text"], "Hãy siêu âm tuyến vú.")

    def test_effects_are_opt_in_and_validated(self):
        props = self.build()
        self.assertNotIn("transIn", props["segments"][1])
        self.assertNotIn("enter", props["overlays"][0])
        self.assertNotIn("motion", props["overlays"][1])
        self.edit["segments"][1]["transIn"] = "whip"
        self.edit["overlays"][0]["enter"] = "iris"
        self.edit["overlays"][1]["motion"] = "slam"
        props = self.build()
        self.assertEqual(props["segments"][1]["transIn"], "whip")
        self.assertEqual(props["overlays"][0]["enter"], "iris")
        self.assertEqual(props["overlays"][1]["motion"], "slam")
        self.assertNotIn("tone", props["overlays"][0])
        self.edit["overlays"][0]["tone"] = 0.85
        self.assertEqual(self.build()["overlays"][0]["tone"], 0.85)
        self.edit["overlays"][0]["tone"] = 0.3
        with self.assertRaises(ValueError):
            self.build()
        self.assertNotIn("tailFrames", props["segments"][1])
        self.edit["segments"][1]["tailFrames"] = 3
        self.edit["overlays"][0]["tone"] = 0.85
        self.assertEqual(self.build()["segments"][1]["tailFrames"], 3)
        self.edit["segments"][1]["tailFrames"] = 12
        with self.assertRaises(ValueError):
            self.build()
        self.edit["segments"][1]["tailFrames"] = 3
        self.edit["cine"] = {"rack": True, "leak": [self.edit["segments"][1]["id"]]}
        self.assertEqual(self.build()["cine"], {"rack": True, "leak": [self.edit["segments"][1]["id"]]})
        self.edit["cine"] = {"leak": ["nope"]}
        with self.assertRaises(ValueError):
            self.build()
        del self.edit["cine"]

    def test_broll_never_flashes_footage(self):
        # B-roll 1 ends at the cut (fade-out dropped); B-roll 2 fades in over it (B-roll 1 held 7 frames longer)
        self.edit["overlays"][:1] = [
            {"id": "O0", "type": "broll", "segment": "E01", "start": 0.5, "end": 1.9, "assetId": "B1", "fadeOut": True},
            {"id": "O1", "type": "broll", "segment": "E02", "start": 0.0, "end": 1.5, "assetId": "B1", "enter": "pop", "fadeOut": True}]
        a, b = self.build()["overlays"][:2]
        self.assertNotIn("fadeOut", a)
        self.assertEqual(a["startFrame"] + a["durationFrames"], b["startFrame"] + 7)
        self.assertEqual((b["fadeIn"], "enter" in b), (True, False))  # dissolves over B-roll 1, no pop
        self.assertTrue(b["fadeOut"])  # ends mid-segment: keeps its dissolve

    def test_accent_top_moves_text_only(self):
        self.edit["overlays"][1]["top"] = 480
        self.assertEqual(self.build()["overlays"][1]["top"], 480)
        for ov, top in ((1, 40), (0, 480)):  # off-frame; not a text accent
            self.edit["overlays"][1].pop("top", None)
            self.edit["overlays"][ov]["top"] = top
            with self.assertRaises(ValueError):
                self.build()
            self.edit["overlays"][ov].pop("top")

    def test_style_effects_reach_props(self):
        self.edit["overlays"].append({"id": "F1", "type": "fx", "fx": "speedlines", "segment": "E02", "start": 0.0, "end": 2.0})
        self.edit["overlays"][1].update(motion="burst", mark="check")
        with self.assertRaises(ValueError):  # no style: punchy keys are unknown
            self.build()
        styles = self.root / "core/profiles/footage-edit/styles"
        styles.mkdir(parents=True)
        shutil.copy(ROOT / "core/profiles/footage-edit/styles/footage-edit-punchy.json", styles)
        (self.ep / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": "footage-edit-punchy"}),
                                              encoding="utf-8")
        props = self.build()
        self.assertEqual(props["style"], "footage-edit-punchy")
        self.assertEqual((props["overlays"][1]["motion"], props["overlays"][1]["mark"]), ("burst", "check"))
        self.assertEqual((props["overlays"][2]["fx"], props["overlays"][2]["durationFrames"]), ("speedlines", 60))
        self.edit["overlays"][2]["end"] = 1.0  # speed lines run 2–5s
        with self.assertRaises(ValueError):
            self.build()
        self.edit["overlays"][2]["end"] = 2.0
        self.edit["overlays"][0]["enter"] = "float"  # needs a cut-out PNG
        with self.assertRaises(ValueError):
            self.build()
        del self.edit["overlays"][0]["enter"]
        self.edit["overlays"][1].update(motion="pop", text="Không đau\n*không nghỉ*", list=True)
        del self.edit["overlays"][1]["mark"]
        self.assertTrue(self.build()["overlays"][1]["list"])
        self.edit["overlays"][1]["mark"] = "implant"  # one row per size: volume, projection, diameter
        with self.assertRaises(ValueError):  # two rows
            self.build()
        self.edit["overlays"][1]["text"] = "Thể tích\nĐộ nhô\nĐường kính"
        self.assertEqual(self.build()["overlays"][1]["mark"], "implant")
        del self.edit["overlays"][1]["list"]
        with self.assertRaises(ValueError):
            self.build()
        del self.edit["overlays"][1]["mark"]
        self.edit["overlays"][1]["list"] = True
        self.edit["overlays"][1]["text"] = "Không đau"  # a checklist needs rows
        with self.assertRaises(ValueError):
            self.build()
        del self.edit["overlays"][1]["list"]
        self.edit["overlays"][1].update(motion="press", text="Không *đau*", wordAt=[0, 0.5])
        self.assertEqual(self.build()["overlays"][1]["wordAt"], [0, 15])
        self.edit["overlays"][1]["motion"] = "stone"
        self.assertEqual(self.build()["overlays"][1]["motion"], "stone")
        for bad in ({"text": "*Không đau*"}, {"motion": "warp", "text": "*Không* đau"}, {"text": "Không *đau*", "lead": "Mổ xong"}, {"lead": "", "wordAt": None}):
            self.edit["overlays"][1].update(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.build()

    def test_demo_effects_and_annotations(self):
        self.edit["segments"][1]["transIn"] = "wipe"  # rejected by the Owner 27/11
        with self.assertRaises(ValueError):
            self.build()
        self.edit["segments"][1].pop("transIn")
        for rejected in ("card", "kenburns"):  # rejected by the Owner 27/11
            self.edit["overlays"][0]["enter"] = rejected
            with self.assertRaises(ValueError):
                self.build()
        self.edit["overlays"][0]["enter"] = "split"
        text = self.edit["overlays"][1].get("text")
        for bad in ("Khoảng *6 tháng*", "Một hai ba *bốn*"):
            self.edit["overlays"][1].update({"motion": "stack", "text": bad})
            with self.assertRaises(ValueError):
                self.build()
        self.edit["overlays"][1].update({"motion": "stack", "text": "Mắt *bụp*"})
        self.build()
        self.edit["overlays"][1]["text"] = text
        self.edit["overlays"][1]["motion"] = "marker"
        self.edit["overlays"].append({"id": "A1", "type": "annotation", "segment": "E02", "start": 0.0, "end": 1.0,
                                      "shape": "circle", "box": [20, 80, 30, 15]})
        props = self.build()
        self.assertEqual(props["overlays"][0]["enter"], "split")
        self.assertEqual(props["overlays"][2]["box"], [20.0, 80.0, 30.0, 15.0])
        for bad in ({"shape": "star"}, {"box": [20, 80, 30]}, {"box": [20, 80, 30, 150]}):
            self.edit["overlays"][2].update(bad)
            with self.assertRaises(ValueError):
                self.build()
            self.edit["overlays"][2].update({"shape": "circle", "box": [20, 80, 30, 15]})
        self.edit["overlays"][0]["tone"] = 0.85
        self.edit["segments"][1]["transIn"] = "spin"
        with self.assertRaises(ValueError):
            self.build()

    def test_sfx_cues_land_on_the_output_timeline(self):
        self.assertNotIn("sfx", self.build())
        (self.ep / "source/sfx").mkdir(parents=True)
        (self.ep / "source/sfx/kick.mp3").write_bytes(b"x")
        self.edit["media"] = {"S2": "source/sfx/kick.mp3"}
        self.edit["sfx"] = [{"id": "X1", "assetId": "S2", "segment": "E02", "start": -0.1, "volume": 0.4, "length": 0.3,
                             "trimStart": 1.5}]
        props = self.build()
        self.assertEqual(props["sfx"], [{"id": "X1", "src": "media/S2.mp3", "startFrame": 54, "volume": 0.4,
                                         "startFrom": 45, "durationFrames": 9}])
        self.assertEqual(props["media"]["media/S2.mp3"], "source/sfx/kick.mp3")

    def test_aroll_grade_is_opt_in(self):
        self.assertNotIn("grade", self.build())
        self.edit["grade"] = {"saturation": 0.8}
        self.assertEqual(self.build()["grade"], {"saturation": 0.8, "red": 1.0, "blue": 1.0, "gamma": 1.0, "contrast": 1.0})

    def test_missing_media_is_an_error(self):
        self.edit["overlays"][0]["assetId"] = "B9"
        with self.assertRaises(FileNotFoundError):
            self.build()

    def test_phrase_cards_follow_their_words_and_mark_the_patient(self):
        self.edit["captionStyle"] = {"phrase": True}
        self.edit["segments"][0]["captions"] = ["Xin chào, | tôi là", "BN: bác sĩ."]
        a, b = self.build()["captions"][:2]
        # "Xin chào," and "tôi là" are each < 1.2 s: merged into one card on the first word (no lead)
        self.assertEqual((a["text"], a["startFrame"], a["endFrame"]), ("Xin chào, tôi là", 3, 35))
        self.assertNotIn("speaker", a)
        # the patient's answer is the Q&A exception to the 1.2 s minimum and stops at the cut
        self.assertEqual((b["text"], b["startFrame"], b["endFrame"], b["speaker"]), ("bác sĩ.", 36, 56, "patient"))

    def test_multiword_asr_tokens_split_for_captions(self):
        words = build_edit.split_words([{"word": " can thiệp", "start": 1.0, "end": 1.4}])
        self.assertEqual([(w["word"], w["start"], w["end"]) for w in words], [("can", 1.0, 1.15), ("thiệp", 1.15, 1.4)])

    def test_long_speech_splits_into_caption_cards(self):
        words = [{"word": f" từ{i}", "start": i * 0.3, "end": i * 0.3 + 0.25} for i in range(30)]
        chunks = build_edit.chunk_captions(words)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(" ".join(w["word"].strip() for w in c)) <= build_edit.CAPTION_MAX_CHARS for c in chunks))


class TranscribeTest(unittest.TestCase):
    def test_converts_faster_whisper_segments(self):
        word = SimpleNamespace(word=" chào", start=0.71234, end=1.0, probability=0.987)
        seg = SimpleNamespace(start=0.5, end=1.0, text=" Xin chào", words=[word])
        words, lines = words_from_segments([seg])
        self.assertEqual(words, [{"word": " chào", "start": 0.712, "end": 1.0, "prob": 0.987}])
        self.assertEqual(lines, [{"start": 0.5, "end": 1.0, "text": "Xin chào"}])
        self.assertEqual(timecode(75.5), "01:15.500")


class RemotionEngineFilesTest(unittest.TestCase):
    """The engine reuses the Kit and reads exactly what build_edit writes."""

    def test_versions_are_pinned(self):
        package = json.loads((ENGINE / "package.json").read_text(encoding="utf-8"))
        for name, version in {**package["dependencies"], **package["devDependencies"]}.items():
            with self.subTest(package=name):
                self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertEqual(package["dependencies"]["remotion"], package["dependencies"]["@remotion/cli"])

    def test_kit_paths_exist(self):
        kit = (ENGINE / "src/kit/load-kit.tsx").read_text(encoding="utf-8")
        target = re.search(r'from "([^"]*edopi-motion-kit\.js)"', kit).group(1)
        self.assertTrue((ENGINE / "src/kit" / target).resolve().is_file())
        sync = (ENGINE / "scripts/sync-public.mjs").read_text(encoding="utf-8")
        self.assertIn('"edopi-tokens.css"', sync)
        self.assertTrue((ROOT / "brand/components/edopi-tokens.css").is_file())
        self.assertTrue((ROOT / "brand/fonts").is_dir())

    def test_props_type_matches_build_edit(self):
        types = (ENGINE / "src/types.ts").read_text(encoding="utf-8")
        for key in ("durationInFrames", "segments", "overlays", "captions", "media", "sourceStartFrame",
                    "sourceEndFrame", "startFrame", "durationFrames", "claimId", "voiceCueId", "fx?", "mark?", "fill?", "style?"):
            with self.subTest(key=key):
                self.assertIn(f"{key}:", types)


class RenderScenesTest(unittest.TestCase):
    """tools.render_scenes reads the same timeline and scene folders as the tai-kham render."""

    def test_timeline_and_scene_folders_resolve(self):
        from tools.render_scenes import load_timeline, scene_dirs
        episode = ROOT / "episodes/tai-kham"
        timeline = load_timeline(episode)
        ids = [s["sceneId"] for s in timeline["scenes"]]
        dirs = scene_dirs(episode / "review/kit-v01-trials", ids)
        self.assertEqual(len(dirs), 9)
        self.assertEqual(dirs["S05"].name, "S05-biopsy")
        self.assertEqual(timeline["totalFrames"], 2376)

    def test_scene_folder_must_be_unique(self):
        from tools.render_scenes import scene_dirs
        with tempfile.TemporaryDirectory() as folder:
            for name in ("S01-a", "S01-b"):
                (Path(folder) / name).mkdir()
                (Path(folder) / name / "index.html").write_text("x", encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                scene_dirs(Path(folder), ["S01"])

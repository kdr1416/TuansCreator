"""Every tool works with the numbers of the episode it is given: shared, then its kind of video, then its style."""
import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

from tools import build_edit, check_render, cut_breath, frame_kit, lint_edit, lint_scene, master_audio, master_edit, plan_edit
from videocreator_harness import settings

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "repo"
BASE, PUNCHY = "footage-edit", "footage-edit-punchy"
RULES, STYLE = f"{BASE}/rules.json", f"{BASE}/styles/{PUNCHY}.json"
WORDS = [{"word": f" {w}", "start": i * 0.4, "end": i * 0.4 + 0.3} for i, w in enumerate("xin chào các bạn hôm nay tôi nói về túi ngực".split())]


class KindNumbersTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        shutil.copytree(FIXTURE, self.root, dirs_exist_ok=True)
        patches = [mock.patch.dict(os.environ, VIDEO_SETTINGS_ROOT=str(self.root))]
        patches += [mock.patch.object(tool, "ROOT", self.root) for tool in (build_edit, cut_breath, master_audio, master_edit)
                    if hasattr(tool, "ROOT")]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def put(self, path, **changes):
        file = self.root / "core" / "profiles" / path
        old = json.loads(file.read_text(encoding="utf-8"))
        file.write_text(json.dumps({**old, **changes}), encoding="utf-8")

    def episode(self, profile=BASE, style=PUNCHY, **edit):
        """A one-segment episode folder of this kind."""
        ep = self.root / "episodes" / (style or profile)
        (ep / "source/media/approved-candidates").mkdir(parents=True, exist_ok=True)
        (ep / "source/media/approved-candidates/V1.mp4").write_bytes(b"x")
        kind = {"profile": profile, **({"style": style} if style else {})}
        (ep / "episode.json").write_text(json.dumps(kind), encoding="utf-8")
        (ep / "source/transcript.json").write_text(json.dumps({"clips": {"V1": {"duration": 6.0, "words": WORDS}}}), encoding="utf-8")
        text = "".join(w["word"] for w in WORDS).strip()
        self.edit = {"revision": "E", "transcript": "source/transcript.json", "overlays": [],
                     "segments": [{"id": "E01", "clip": "V1", "in": 0, "out": 5, "text": text, "noClaimReason": "x"}], **edit}
        (ep / "edit.json").write_text(json.dumps(self.edit), encoding="utf-8")
        return ep

    def props(self, style=PUNCHY, **edit):
        return build_edit.build_props(self.episode(style=style, **edit).name)

    def lint(self, style=PUNCHY, **edit):
        ep = self.episode(style=style, **edit)
        found = lint_edit.lint_edit(ep / "edit.json", episode_path=ep / "episode.json", claims_path=ep / "claims.csv", assets_path=ep / "assets.csv")
        return {i["code"]: i for i in found["blockers"] + found["warnings"]}

    def run_quiet(self, main, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue() + err.getvalue()

    def test_two_styles_two_captions(self):
        self.put(STYLE, settings={"caption": {"size": 78}})
        self.assertEqual(self.props(captionStyle="settings")["captionStyle"]["size"], 78)
        self.assertEqual(self.props(None, captionStyle="settings")["captionStyle"]["size"], 86)

    def test_accent_numbers_follow_the_style(self):
        self.put(STYLE, settings={"accent": {"min_sec": 2, "top": 400}})
        said = [{"id": "A", "type": "text", "segment": "E01", "text": "XIN", "say": "xin"}]
        for style, seconds, top in ((PUNCHY, 2, 400), (None, 1.2, None)):
            overlay = self.props(style, overlays=said)["overlays"][0]
            self.assertEqual((overlay["durationFrames"], overlay.get("top")), (seconds * 30, top))

    def test_card_and_line_limits_follow_the_style(self):
        self.put(STYLE, settings={"caption": {"min_sec": 2.5, "max_chars": 12}, "effects": {"mono_max_sec": 1, "speedlines_sec": [1, 1.5]}})
        self.assertGreater(len(self.props()["captions"]), len(self.props(None)["captions"]))
        cards = {"segments": [{"id": "E01", "clip": "V1", "in": 0, "out": 5, "captions": ["xin chào các bạn hôm nay | tôi nói về túi ngực"]}],
                 "overlays": [], "captionStyle": {"phrase": True}}
        for style, count in ((PUNCHY, 1), (None, 2)):  # the first card can stay 2.4 s
            planned = plan_edit.plan(cards, {"clips": {"V1": {"words": WORDS}}}, 30, settings.load(style=style))
            self.assertEqual(len(planned["captions"]), count)
        lines = [{"id": "F", "type": "fx", "fx": "speedlines", "segment": "E01", "start": 0, "end": 1.2}]
        self.assertEqual(self.props(overlays=lines)["overlays"][0]["durationFrames"], 36)
        self.put(STYLE, settings={})
        with self.assertRaisesRegex(ValueError, "2–5s"):
            self.props(overlays=lines)

    def test_mono_length_follows_the_style(self):
        mono = [{"id": "F", "type": "fx", "fx": "mono", "segment": "E01", "start": 0, "end": 2}]
        self.assertNotIn("FX_LENGTH", self.lint(overlays=mono))
        self.put(STYLE, settings={"effects": {"mono_max_sec": 1}})
        self.assertIn("(> 1s)", self.lint(overlays=mono)["FX_LENGTH"]["detail"])

    def test_explainer_cut_uses_its_own_tail(self):
        self.put(RULES, lint_edit={"cut_tail_breath_sec": 0.5})
        ep = self.episode("explainer", None)
        (ep / "edit.json").unlink()
        with mock.patch.object(cut_breath, "_check_files", return_value=0) as check:
            self.run_quiet(cut_breath.main, "--episode", ep.name)
        self.assertEqual(check.call_args[0][1]["cut_tail_breath_sec"], 0.15)

    def test_master_takes_the_episodes_loudness(self):
        self.put(STYLE, settings={"master": {"lufs": -14, "peak_db": -2}})
        for style, volume, peak in ((PUNCHY, "12.0", "-2"), (None, "14.0", "-1")):  # target - voice (-20) + 6
            ep = self.episode(style=style)
            (ep / "build").mkdir(exist_ok=True)
            (ep / "build/props.json").write_text("{}")
            with mock.patch.multiple(master_edit, build_voice=mock.DEFAULT, build_sfx=mock.DEFAULT, master_main=mock.DEFAULT,
                                     measure=mock.Mock(side_effect=[{"lufs": -20.0}, {"lufs": -14.0 if style else -12.0}])) as fake:
                fake["master_main"].return_value = 0
                self.run_quiet(master_edit.main, "--episode", ep.name, "--video", "a.mp4", "--out", "b.mp4")
            argv = fake["master_main"].call_args[0][0]
            self.assertEqual((argv[argv.index("--volume") + 1], argv[argv.index("--max-tp") + 1]), (volume, peak))

    def master_passes(self, *argv):
        """How many passes master_audio makes when every one peaks at -1.5 dBTP."""
        with mock.patch.multiple(master_audio, _run_legacy=mock.DEFAULT, measure=mock.Mock(return_value={"lufs": -12.0, "dbtp": -1.5})) as fake:
            self.run_quiet(master_audio.main, "--in", "a.mp4", "--sfx", "a.wav", "--out", str(self.root / "b.mp4"), *argv)
        return fake["_run_legacy"].call_count

    def test_master_audio_takes_the_episodes_peak(self):
        self.put(STYLE, settings={"master": {"peak_db": -2}})
        ep = self.episode()
        self.assertGreater(self.master_passes("--episode", ep.name), 1)
        self.assertEqual(self.master_passes("--episode", ep.name, "--max-tp", "-1"), 1)

    def test_master_audio_without_episode_uses_shared(self):
        self.put(STYLE, settings={"master": {"peak_db": -2}})
        self.assertEqual(self.master_passes(), 1)

    def test_hold_and_levels_of_a_scene_follow_the_kind(self):
        def codes():
            found = lint_scene.lint_scene(scene, episode_id="x", scene_id="S03", episode_path=ep / "episode.json")
            return ["HOLD_DURATION_CHECK" in {i["code"] for i in found[kind]} for kind in ("blockers", "warnings")]
        ep = self.episode("explainer", None)
        scene = ep / "scene"
        scene.mkdir()
        (scene / "index.html").write_text("<p></p>", encoding="utf-8")
        (scene / "cues.json").write_text(json.dumps({"sceneId": "S03", "fps": 30, "durationFrames": 150, "holdStartFrame": 115,
                                                     "holdFrames": 35, "cues": []}), encoding="utf-8")
        self.assertEqual(codes(), [False, False])
        self.put("explainer/rules.json", settings={"explainer": {"hold_sec": 2}})
        self.assertEqual(codes(), [True, False])
        self.put("explainer/rules.json", levels={"HOLD_DURATION_CHECK": "warn"})
        self.assertEqual(codes(), [False, True])

    def test_page_takes_the_caption_size_of_its_episode(self):
        self.put(STYLE, settings={"caption": {"size": 78}})
        for folder, size in ((self.episode() / "review" / "frames", 78), (self.episode(style=None) / "review", 86), (self.root / "loose", 86)):
            folder.mkdir(parents=True, exist_ok=True)
            frame_kit.Frames(folder).page("A", "canvas", "<p></p>")
            self.assertIn(f"{size}px/1.0 Bebas", (folder / "A.html").read_text(encoding="utf-8"))

    def test_broken_kind_file_blocks_with_its_name(self):
        self.put(STYLE, settings={"caption": {"size": "to"}})
        path = f"core/profiles/{STYLE}"
        self.assertIn(path, self.lint()["PROFILE_RULES_INVALID"]["detail"])
        ep = self.root / "episodes" / PUNCHY
        found = lint_scene.lint_scene(ep, episode_id="x", episode_path=ep / "episode.json")
        self.assertIn(path, next(i["detail"] for i in found["blockers"] if i["code"] == "PROFILE_RULES_INVALID"))
        for main, *argv in ((master_edit.main, "--video", "a.mp4", "--out", "b.mp4"), (master_audio.main, "--in", "a", "--sfx", "b", "--out", "c")):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
                main(["--episode", PUNCHY, *argv])
            self.assertIn(path, err.getvalue())

    def test_broken_thresholds_block_the_render_check(self):
        self.put(STYLE, levels={"VOICE_LEVEL": "loud"})
        ep = self.episode()
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            cut_breath.main(["--episode", ep.name])
        self.assertIn(f"core/profiles/{STYLE}", err.getvalue())
        limit, how, issues = check_render.voice_rules(ep)
        self.assertEqual(([code for code, _ in issues], how), (["PROFILE_RULES_INVALID"], "warn"))
        self.assertIn(f"core/profiles/{STYLE}", issues[0][1])
        self.assertEqual(check_render.voice_rules(self.episode(style=None))[1:], ("warn", []))


class CardTest(unittest.TestCase):
    def test_card_has_no_number_from_settings(self):
        card = (Path(__file__).resolve().parents[1] / "docs/edit-fields.md").read_text(encoding="utf-8")
        self.assertIn("{accent.min_sec}", card)


if __name__ == "__main__":
    unittest.main()

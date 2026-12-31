"""brand/settings.json: one place for the numbers people tune (tools read it, .md files name them)."""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from harness.context import shared_numbers
from videocreator_harness import settings
from videocreator_harness.profile import HARD_LINT_RULES, PROFILES, load_profile_rules, load_style_rules

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "repo"  # every layer of numbers as shipped, laid out like the repo
TEMPLATE = FIXTURE / "brand" / "settings.json"
SHARED = json.loads(TEMPLATE.read_text(encoding="utf-8"))
PUNCHY = "footage-edit-punchy"


def with_settings(code: str, **changes) -> str:
    """Run code in a fresh Python whose settings file has these "group.key" values (tools read it at import)."""
    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    for name, value in changes.items():
        group, key = name.split("__")
        data[group][key] = value
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(FIXTURE, tmp, dirs_exist_ok=True)
        (Path(tmp) / "brand" / "settings.json").write_text(json.dumps(data), encoding="utf-8")
        done = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                              env={**os.environ, "VIDEO_SETTINGS_ROOT": tmp, "PYTHONIOENCODING": "utf-8"})
    if done.returncode:
        raise AssertionError(done.stderr)
    return done.stdout


def key_of(data: dict) -> str:
    """The deepest key of a one-branch dict."""
    key, value = next(iter(data.items()))
    return key_of(value) if isinstance(value, dict) and value else key


class LayersTests(unittest.TestCase):
    """Shared numbers, then the kind of video, then its style: a file writes only where it differs."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        shutil.copytree(FIXTURE, self.dir, dirs_exist_ok=True)

    def put(self, path, **changes):
        file = self.dir / "core" / "profiles" / path
        old = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
        file.write_text(json.dumps({**old, **changes}), encoding="utf-8")

    def test_later_layer_wins_per_leaf(self):
        self.put("footage-edit/rules.json", settings={"caption": {"size": 80}, "effects": {"sound": {"whip": "whoosh"}}})
        self.put(f"footage-edit/styles/{PUNCHY}.json", settings={"caption": {"size": 78}})
        self.assertEqual(settings.load(self.dir, "footage-edit", PUNCHY)["caption"]["size"], 78)
        self.assertEqual(settings.load(self.dir, style=PUNCHY)["caption"]["size"], 78)
        self.assertEqual(settings.load(self.dir, "footage-edit")["caption"]["size"], 80)
        self.assertEqual(settings.load(self.dir)["caption"]["size"], SHARED["caption"]["size"])
        self.assertEqual(settings.load(self.dir, "explainer"), SHARED)
        sound = settings.load(self.dir, "footage-edit")["effects"]["sound"]
        self.assertEqual(sound, {**SHARED["effects"]["sound"], "whip": "whoosh"})
        self.assertEqual(settings.resolve("caption.size", self.dir, PUNCHY), 78)
        self.assertEqual(settings.fill("{caption.size}", self.dir, profile="footage-edit"), "80")
        self.assertEqual([path for path, _ in settings.layers(self.dir, "footage-edit", PUNCHY)],
                         ["brand/settings.json", "core/profiles/footage-edit/rules.json", f"core/profiles/footage-edit/styles/{PUNCHY}.json"])

    def test_wrong_layer_names_the_file_and_the_key(self):
        for bad in ({"capton": {"size": 80}}, {"caption": {"siz": 80}}, {"caption": {"size": "to"}}, {"caption": {"font": "barlow"}},
                    {"words": {}}, {"explainer": {"ring_max": 1}}, {"effects": {"sound": {"khong-co": "pop"}}}, {"caption": 5}):
            with self.subTest(bad=bad):
                self.put("footage-edit/rules.json", settings=bad)
                with self.assertRaisesRegex(ValueError, r"core/profiles/footage-edit/rules\.json.*" + key_of(bad)):
                    settings.load(self.dir, "footage-edit")
                settings.load(self.dir, "explainer")  # the other kind still works
                self.assertIn("footage-edit", [k["id"] for k in settings.kinds(self.dir)])

    def test_broken_file_names_itself(self):
        (self.dir / "core/profiles/footage-edit/rules.json").write_text("{", encoding="utf-8")
        for ask in (settings.load, lambda root, profile: settings.lint_thresholds(root, profile=profile)):
            with self.assertRaisesRegex(ValueError, r"core/profiles/footage-edit/rules\.json"):
                ask(self.dir, "footage-edit")
        settings.load(self.dir, "explainer")
        self.assertEqual([k["name"] for k in settings.kinds(self.dir)][:2], ["Video giải thích", "footage-edit"])

    def test_wrong_type_anywhere_names_the_file_and_the_key(self):
        for name, bad in (("uses", 3), ("effects", None), ("effects", "punch"), ("lint_edit", []), ("lint_edit", {"sfx_min_gap_sec": "to"}),
                          ("lint_edit", {"sfx_kind_max": {"kick": None}}), ("lint_scene", []), ("lint_scene", {"disabled": 1}), ("levels", [])):
            for kind, path in (("footage-edit", "footage-edit/rules.json"), ("explainer", "explainer/rules.json"), ("footage-edit-punchy", "footage-edit/styles/footage-edit-punchy.json")):
                file = self.dir / "core/profiles" / path
                before = file.read_bytes()
                file.write_text(json.dumps({**json.loads(before), name: bad}), encoding="utf-8")
                style = kind if "styles" in path else None
                for ask in (lambda: settings.load(self.dir, path.split("/")[0], style), lambda: settings.lint_thresholds(self.dir, style, path.split("/")[0])):
                    with self.subTest(name=name, bad=bad, kind=kind), self.assertRaisesRegex(ValueError, rf"{path}.*{name}"):
                        ask()
                self.assertIn(kind, [found["id"] for found in settings.kinds(self.dir)])
                file.write_bytes(before)

    def test_file_without_uses_takes_every_group(self):
        self.put("footage-edit/rules.json", uses=None, settings={"explainer": {"ring_max": 1}})  # a file from before the mold
        self.assertEqual(settings.load(self.dir, "footage-edit")["explainer"]["ring_max"], 1)

    def test_new_style_file_is_found_without_code(self):
        self.put("footage-edit/styles/thu.json", style="thu", extends="footage-edit")  # no name, about, uses, .md
        found = next(k for k in settings.kinds(self.dir) if k["id"] == "thu")
        self.assertEqual((found["name"], found["about"], found["engine"], "caption" in found["uses"]), ("thu", "", "remotion", True))

    def test_kinds_in_order(self):
        self.assertEqual([(k["id"], k["profile"], k["style"], k["name"]) for k in settings.kinds(self.dir)],
                         [("explainer", "explainer", None, "Video giải thích"), ("footage-edit", "footage-edit", None, "Footage cơ bản"),
                          (PUNCHY, "footage-edit", PUNCHY, "Footage nhịp nhanh")])

    def test_two_files_with_one_name_are_refused(self):
        for name in ("shared", "explainer"):
            self.put(f"footage-edit/styles/{name}.json", style=name, extends="footage-edit")
            with self.assertRaisesRegex(ValueError, rf"styles/{name}\.json"):
                settings.kinds(self.dir)
            (self.dir / f"core/profiles/footage-edit/styles/{name}.json").unlink()

    def test_fact_rules_cannot_be_turned_off_by_hand(self):
        for code in sorted(HARD_LINT_RULES):
            for level in ("off", "warn"):
                with self.subTest(code=code, level=level):
                    for profile in PROFILES:
                        self.put(f"{profile}/rules.json", levels={code: level})
                        self.assertIn(code, load_profile_rules(self.dir, profile)[1])
                        self.put(f"{profile}/rules.json", levels={})
                    self.put(f"footage-edit/styles/{PUNCHY}.json", levels={code: level})
                    self.assertIn(code, load_style_rules(self.dir, PUNCHY, "footage-edit")[1])
                    self.put(f"footage-edit/styles/{PUNCHY}.json", levels={})

    def test_explainer_takes_only_its_three_levels(self):
        for code in ("CLAIM_PENDING", "ASSET_RIGHTS_PENDING", "SFX_GAP", "SCHEMATIC_BADGE_AND_SOURCE"):
            self.put("explainer/rules.json", levels={code: "off"})
            self.assertIn(code, load_profile_rules(self.dir, "explainer")[1])
        self.put("explainer/rules.json", levels={"HOLD_DURATION_CHECK": "off", "CAPTION_MIN_DURATION": "warn", "MULTI_LAYER_CHOREOGRAPHY": "block"})
        self.assertIsNone(load_profile_rules(self.dir, "explainer")[1])

    def test_each_kind_has_its_own_thresholds(self):
        self.put("footage-edit/rules.json", lint_edit={"min_segment_sec": 9})
        self.assertEqual(settings.lint_thresholds(self.dir, profile="explainer"),
                         {"sfx_min_gap_sec": 0.8, "cut_tail_breath_sec": 0.15, "cut_tail_max_sec": 0.2, "min_segment_sec": 1})
        self.assertEqual(settings.resolve("lint.min_segment_sec", self.dir), 9)
        self.assertEqual(settings.resolve("lint.min_segment_sec", self.dir, profile="explainer"), 1)

    def test_shipped_files_have_empty_settings(self):
        for file in (self.dir / "core/profiles").rglob("*.json"):
            with self.subTest(file=file.name):
                self.assertEqual(json.loads(file.read_text(encoding="utf-8"))["settings"], {})
        with mock.patch.dict(os.environ, VIDEO_SETTINGS_ROOT=""):  # the files in use: whatever they hold, they load
            for kind in settings.kinds():
                settings.load(ROOT, kind["profile"], kind["style"])

    def test_an_episode_knows_its_kind(self):
        episode = self.dir / "tap"
        self.assertEqual(settings.episode_kind(episode), ("explainer", None))  # no episode.json
        self.assertEqual(settings.for_episode(episode, self.dir), SHARED)
        episode.mkdir()
        (episode / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": PUNCHY}), encoding="utf-8")
        self.assertEqual(settings.episode_kind(episode), ("footage-edit", PUNCHY))
        self.put(f"footage-edit/styles/{PUNCHY}.json", settings={"caption": {"size": 78}})
        self.assertEqual(settings.for_episode(episode, self.dir)["caption"]["size"], 78)
        (episode / "episode.json").write_text('{"profile": "phim"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "phim"):
            settings.episode_kind(episode)


class SettingsTests(unittest.TestCase):
    def test_defaults_equal_today(self):
        from tools import cut_breath, lint_edit, plan_edit
        now = settings.load()
        self.assertEqual((now["caption"]["min_sec"], now["accent"]["min_sec"], now["caption"]["max_chars"]), (1.2, 1.2, 56))
        self.assertEqual((now["effects"]["speedlines_sec"], now["effects"]["mono_max_sec"]), ([2, 5], 3.5))
        self.assertEqual((now["master"]["lufs"], now["master"]["peak_db"]), (-12, -1))
        self.assertEqual(plan_edit.CAPTION_FILLERS, {"á", "à", "ạ", "ờ", "ừ", "ừm", "dạ"})
        self.assertEqual(plan_edit.SPOKEN_FORMS, {"hông": "không", "hổng": "không"})
        thresholds = settings.lint_thresholds(ROOT)
        for defaults in (lint_edit.DEFAULTS, cut_breath.DEFAULTS):
            self.assertEqual({k: thresholds[k] for k in defaults if k in thresholds},
                             {k: v for k, v in defaults.items() if k in thresholds})

    def test_the_files_in_use_are_readable(self):
        """Whatever numbers the person tuned: no key missing, no wrong type."""
        settings.read(ROOT / "brand" / "settings.json")

    def test_env_replaces_every_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            tuned, other = Path(tmp) / "tuned", Path(tmp) / "other"
            shutil.copytree(FIXTURE, tuned)
            shutil.copytree(FIXTURE, other)
            path = tuned / "core/profiles/footage-edit/rules.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["lint_edit"]["zoom_max"] = 9
            path.write_text(json.dumps(data), encoding="utf-8")
            with mock.patch.dict(os.environ, VIDEO_SETTINGS_ROOT=str(tuned)):
                self.assertEqual(settings.lint_thresholds()["zoom_max"], 9)
                self.assertEqual(settings.lint_thresholds(root=other)["zoom_max"], 1.5)  # only the repo itself is redirected

    def test_changed_words_reach_the_tools(self):  # numbers of an episode: tests/test_kind_numbers.py
        out = with_settings("from tools import plan_edit as e; print('dạ' in e.CAPTION_FILLERS)", words__fillers=["ờ"])
        self.assertEqual(out.strip(), "False")

    def bad(self, change) -> str:
        data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
        change(data)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "brand" / "settings.json"
            path.parent.mkdir()
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                settings.load(Path(tmp))
        return str(caught.exception)

    def test_missing_key_names_it(self):
        self.assertIn("caption.size", self.bad(lambda d: d["caption"].pop("size")))
        self.assertIn("words", self.bad(lambda d: d.pop("words")))

    def test_wrong_type_names_it(self):
        self.assertIn("caption.size", self.bad(lambda d: d["caption"].update(size="86")))
        self.assertIn("caption.shadow", self.bad(lambda d: d["caption"].update(shadow=1)))
        self.assertIn("sfx.ui_db", self.bad(lambda d: d["sfx"].update(ui_db=[-12])))

    def test_broken_json_names_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "brand").mkdir()
            (Path(tmp) / "brand" / "settings.json").write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "settings.json"):
                settings.load(Path(tmp))

    def test_caption_settings_expand(self):
        self.assertEqual(settings.caption_style({"captionStyle": "settings"}), {"size": 86, "top": 450, "shadow": True, "phrase": True})
        self.assertEqual(settings.caption_style({"captionStyle": {"size": 72}}), {"size": 72})
        self.assertEqual(settings.caption_style({}), {})
        with self.assertRaisesRegex(ValueError, "captionStyle"):
            settings.caption_style({"captionStyle": "setting"})

    def test_min_sec_changes_plan(self):
        code = """
from tools.plan_edit import plan
words = [{"word": w, "start": s, "end": s + .3, "speaker": "BS"} for w, s in (("một", 0), ("hai", .3), ("ba", 1.5), ("bốn", 1.8))]
edit = {"captionStyle": "settings", "overlays": [], "segments": [{"id": "A", "clip": "V1", "in": 0, "out": 6, "captions": ["một hai", "ba bốn"]}]}
cards = plan(edit, {"clips": {"V1": {"words": words}}}, 30)["captions"]
print(len(cards))
"""
        self.assertEqual(with_settings(code).strip(), "2")
        self.assertEqual(with_settings(code, caption__min_sec=2.0).strip(), "1")  # 1.5 s is too short now: merged

    def test_lint_name_uses_style(self):
        self.assertEqual(settings.resolve("lint.text_overlay_min_gap_sec"), 5.0)
        self.assertEqual(settings.resolve("lint.text_overlay_min_gap_sec", style="footage-edit-punchy"), 1.0)
        self.assertEqual(settings.resolve("lint.sfx_kind_max.kick"), 3)
        self.assertEqual(settings.resolve("css.headline-size"), "78px")
        with self.assertRaisesRegex(ValueError, "caption.siz"):
            settings.resolve("caption.siz")

    def test_fill_writes_numbers_the_way_people_read_them(self):
        text = "{caption.min_sec} s · {explainer.scene_sec} s · {sfx.impact_db} dB · {caption.shadow} · {effects.sound.mono} · {css.focus} · {\"a\": 1} {id}"
        self.assertEqual(settings.fill(text), "1,2 s · 4–7 s · −4 đến −2 dB · bật · — · #D7261E · {\"a\": 1} {id}")

    def test_every_token_resolves(self):
        files = [p for base in ("brand", "core/rules", "core/skills", "core/profiles") for p in (ROOT / base).rglob("*.md")]
        used = set()
        for path in files:
            text = path.read_text(encoding="utf-8")
            used |= set(settings.names(text))
            with self.subTest(path=path.name):
                for style in (None, "footage-edit-punchy"):
                    self.assertFalse(settings.names(settings.fill(text, style=style)))
        self.assertIn("caption.min_sec", used)
        self.assertIn("lint.sfx_min_gap_sec", used)

    def test_cli_prints_the_filled_file(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(settings.main([str(ROOT / "brand" / "rules" / "sfx.md")]), 0)
        self.assertRegex(out.getvalue(), re.compile("cách nhau ≥ 0,8 s"))

    def test_context_prints_values(self):
        line, = shared_numbers(ROOT, ["brand/rules/sfx.md", "episodes/none/AGENTS.md"], None)
        self.assertTrue(line.startswith("Thông số: "))
        for value in ("lint.sfx_min_gap_sec 0,8", "work.score_min 80", "work.cta tắt"):
            self.assertIn(value, line)
        self.assertNotIn("caption.size", line)  # only names the listed files use

    def test_context_warns_on_an_unknown_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(shared_numbers(root, ["a.md"], None), [])  # no settings file, no names: nothing to say
            (root / "a.md").write_text("cách {caption.siz} s", encoding="utf-8")
            (root / "brand").mkdir()
            (root / "brand" / "settings.json").write_bytes(TEMPLATE.read_bytes())
            self.assertTrue(any(row.startswith("! ") and "caption.siz" in row for row in shared_numbers(root, ["a.md"], None)))


class EffectNamesTest(unittest.TestCase):
    def names(self, effects) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(FIXTURE, tmp, dirs_exist_ok=True)
            file = Path(tmp) / "core" / "profiles" / "explainer" / "rules.json"
            data = json.loads(file.read_text(encoding="utf-8"))
            data.pop("effects") if effects is None else data.update(effects=effects)
            file.write_text(json.dumps(data), encoding="utf-8")
            return {key: settings.show(settings.resolve(f"fx.{key}", Path(tmp), PUNCHY)) for key in ("cut", "enter", "accent", "point")}

    def test_effect_names_follow_the_switches(self):
        every = [name for names in settings.EXPLAINER_EFFECTS.values() for name in names]
        self.assertEqual(len(set(every)), 15)
        found = self.names([name for name in reversed(every) if name not in ("whip", "pop")])
        self.assertEqual(found, {"cut": "punch, flash", "enter": "iris, push, split, fade",
                                 "accent": "slam, mask, marker, underline, stack", "point": "circle, arrow"})
        self.assertEqual(self.names(None), self.names(every))  # a file from before the switches: all on

    def test_empty_group_says_not_used(self):
        self.assertEqual(self.names(["punch"])["point"], "không dùng")
        with self.assertRaisesRegex(ValueError, "fx.zoom"):
            settings.resolve("fx.zoom", FIXTURE)


if __name__ == "__main__":
    unittest.main()

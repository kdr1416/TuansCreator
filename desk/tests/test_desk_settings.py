"""desk/settings: the page's knobs write the files the tools read."""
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

import tools.lint_edit as lint_edit_module
import tools.lint_scene as lint_scene_module
from test_lint_edit import LintEditFixture

from desk.common import store
from desk.common.store import StoreError
from desk.settings import values
from videocreator_harness.profile import TASTE_LINT_RULES

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = ROOT / "tests" / "fixtures" / "repo"  # the numbers as shipped, not what the person tunes
FILES = ("brand/spelling.json", "brand/components/edopi-tokens.css", "brand/fonts/fonts.json", "core/profiles/footage-edit/rules.json",
         "core/profiles/footage-edit/styles/footage-edit-punchy.json")
PUNCHY = "footage-edit-punchy"
CSS = "brand/components/edopi-tokens.css"
EXPLAINER = "core/profiles/explainer/rules.json"


def make_root(root: Path) -> None:
    """The files the page edits, and the template they started from."""
    for base in (root, root / "template"):
        for name in FILES:
            (base / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, base / name)
        shutil.copytree(SHIPPED, base, dirs_exist_ok=True)
    sounds = root / "brand" / "assets" / "sfx"
    sounds.mkdir(parents=True)
    (sounds / "sfx.csv").write_text('"sfx_id","file","use"\n"SFX2","sfx-kick.wav","punch"\n', encoding="utf-8-sig")


class SettingsTest(LintEditFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.root = self.dir / "Video của tôi"
        make_root(self.root)

    def items(self, style=PUNCHY):
        return {item["id"]: item for group in values.list_settings(self.root, style) for item in group["items"]}

    def put(self, style=PUNCHY, **changes):
        values.set_values(self.root, style, {k.replace("__", "."): v for k, v in changes.items()}, values.sha(self.root, style))

    def data(self, path):
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def lint(self, mutate, style=PUNCHY):
        episode = {"profile": "footage-edit", **({"style": style} if style else {})}
        (self.dir / "episode.json").write_text(json.dumps(episode), encoding="utf-8")
        with mock.patch.object(lint_edit_module, "ROOT", self.root):
            return self.run_lint(mutate)

    def test_set_check_changes_lint(self):
        def sounds(edit):
            edit["sfx"] = [{"id": "A", "assetId": "B1", "segment": "E01", "start": 0.2}, {"id": "B", "assetId": "B1", "segment": "E01", "start": 1.4}]

        self.assertNotIn("SFX_GAP", self.codes(self.lint(sounds)))
        self.put(lint__sfx_min_gap_sec={"value": 2.0})
        self.assertIn("SFX_GAP", self.codes(self.lint(sounds)))
        self.put(lint__sfx_min_gap_sec={"level": "warn"})
        self.assertIn("SFX_GAP", self.codes(self.lint(sounds), "warnings"))
        item = self.items()["lint.sfx_min_gap_sec"]
        self.assertEqual((item["value"], item["level"], item["changed"]), (2.0, "warn", True))
        self.assertEqual(self.items("footage-edit")["lint.sfx_min_gap_sec"]["value"], 0.8)

    def test_set_caption_size_reaches_build(self):
        self.put(None, caption__size={"value": 100})
        code = "from videocreator_harness import settings; print(settings.caption_style({'captionStyle': 'settings'})['size'])"
        done = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True,
                              env={**os.environ, "VIDEO_SETTINGS_ROOT": str(self.root)})
        self.assertEqual(done.stdout.strip(), "100", done.stderr)

    def test_one_kind_keeps_the_others(self):
        self.put(**{"lint__sfx_kind_max__thud": {"value": 5}})
        self.put("footage-edit", **{"lint__sfx_kind_max__kick": {"value": 1}})  # the style never said anything about this one
        self.assertEqual(self.data(FILES[4])["lint_edit"]["sfx_kind_max"], {"thud": 5})
        self.assertEqual(values.settings.lint_thresholds(self.root, PUNCHY)["sfx_kind_max"], {"thud": 5, "kick": 1, "bass": 1})
        with mock.patch.object(lint_edit_module, "ROOT", self.root):
            self.assertNotIn("PROFILE_RULES_INVALID", self.codes(self.lint(lambda edit: None)))

    def test_shared_level_shows_on_every_item(self):
        self.put(**{"lint__sfx_kind_max__thud": {"level": "off"}})
        self.assertEqual({self.items()[f"lint.sfx_kind_max.{kind}"]["level"] for kind in ("thud", "kick", "bass")}, {"off"})

    def test_zoom_at_limit_is_silent(self):
        zoom = lambda edit: edit["segments"][1].update(zoom=1.4)  # noqa: E731
        self.assertIn("ZOOM_LIMIT", self.codes(self.lint(zoom), "warnings"))
        self.put(lint__zoom_max={"value": 1.5, "level": "block"})
        found = self.lint(zoom)
        self.assertNotIn("ZOOM_LIMIT", self.codes(found) | self.codes(found, "warnings"))

    def test_css_changes_only_that_token(self):
        before = (self.root / CSS).read_text(encoding="utf-8").splitlines()
        self.put(css__focus={"value": "#aa0011"})
        after = (self.root / CSS).read_text(encoding="utf-8").splitlines()
        changed = [(a, b) for a, b in zip(before, after) if a != b]
        self.assertEqual(len(before), len(after))
        self.assertEqual(len(changed), 1)
        self.assertRegex(changed[0][1], r"^  --focus: #AA0011; .*caption \*phrase\*")
        for bad in ("red;}", "#12345", "red", None):
            with self.subTest(bad), self.assertRaises(StoreError):
                self.put(css__focus={"value": bad})
        self.put("explainer", **{"css__caption-size": {"value": 80}})
        self.assertRegex((self.root / CSS).read_text(encoding="utf-8"), r"--caption-size: 80px;")

    def test_caption_font_reaches_explainer_too(self):
        self.put(caption__font={"value": "barlow"})
        self.assertEqual(self.data("brand/settings.json")["caption"]["font"], "barlow")
        self.assertIn('--caption-font: "Barlow"', (self.root / CSS).read_text(encoding="utf-8"))
        values.reset(self.root, PUNCHY, ["caption.font"])
        self.assertEqual((self.root / CSS).read_bytes(), (ROOT / CSS).read_bytes())

    def test_value_out_of_range_refused(self):
        paths = [p for p in self.root.rglob("*") if p.is_file()]
        before = [p.read_bytes() for p in paths]
        for name, value in (("lint__sfx_min_gap_sec", 9), ("caption__size", "to"), ("caption__size", True), ("caption__size", float("nan")),
                            ("caption__shadow", 1), ("caption__font", "comic"), ("effects__sound__punch", "sfx-khong-co"),
                            ("words__fillers", ["", "à"]), ("words__spoken_forms", {"hông": 1}), ("khong__co", 1)):
            with self.subTest(name), self.assertRaises(StoreError):
                self.put(**{name: {"value": value}})
        with self.assertRaises(StoreError):
            self.put(caption__size={"value": 90}, lint__sfx_min_gap_sec={"level": "loud"})
        self.assertEqual([p.read_bytes() for p in paths], before)

    def test_range_low_above_high_refused(self):
        with self.assertRaisesRegex(StoreError, "nhỏ hơn"):
            self.put("explainer", explainer__scene_sec={"value": [7, 4]})
        self.put("explainer", explainer__scene_sec={"value": [3, 6.5]})
        self.assertEqual(self.data(EXPLAINER)["settings"], {"explainer": {"scene_sec": [3, 6.5]}})

    def test_stale_sha_refused(self):
        old = values.sha(self.root, PUNCHY)
        path = self.root / "brand" / "settings.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"size": 86', '"size": 90'), encoding="utf-8")
        with self.assertRaisesRegex(StoreError, "đã đổi ở nơi khác"):
            values.set_values(self.root, PUNCHY, {"caption.size": {"value": 100}}, old)
        self.assertEqual(self.data("brand/settings.json")["caption"]["size"], 90)

    def test_reset_gives_the_template_back(self):
        self.put(lint__zoom_max={"value": 1.8, "level": "off"}, caption__size={"value": 100}, effects__sound__punch={"value": None})
        changed = {i for i, item in self.items().items() if item["changed"]}
        self.assertEqual(changed, {"lint.zoom_max", "caption.size", "effects.sound.punch"})
        values.reset(self.root, PUNCHY, sorted(changed))
        self.assertFalse([i for i, item in self.items().items() if item["changed"]])
        self.assertEqual(values.settings.lint_thresholds(self.root, PUNCHY), values.settings.lint_thresholds(self.root / "template", PUNCHY))
        self.assertEqual(store.undo(self.root), "Về bản mẫu: 3 thông số")
        self.assertEqual(self.items()["caption.size"]["value"], 100)

    def test_no_template_no_reset(self):
        shutil.rmtree(self.root / "template")
        self.put(caption__size={"value": 100})
        self.assertFalse(self.items()["caption.size"]["changed"])
        with self.assertRaisesRegex(StoreError, "bản mẫu"):
            values.reset(self.root, PUNCHY, ["caption.size"])

    def test_locks_not_in_catalog(self):
        text = (ROOT / "desk" / "settings" / "catalog.json").read_text(encoding="utf-8")
        for lock in ("FLICKER", "CLAIM_ID_TRACE", "privacy"):
            self.assertNotIn(lock, text)

    def test_catalog_matches_sources(self):
        catalog = json.loads((ROOT / "desk" / "settings" / "catalog.json").read_text(encoding="utf-8"))
        every = {kind: self.items(kind) for kind in (None, "footage-edit", PUNCHY, "explainer")}
        used = {target for items in every.values() for item in items.values() for target in item["targets"]}
        for row in (row for group in catalog["groups"] for row in group["items"]):
            for target in row.get("to", []):
                if target != "settings:work.stops":
                    self.assertIn(target, {t if "each" not in row else t.rsplit(".", 1)[0] for t in used})
            self.assertLessEqual(set(row.get("codes", [])), TASTE_LINT_RULES)
            self.assertTrue(row["help"].endswith("."), row)
        for kind, items in every.items():  # the template's own value passes the check a new value gets
            for item in items.values():
                with self.subTest(item["id"], kind=kind):
                    if item["kind"] != "level":
                        values.set_values(self.root, kind, {item["id"]: {"value": item["value"]}}, None)
        settings_keys = {f"settings:{group}.{key}" for group, keys in values.settings.KEYS.items() for key in keys}
        self.assertEqual(settings_keys - used - {t.rsplit(".", 1)[0] for t in used}, set())

    def test_every_effect_has_a_vietnamese_name(self):
        for i, item in self.items().items():
            if i.startswith("effects.s"):
                self.assertNotIn(i.rsplit(".", 1)[1], re.findall(r"[a-z-]+", item["title"]))

    def test_saving_leaves_the_field_card_alone(self):  # the card names the numbers, it holds none
        for folder in ("tools", "videocreator_harness"):
            shutil.copytree(ROOT / folder, self.root / folder, ignore=shutil.ignore_patterns("__pycache__", "*.mjs"))
        card = self.root / "docs" / "edit-fields.md"
        card.parent.mkdir()
        card.write_bytes("cũ".encode())
        self.put(accent__min_sec={"value": 2.4})
        self.assertEqual(card.read_text(encoding="utf-8"), "cũ")

    def test_command_line(self):
        with mock.patch("builtins.print") as out:
            self.assertEqual(values.main(["set", "caption.size=90", "work.hooks=[1, 2]", "--root", str(self.root)]), 0)
            self.assertEqual(values.main(["set", "level.FX_ONCE=off", "--style", PUNCHY, "--root", str(self.root)]), 0)
            self.assertEqual(values.main(["set", "caption.size=900", "--root", str(self.root)]), 2)
        self.assertIn("60", str(out.call_args_list[-1]))
        self.assertEqual(self.data("brand/settings.json")["work"]["hooks"], [1, 2])
        self.assertEqual(self.data(FILES[4])["levels"], {"FX_ONCE": "off"})

    def where(self, name, style=PUNCHY):
        return self.items(style)[name]["from"]

    def files(self):
        return {path.relative_to(self.root).as_posix(): path.read_bytes() for path in self.root.rglob("*") if path.is_file() and "local" not in path.parts}

    def changed(self, before):
        return {path for path, data in self.files().items() if before.get(path) != data}

    def test_own_number_stays_in_its_kind(self):
        before = self.files()
        self.put(caption__size={"value": 78})
        self.assertEqual(self.changed(before), {FILES[4]})
        self.assertEqual(self.data(FILES[4])["settings"], {"caption": {"size": 78}})
        self.assertEqual([self.items(kind)["caption.size"]["value"] for kind in (PUNCHY, "footage-edit", None)], [78, 86, 86])
        self.assertEqual(self.where("caption.size"), {"own": True, "label": "Riêng loại này", "back": "Về bản chung", "kept": []})
        self.assertEqual(self.where("caption.size", "footage-edit"), {"own": False, "label": "Theo bản chung", "back": None, "kept": []})

    def test_same_as_the_layer_below_drops_the_own_number(self):
        self.put(caption__size={"value": 78}, lint__sfx_min_gap_sec={"value": 1.8, "level": "off"})
        self.put(caption__size={"value": 86}, lint__sfx_min_gap_sec={"value": 0.8, "level": "block"})
        self.assertEqual(self.data(FILES[4])["settings"], {})
        self.assertNotIn("sfx_min_gap_sec", self.data(FILES[4])["lint_edit"])
        self.assertEqual(self.data(FILES[4]).get("levels", {}), {})
        self.assertEqual((self.where("caption.size")["label"], self.where("lint.sfx_min_gap_sec")["label"]), ("Theo bản chung", "Theo Footage cơ bản"))

    def test_drop_goes_back_one_layer(self):
        self.put("footage-edit", caption__size={"value": 80})
        self.put(caption__size={"value": 78}, lint__zoom_max={"value": 1.8, "level": "off"}, caption__top={"value": 1300})
        self.assertEqual((self.where("caption.size")["back"], self.where("lint.zoom_max")["back"], self.where("caption.top")["back"]),
                         ("Về Footage cơ bản", "Về Footage cơ bản", "Về bản chung"))
        values.drop(self.root, PUNCHY, ["caption.size", "lint.zoom_max", "caption.top"], values.sha(self.root, PUNCHY))
        found = self.items()
        self.assertEqual((found["caption.size"]["value"], found["lint.zoom_max"]["value"], found["lint.zoom_max"]["level"]), (80, 1.5, "block"))
        self.assertEqual((self.where("caption.size")["label"], self.where("caption.top")["label"]), ("Theo Footage cơ bản", "Theo bản chung"))
        before = self.files()
        for target, name in ((PUNCHY, "caption.size"), ("footage-edit", "lint.zoom_max"), (PUNCHY, "caption.font"), (None, "caption.size"), (PUNCHY, "khong.co")):
            with self.subTest(target=target, name=name), self.assertRaises(StoreError):
                values.drop(self.root, target, [name], values.sha(self.root, target))
        with self.assertRaisesRegex(StoreError, "đã đổi ở nơi khác"):
            values.drop(self.root, "footage-edit", ["caption.size"], "cũ")
        self.assertEqual(self.files(), before)

    def test_shared_change_reaches_kinds_without_own(self):
        self.put(caption__size={"value": 78})
        self.put("shared", caption__size={"value": 90})
        self.assertEqual([self.items(kind)["caption.size"]["value"] for kind in ("shared", "footage-edit", PUNCHY)], [90, 90, 78])
        self.assertEqual(self.where("caption.size", None), {"own": False, "label": None, "back": None, "kept": ["Footage nhịp nhanh"]})
        self.assertEqual(self.where("caption.top", None)["kept"], [])
        self.assertNotIn("lint.zoom_max", self.items(None))

    def test_shared_sha_guards_a_kind(self):
        seen = values.sha(self.root, PUNCHY)
        self.put(None, caption__top={"value": 1300})
        before = self.files()
        with self.assertRaisesRegex(StoreError, "đã đổi ở nơi khác"):
            values.set_values(self.root, PUNCHY, {"caption.size": {"value": 78}}, seen)
        self.assertEqual(self.files(), before)

    def test_item_newer_than_the_template(self):
        path = self.root / "template" / EXPLAINER
        old = json.loads(path.read_text(encoding="utf-8"))
        del old["lint_edit"], old["settings"]
        path.write_text(json.dumps(old), encoding="utf-8")
        self.assertFalse(self.items("explainer")["lint.sfx_min_gap_sec"]["changed"])
        self.put("explainer", lint__sfx_min_gap_sec={"value": 1.5}, explainer__ring_max={"value": 1})
        found = self.items("explainer")
        self.assertEqual((found["lint.sfx_min_gap_sec"]["value"], found["lint.sfx_min_gap_sec"]["changed"], found["explainer.ring_max"]["changed"]), (1.5, False, True))
        self.assertEqual(self.items("footage-edit")["lint.sfx_min_gap_sec"]["value"], 0.8)

    def test_font_and_fillers_always_shared(self):
        before = self.files()
        self.put(caption__font={"value": "barlow"}, words__fillers={"value": ["ờ"]}, css__primary={"value": "#112233"})
        self.assertEqual(self.changed(before), {"brand/settings.json", CSS})
        for name in ("caption.font", "words.fillers", "css.primary"):
            self.assertEqual(self.where(name), {"own": False, "label": None, "back": None, "kept": []})
            self.assertTrue(self.items()[name]["help"].endswith("Đổi ở đây là đổi cho mọi loại video."))
            self.assertNotIn("mọi loại video", self.items(None)[name]["help"])

    def test_a_kind_shows_only_what_it_uses(self):
        shared, footage, explainer = (set(self.items(kind)) for kind in (None, "footage-edit", "explainer"))
        sizes = {"css.headline-size", "css.caption-size", "css.caption-bottom"}
        self.assertTrue(sizes | {"explainer.lead_sec", "master.lufs", "work.cta"} <= explainer)
        self.assertFalse(sizes & (footage | shared))
        self.assertFalse({i for i in explainer if i.startswith(("caption.", "accent.", "broll.", "sfx."))} - {"caption.font"})
        self.assertFalse({i for i in footage if i.startswith("explainer.")})
        self.assertTrue({"explainer.lead_sec", "caption.size", "css.primary", "spelling.pairs"} <= shared)
        self.assertIsNone(self.items("explainer")["lint.sfx_min_gap_sec"]["level"])  # its lint has no such check

    def test_explainer_sees_what_it_uses(self):
        items = self.items("explainer")
        self.assertLessEqual({"lint.sfx_min_gap_sec", "lint.cut_tail_breath_sec", "lint.cut_tail_max_sec", "lint.min_segment_sec", "master.lufs", "master.peak_db",
                              "drawing.style", "drawing.step_sec", "drawing.ai_images", "effects.cut", "effects.enter", "effects.accent", "effects.point"}, set(items))
        self.assertEqual({i: item["level"] for i, item in items.items() if item["level"]},
                         {"explainer.hold_sec": "block", "level.CAPTION_MIN_DURATION": "warn", "level.MULTI_LAYER_CHOREOGRAPHY": "warn"})
        self.assertNotIn("ASSET_RIGHTS_PENDING", str(items))
        self.assertFalse({i for i in self.items() if i.startswith("effects.") and i.endswith((".cut", ".enter", ".accent", ".point"))})
        groups = {group["name"]: group for group in values.list_settings(self.root, "explainer")}
        self.assertEqual([item["title"] for item in groups["Hiệu ứng"]["items"]], ["Ranh giới cảnh", "Hình vào", "Chữ nhấn", "Chỉ điểm"])
        self.assertEqual(groups["Hiệu ứng"]["note"], "AI đọc danh sách này khi dựng cảnh. Máy chưa tự chặn hiệu ứng đã tắt.")
        self.assertLessEqual({"explainer.pop_rate", "explainer.kick_db", "explainer.sfx_db"}, {item["id"] for item in groups["Âm thanh"]["items"]})
        self.assertIsNone({group["name"]: group for group in values.list_settings(self.root, PUNCHY)}["Hiệu ứng"]["note"])
        for place, names in values.settings.EXPLAINER_EFFECTS.items():
            self.assertEqual([name for name, _ in items[f"effects.{place}"]["options"]], list(names))
        self.assertIn(["pop", "Nảy vào"], items["effects.enter"]["options"])
        self.assertIn(["pop", "Chữ nhô lên"], items["effects.accent"]["options"])

    def test_sfx_gap_is_read_by_the_assistant_here(self):
        for name in ("lint.sfx_min_gap_sec", "lint.min_segment_sec"):  # the machine measures both in edit.json only
            self.assertEqual([self.items(kind)[name]["by"] for kind in ("explainer", "footage-edit", PUNCHY)], ["assistant", "check", "check"])

    def test_pop_is_one_switch(self):
        before, every = self.files(), self.data(EXPLAINER)["effects"]
        self.put("explainer", effects__accent={"value": ["slam", "mask", "marker", "underline", "stack"]})
        self.assertEqual(self.changed(before), {EXPLAINER})
        self.assertEqual(self.data(EXPLAINER)["effects"], [name for name in every if name != "pop"])
        self.assertEqual(self.items("explainer")["effects.enter"]["value"], ["iris", "push", "split", "fade"])
        self.assertTrue(self.items("explainer")["effects.accent"]["changed"])
        values.reset(self.root, "explainer", ["effects.accent"])
        self.assertEqual(self.data(EXPLAINER)["effects"], every)

    def test_all_off_in_a_group_is_allowed(self):
        self.put("explainer", effects__cut={"value": []})
        self.assertEqual(self.items("explainer")["effects.cut"]["value"], [])
        self.assertEqual(values.settings.resolve("fx.cut", self.root, profile="explainer"), "không dùng")

    def test_missing_effects_list_means_all_on(self):
        path = self.root / EXPLAINER
        path.write_text(json.dumps({k: v for k, v in self.data(EXPLAINER).items() if k != "effects"}), encoding="utf-8")
        self.assertEqual(self.items("explainer")["effects.cut"]["value"], ["punch", "whip", "flash"])
        self.put("explainer", effects__point={"value": ["arrow"]})
        self.assertEqual((len(self.data(EXPLAINER)["effects"]), "circle" in self.data(EXPLAINER)["effects"]), (14, False))

    def test_unknown_effect_name_refused(self):
        before = self.files()
        for bad in (["nổ"], ["iris"]):
            with self.subTest(bad), self.assertRaisesRegex(StoreError, "Ranh giới cảnh: không có lựa chọn"):
                self.put("explainer", effects__cut={"value": bad})
        self.assertEqual(self.files(), before)

    def test_hold_level_reaches_the_scene_check(self):
        scene = self.dir / "S03"
        scene.mkdir()
        (scene / "index.html").write_text("<html></html>", encoding="utf-8")
        (scene / "cues.json").write_text(json.dumps({"sceneId": "S03", "fps": 30, "durationFrames": 130, "holdFrames": 5, "cues": []}), encoding="utf-8")
        (self.dir / "episode.json").write_text('{"profile": "explainer"}', encoding="utf-8")

        def codes():
            with mock.patch.object(lint_scene_module, "ROOT", self.root):
                found = lint_scene_module.lint_scene(scene, episode_path=self.dir / "episode.json", episode_id="a", scene_id="S03")
            return {issue["code"] for issue in found["blockers"] + found["warnings"]}

        self.assertIn("HOLD_DURATION_CHECK", codes())
        self.put("explainer", explainer__hold_sec={"level": "off"})
        self.assertNotIn("HOLD_DURATION_CHECK", codes())

    def test_threshold_needs_a_kind_on_the_command_line(self):
        before = self.files()
        for pair in ("lint.zoom_max=1.4", "level.SFX_GAP=off", "level.WORD_BOUNDARY=off"):
            with self.subTest(pair), mock.patch("builtins.print") as out:
                self.assertEqual(values.main(["set", pair, "--root", str(self.root)]), 2)
                self.assertEqual(out.call_args.args[0].args[0], f"Mục này riêng từng loại. Thêm --style và một trong: footage-edit, {PUNCHY}.")
        self.assertEqual(self.files(), before)
        with mock.patch("builtins.print") as out:
            self.assertEqual(values.main(["set", "lint.zoom_max=1.4", "--style", "khong-co", "--root", str(self.root)]), 2)
        self.assertIn("khong-co", str(out.call_args))

    def test_refused_value_changes_no_file(self):
        before = self.files()
        for bad in ({"khong.co": {"value": 1}}, {"caption.top": {"value": "cao"}}):
            with self.subTest(bad), self.assertRaises(StoreError):
                values.set_values(self.root, PUNCHY, {"caption.size": {"value": 78}, **bad}, None)
        self.assertEqual(self.files(), before)


if __name__ == "__main__":
    unittest.main()

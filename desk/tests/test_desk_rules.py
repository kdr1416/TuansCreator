"""desk/rules: the rule texts and the skills, edited as the files the assistant reads."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from test_desk_settings import make_root

from desk.common import store
from desk.common.store import StoreError
from desk.rules import skills, texts
from harness.context import summary

ROOT = Path(__file__).resolve().parents[2]
CAPTIONS = "brand/rules/captions.md"
PRIVACY = "brand/rules/privacy.md"
OWN = "brand/rules/rieng.md"
STYLE = "footage-edit-punchy"


class RulesFixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Video của tôi"
        make_root(self.root)
        for base in (self.root, self.root / "template"):
            for name in ("brand/STYLE.md", *(p.relative_to(ROOT).as_posix() for d in ("rules", "styles") for p in (ROOT / "brand" / d).glob("*.md"))):
                (base / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / name, base / name)
            shutil.copytree(ROOT / "core" / "skills", base / "core" / "skills")
        for name in ("core/rules", "docs"):
            shutil.copytree(ROOT / name, self.root / name, ignore=shutil.ignore_patterns("superpowers", "harness"))
        shutil.copy(ROOT / "brand" / "AGENTS.md", self.root / "brand" / "AGENTS.md")

    def read(self, path):
        return (self.root / path).read_bytes()

    def rules(self, style=STYLE):
        return {item["id"]: item for group in texts.list_texts(self.root, style) for item in group["items"]}

    def save(self, text_id, body):
        texts.save_text(self.root, text_id, body, self.rules()[text_id]["sha"])


class TextsTest(RulesFixture):
    def test_every_rule_file_is_listed_whole(self):
        found = self.rules()
        for path in ("brand/STYLE.md", CAPTIONS, "brand/rules/sfx.md", "brand/styles/explainer.md"):
            whole = self.read(path).decode().replace("\r\n", "\n")
            for item in (i for i in found.values() if i["id"].startswith(path)):
                self.assertIn(item["body"], whole)
        self.assertIn(f"{CAPTIONS}#footage-edit", found)
        self.assertTrue(found["brand/rules/sfx.md#"]["body"])  # a file without "## " is one rule

    def test_save_changes_only_that_rule(self):
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=newline):
                raw = self.read(CAPTIONS).replace(b"\r\n", b"\n").replace(b"\n", newline.encode())
                (self.root / CAPTIONS).write_bytes(raw)
                body = self.rules()[f"{CAPTIONS}#Chung"]["body"]
                self.save(f"{CAPTIONS}#Chung", body + "\n- Dòng mới.")
                self.assertEqual(self.read(CAPTIONS).replace(newline.encode() + "- Dòng mới.".encode(), b""), raw)
                self.assertTrue(self.rules()[f"{CAPTIONS}#Chung"]["changed"])
                texts.reset(self.root, f"{CAPTIONS}#Chung")
                self.assertFalse(self.rules()[f"{CAPTIONS}#Chung"]["changed"])
                self.assertEqual(self.read(CAPTIONS), raw)

    def test_stale_text_refused(self):
        with self.assertRaises(StoreError):
            texts.save_text(self.root, f"{CAPTIONS}#Chung", "x", "0" * 64)

    def test_off_then_on_restores_bytes(self):
        path = "brand/rules/effects.md"
        before, ids = self.read(path), [i for i in self.rules() if i.startswith(path)]
        for order in (ids, ids[::-1], ids[1:] + ids[:1]):
            for text_id in ids:
                texts.set_off(self.root, text_id, True)
            self.assertNotIn("## ".encode(), self.read(path))
            self.assertEqual([i for i in self.rules() if i.startswith(path)], ids)  # still listed, in place
            self.assertTrue(all(self.rules()[i]["off"] for i in ids))
            for text_id in order:
                texts.set_off(self.root, text_id, False)
            self.assertEqual(self.read(path), before)
        texts.set_off(self.root, ids[1], True)
        with self.assertRaises(StoreError):
            self.save(ids[1], "sửa khi đang tắt")

    def test_reset_of_an_off_rule_turns_it_on(self):
        before = self.read(CAPTIONS)
        texts.set_off(self.root, f"{CAPTIONS}#Chung", True)
        texts.reset(self.root, f"{CAPTIONS}#Chung")
        self.assertEqual(self.read(CAPTIONS), before)

    def test_added_rule_listed_and_removable(self):
        first = texts.add_text(self.root, "Tên bệnh viện", "Luôn viết đủ tên.")
        second = texts.add_text(self.root, "Giọng", "Xưng mình.")
        self.assertEqual((self.rules()[first]["body"], self.rules()[first]["own"]), ("Luôn viết đủ tên.", True))
        with self.assertRaises(StoreError):
            texts.add_text(self.root, "Giọng", "Trùng tên.")
        with self.assertRaises(StoreError):
            texts.add_text(self.root, "  ", "Không tên.")
        self.save(first, "Viết tắt được.")
        texts.reset(self.root, first)
        self.assertNotIn(first, self.rules())
        self.assertIn("## Giọng\n\nXưng mình.\n", self.read(OWN).decode())
        texts.reset(self.root, second)
        self.assertFalse((self.root / OWN).exists())

    def test_body_with_a_section_heading_refused(self):
        with self.assertRaises(StoreError):
            self.save(f"{CAPTIONS}#Chung", "a\n## Mục khác\nb")

    def test_privacy_is_locked(self):
        before, text_id = self.read(PRIVACY), f"{PRIVACY}#"
        item = self.rules()[text_id]
        self.assertTrue(item["locked"])
        for action in (lambda: texts.save_text(self.root, text_id, "x", item["sha"]), lambda: texts.set_off(self.root, text_id, True),
                       lambda: texts.reset(self.root, text_id), lambda: texts.save_file(self.root, PRIVACY, "x")):
            with self.assertRaises(StoreError):
                action()
        self.assertEqual(self.read(PRIVACY), before)
        self.assertFalse((self.root / texts.OFF).exists())

    def test_shown_has_numbers(self):
        text_id = next(i for i, item in self.rules().items() if "{caption.min_sec}" in item["body"])
        file = self.root / "brand" / "settings.json"
        data = json.loads(file.read_text(encoding="utf-8"))
        data["caption"]["min_sec"] = 7.25
        file.write_text(json.dumps(data), encoding="utf-8")
        item = self.rules()[text_id]
        self.assertIn("7,25", item["shown"])
        self.assertIn("{caption.min_sec}", item["body"])
        self.assertEqual(item["numbers"]["caption.min_sec"], "7,25")
        for style in (None, STYLE):  # every name in every rule has a number, whatever style is open
            for item in self.rules(style).values():
                self.assertNotRegex(item["shown"], r"\{[a-z_]+\.\w+")

    def test_numbers_of_the_kind_that_is_open(self):
        file = self.root / "core" / "profiles" / "explainer" / "rules.json"
        data = json.loads(file.read_text(encoding="utf-8"))
        data["lint_edit"]["sfx_min_gap_sec"] = 7.25
        file.write_text(json.dumps(data), encoding="utf-8")
        text_id = next(i for i, item in self.rules().items() if "{lint.sfx_min_gap_sec}" in item["body"])
        self.assertIn("7,25", self.rules("explainer")[text_id]["shown"])
        self.assertNotIn("7,25", self.rules(STYLE)[text_id]["shown"])
        name = "fx.cut"
        self.assertEqual(texts._Numbers(self.root, STYLE)(name), "punch, whip, flash")

    def test_unknown_token_refused(self):
        with self.assertRaisesRegex(StoreError, r"caption\.sizee"):
            self.save(f"{CAPTIONS}#Chung", "Cỡ {caption.sizee}.")
        with self.assertRaisesRegex(StoreError, r"caption\.sizee"):
            texts.add_text(self.root, "Cỡ", "Cỡ {caption.sizee}.")

    def test_broken_link_and_long_file_refused(self):
        before = self.read(CAPTIONS)
        for body in ("[a](khong-co.md)", "x" * 12_001):
            with self.assertRaises(StoreError):
                self.save(f"{CAPTIONS}#Chung", body)
        self.assertEqual(self.read(CAPTIONS), before)

    def test_assistant_saves_a_whole_file(self):
        new = self.root / "nhap.md"
        new.write_text(self.read(CAPTIONS).decode() + "\n## Mới\n\nCâu mới.\n", encoding="utf-8")
        self.assertEqual(texts.main(["save", CAPTIONS, "--from", str(new), "--root", str(self.root)]), 0)
        self.assertEqual(self.rules()[f"{CAPTIONS}#Mới"]["body"], "Câu mới.")
        self.assertEqual(texts.main(["save", PRIVACY, "--from", str(new), "--root", str(self.root)]), 2)
        store.undo(self.root)
        self.assertNotIn(f"{CAPTIONS}#Mới", self.rules())

    def test_own_rules_reach_the_assistant(self):
        episode = self.root / "episodes" / "tap-moi"
        episode.mkdir(parents=True)
        (episode / "episode.json").write_text(json.dumps({
            "id": "tap-moi", "version": "1", "profile": "footage-edit", "core": {"version": "1"}, "brand": {"id": "b", "version": "1"}}), encoding="utf-8")
        (episode / "decisions.md").write_text("# Quyết định\n", encoding="utf-8")
        (self.root / "harness").mkdir()
        for name in ("harness/config.json", "brand/VERSION", "brand/brand.json", "brand/tokens.json", "core/VERSION"):
            shutil.copy(ROOT / name, self.root / name)
        self.assertNotIn(OWN, "\n".join(summary(self.root, "tap-moi")))
        texts.add_text(self.root, "Giọng", "Xưng mình.")
        self.assertIn(OWN, "\n".join(summary(self.root, "tap-moi")))


class SkillsTest(RulesFixture):
    def skill(self, name="video-voice"):
        return next(item for item in skills.list_skills(self.root) if item["id"] == name)

    def copies(self, name="video-voice"):
        return [(self.root / f".{tool}/skills/{name}/SKILL.md") for tool in ("claude", "agents", "codex", "gemini")]

    def test_named_in_plain_words_in_working_order(self):
        items = skills.list_skills(self.root)
        self.assertEqual([item["title"] for item in items if item["id"] in ("video-script", "video-voice", "video-build")],
                         ["Viết kịch bản", "Giọng đọc và cắt lời", "Dựng hình"])
        self.assertEqual(set(skills.NAMES) - {item["id"] for item in skills.list_skills(ROOT)}, set())

    def test_saved_skill_is_synced(self):
        item = self.skill()
        self.assertFalse(item["changed"])
        skills.save_skill(self.root, "video-voice", item["body"] + "\n- Dòng mới.\n", item["sha"])
        for file in self.copies():
            self.assertIn("- Dòng mới.", file.read_text(encoding="utf-8"))
            self.assertIn("Generated from core/skills/video-voice", file.read_text(encoding="utf-8"))
        self.assertTrue(self.skill()["changed"])
        skills.reset(self.root, "video-voice")
        self.assertEqual(self.skill()["body"], item["body"])
        self.assertNotIn("- Dòng mới.", self.copies()[0].read_text(encoding="utf-8"))

    def test_broken_skill_not_saved(self):
        item = self.skill()
        before = self.read("core/skills/video-voice/SKILL.md")
        for body in (item["body"] + "x" * 12_001, item["body"] + "\n[a](khong-co.md)\n", item["body"].replace("name: video-voice", "name: khac"),
                     item["body"] + "\n{caption.sizee}\n", "Không có phần đầu."):
            with self.assertRaises(StoreError):
                skills.save_skill(self.root, "video-voice", body, item["sha"])
        with self.assertRaises(StoreError):
            skills.save_skill(self.root, "video-voice", item["body"] + "\nx\n", "0" * 64)
        self.assertEqual(self.read("core/skills/video-voice/SKILL.md"), before)
        self.assertFalse(any(file.exists() for file in self.copies()))

    def test_file_beside_the_skill_is_editable(self):
        name = "video-build/references/text-emphasis-motion.md"
        item = self.skill(name)
        skills.save_skill(self.root, name, item["body"] + "\nThêm.\n", item["sha"])
        self.assertTrue(self.read(f"core/skills/{name}").decode().replace("\r\n", "\n").endswith("\nThêm.\n"))

    def test_assistant_saves_a_skill(self):
        new = self.root / "nhap.md"
        new.write_text(self.skill()["body"] + "\n- Dòng mới.\n", encoding="utf-8")
        self.assertEqual(skills.main(["save", "video-voice", "--from", str(new), "--root", str(self.root)]), 0)
        self.assertIn("- Dòng mới.", self.skill()["body"])
        self.assertEqual(skills.main(["save", "../voice", "--from", str(new), "--root", str(self.root)]), 2)


if __name__ == "__main__":
    unittest.main()

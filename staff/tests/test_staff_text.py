"""The texts the assistant reads on a staff machine: the Owner's files with staff/text laid over them."""

import contextlib
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from desk.export import videos
from harness import context
from staff.build import pack
from tools import sync_skills

ROOT = Path(__file__).resolve().parents[2]
DOCTOR = re.compile(r"bác sĩ(?: hoặc | và |/|, )pháp lý|duyệt y khoa|duyệt pháp lý|pháp lý duyệt|bác sĩ duyệt|medical_status|legal_status|doctor/legal", re.I)
STOPS = "kịch bản, hình mẫu, bản nháp"


class StaffTextTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        for name in ("core", "brand", "docs"):
            shutil.copytree(ROOT / name, cls.root / name, ignore=lambda folder, names: [
                n for n in names if Path(folder, n).is_file() and Path(n).suffix not in {".md", ".json", ".css"} and n != "VERSION"
                or n in {"superpowers", "archive"}])
        for name in ("AGENTS.md", "harness/config.json", "tools/frame_kit/__init__.py"):
            (cls.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, cls.root / name)
        pack.lay_text(cls.root)
        cls.texts = {path.relative_to(cls.root).as_posix(): path.read_text(encoding="utf-8")
                     for path in (cls.root / "AGENTS.md", *cls.root.glob("core/**/*.md"), *cls.root.glob("brand/**/*.md"))
                     if path.name != "CHANGELOG.md"}

    def test_no_text_asks_for_a_doctor_or_a_lawyer(self):
        found = [f"{name}: {match[0]}" for name, text in self.texts.items() for match in DOCTOR.finditer(text)]
        self.assertEqual(found, [])

    def test_every_text_is_short_enough(self):
        self.assertEqual([name for name, text in self.texts.items() if name != "core/WORKFLOW-SOURCES.md" and len(text) >= 12_000], [])

    def test_the_four_sentences_and_the_stops(self):
        text = self.texts["AGENTS.md"]
        for said in ("làm video mới", "làm tiếp", "sửa: …", "quay lại bản trước", "làm luôn tới bản nháp", "tools.edit --episode <id> undo",
                     "work.stops", "desk.settings.values", "desk.rules.texts", "desk.rules.skills"):
            self.assertIn(said, text)

    def test_the_draft_is_made_where_the_page_looks(self):
        text = self.texts["core/skills/video-review/SKILL.md"]
        self.assertIn(f"tools.master_audio --in <render.mp4> --sfx <mix.wav> --out episodes/<id>/{videos.DRAFT} --episode <id>`", text)
        self.assertNotIn("final.mp4", text)

    def test_links_lead_somewhere(self):
        for name in [n.relative_to(pack.TEXT / "files").as_posix() for n in (pack.TEXT / "files").rglob("*.md")]:
            here = (self.root / name).parent
            for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", self.texts[name]):
                self.assertTrue((here / link).resolve().exists() or (ROOT / name).parent.joinpath(link).resolve().exists(), f"{name}: {link}")

    def test_skill_copies_match(self):
        source = self.root / "core" / "skills"
        targets = tuple(self.root / tool / "skills" for tool in (".claude", ".agents"))
        with mock.patch.multiple(sync_skills, ROOT=self.root, SOURCE=source, TARGET=targets[0], TARGETS=targets), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(sync_skills.main([]), 0, out.getvalue())
            self.assertEqual(sync_skills.main(["--check"]), 0, out.getvalue())

    def test_the_next_step_is_read_from_the_staff_workflow(self):
        folder = self.root / "episodes" / "tai-kham"
        folder.mkdir(parents=True)
        (folder / "AGENTS.md").write_text("x", encoding="utf-8")
        record = {"id": "tai-kham", "version": "1", "profile": "footage-edit", "overrides": []}
        for layer in ("core", "brand"):
            record[layer] = {"version": (self.root / layer / "VERSION").read_text(encoding="utf-8").strip()}
        record["brand"]["id"] = json.loads((self.root / "brand" / "brand.json").read_text(encoding="utf-8"))["id"]
        (folder / "episode.json").write_text(json.dumps(record), encoding="utf-8")
        for said, step in (("", "video-script"), ("## 01/01/2027 · Duyệt G1", "video-look"), ("## 02/01/2027 · Duyệt G2", "video-build")):
            (folder / "decisions.md").write_text(said, encoding="utf-8")
            text = "\n".join(context.summary(self.root, "tai-kham"))
            self.assertIn(step, text)
            self.assertIn("brand/rules/rieng.md", text)
            self.assertIn(f"work.stops {STOPS}", text)

    def test_the_owner_changing_a_sentence_stops_the_build(self):
        with tempfile.TemporaryDirectory() as temp:
            for row in json.loads((pack.TEXT / "replace.json").read_text(encoding="utf-8")):
                path = Path(temp, row["file"])
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("đã đổi", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "0 lần"):
                pack.lay_text(Path(temp))

    def test_the_hooks_guard_every_command_edit_and_browser(self):
        hooks = json.loads((self.root / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        matcher = hooks["PreToolUse"][0]["matcher"]
        for tool in ("Bash", "PowerShell", "Read", "Grep", "Glob", "Edit", "Write", "MultiEdit", "NotebookEdit", "mcp__Claude_Browser__navigate",
                     "mcp__claude-in-chrome__computer", "mcp__computer-use__left_click", "mcp__terminal__run_in_terminal"):
            self.assertRegex(tool, rf"^(?:{matcher})$")
        self.assertIn("desk/export/guard.py", hooks["PreToolUse"][0]["hooks"][0]["command"])
        self.assertIn("harness.context", hooks["SessionStart"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()

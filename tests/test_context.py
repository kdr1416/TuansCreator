import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from harness.context import NEXT, active_episode, approved_gate, gate_docs, sections, summary

ROOT = Path(__file__).resolve().parents[1]
PUNCHY = "core/profiles/footage-edit/styles/footage-edit-punchy.json"
EXPLAINER = "core/profiles/explainer/rules.json"
FIFTEEN = json.loads((ROOT / "tests" / "fixtures" / "repo" / EXPLAINER).read_text(encoding="utf-8"))["effects"]


class GateTest(unittest.TestCase):
    def test_only_a_recorded_approval_counts(self) -> None:
        for heading, gate in {
            "G3 · duyệt · 2026-12-17": "G3",
            "2026-11-29 · G4 duyệt bản nháp (Owner)": "G4",
            "G4 · nháp r4 · 2026-12-19 · ĐÃ DUYỆT": "G4",
            "Duyệt cuối và render · 2026-12-25": "FINAL",
            "G3 · đề xuất · 2026-12-19 (chờ Owner duyệt)": "",
            "2026-12-09 · G1 candidate (chờ Owner)": "",
            "Bác sĩ duyệt lời, claim; vào G3": "",
            "Kiểu chữ nhấn · duyệt · 2026-12-24": "",
        }.items():
            self.assertEqual(approved_gate(heading), gate, heading)

    def test_sections_are_read_by_date_not_by_place(self) -> None:
        text = "## 2026-12-09 · G4 duyệt\na\n## 2026-12-08 · G3 duyệt\nb\n## Rà (10/12/2026)\nc\n"
        self.assertEqual([number for _, number, _ in sections(text)], [3, 1, 5])


class GateDocsTest(unittest.TestCase):
    def test_every_gate_lists_files_that_exist(self) -> None:
        for profile in ("explainer", "footage-edit"):
            common = gate_docs(ROOT, "FINAL", profile)
            self.assertTrue(common)
            for approved in NEXT:
                docs = gate_docs(ROOT, approved, profile)
                self.assertEqual([d for d in docs if not (ROOT / d).is_file()], [], (approved, profile))
                self.assertEqual(len(docs) > len(common), approved in ("", "G1", "G2", "G3"), (approved, profile))


class SummaryTest(unittest.TestCase):
    def test_explainer_gates_read_the_picture_rules(self) -> None:
        for workflow in (ROOT, ROOT / "staff" / "text" / "files"):
            for approved, gate in (("", "G1"), ("G1", "G2"), ("G2", "G3")):
                with self.subTest(root=workflow.name, gate=gate):
                    docs = gate_docs(workflow, approved, "explainer")
                    self.assertIn("brand/styles/explainer.md", docs)
                    for doc in docs:
                        if (ROOT / doc).is_file():
                            self.assertLess(len((ROOT / doc).read_text(encoding="utf-8")), 12_000, doc)

    def test_state_comes_from_the_live_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            files = {
                "harness/config.json": {"core_root": "core", "brand_root": "brand", "episodes_root": "episodes"},
                "brand/settings.json": (ROOT / "tests/fixtures/repo/brand/settings.json").read_text(encoding="utf-8"),
                "core/VERSION": "1", "brand/VERSION": "1", "brand/AGENTS.md": "", "brand/STYLE.md": "",
                "brand/tokens.json": {},
                "brand/brand.json": {"id": "b", "version": "1", "style": {"path": "STYLE.md"},
                                     "tokens": {"path": "tokens.json"}},
                "episodes/tap-cu/decisions.md": "",
                "episodes/tap-mot/episode.json": {"id": "tap-mot", "version": "1", "profile": "footage-edit",
                                                  "core": {"version": "1"}, "brand": {"id": "b", "version": "1"}},
                "episodes/tap-mot/AGENTS.md": "",
                "episodes/tap-mot/edit.json": {"revision": "r2", "segments": [{}, {}]},
                "episodes/tap-mot/edit-r3.json": {},
                "episodes/tap-mot/decisions.md": "## G2 · duyệt · 2026-12-24\n- Owner: \"Duyệt G2\".\n"
                                                 "## Góp ý 1 · 2026-12-25\n- Owner: \"chữ bị sai\".\n"
                                                 "## Mở\n| Điểm | Ai |\n| --- | --- |\n| Hình V1 | Bác sĩ |\n",
            }
            for name, value in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
            os.utime(root / "episodes/tap-cu/decisions.md", (1, 1))
            self.assertEqual(active_episode(root), "tap-mot")
            text = "\n".join(summary(root, "tap-mot"))
            for part in ("Bước kế: G3", "r2 · 2 đoạn · chưa đăng ký", "KHÔNG dùng: edit-r3.json", "Lint: chưa chạy",
                         'Owner: "chữ bị sai"', "| Hình V1 | Bác sĩ |", "Mục mới nhất: Góp ý 1", "Thông số: work.hooks 2–3"):
                self.assertIn(part, text)
            self.assertNotIn("Điểm |", text)

    def test_every_real_episode_fits_one_screen(self) -> None:
        for path in ROOT.glob("episodes/*/episode.json"):
            with self.subTest(path.parent.name):
                self.assertLessEqual(len(summary(ROOT, path.parent.name)), 40)


class KindTest(unittest.TestCase):
    """The numbers and effects printed are those of the episode's kind of video."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        shutil.copytree(ROOT / "tests" / "fixtures" / "repo", self.root, dirs_exist_ok=True)
        self.write("harness/config.json", {"core_root": "core", "brand_root": "brand", "episodes_root": "episodes"})
        self.write("brand/brand.json", {"id": "b", "version": "1", "style": {"path": "STYLE.md"}, "tokens": {"path": "tokens.json"}})
        for name, text in {"core/VERSION": "1", "brand/VERSION": "1", "brand/tokens.json": "{}", "brand/AGENTS.md": "",
                           "brand/STYLE.md": "cỡ {caption.size}, hai tiếng cách {lint.sfx_min_gap_sec} s"}.items():
            self.write(name, text)

    def write(self, name: str, value) -> None:
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    def change(self, name: str, **values) -> None:
        self.write(name, {**json.loads((self.root / name).read_text(encoding="utf-8")), **values})

    def lines(self, profile: str, style: str | None = None) -> list[str]:
        self.write("episodes/tap-mot/episode.json", {"id": "tap-mot", "version": "1", "profile": profile, "core": {"version": "1"},
                                                     "brand": {"id": "b", "version": "1"}, **({"style": style} if style else {})})
        self.write("episodes/tap-mot/decisions.md", "")
        return summary(self.root, "tap-mot")

    def test_context_shows_the_kinds_numbers(self) -> None:
        self.change(PUNCHY, settings={"caption": {"size": 78}})
        self.change(EXPLAINER, lint_edit={"sfx_min_gap_sec": 0.8})
        self.change("core/profiles/footage-edit/rules.json", lint_edit={"sfx_min_gap_sec": 2})
        self.assertIn("caption.size 78 · lint.sfx_min_gap_sec 2", "\n".join(self.lines("footage-edit", "footage-edit-punchy")))
        text = "\n".join(self.lines("explainer"))
        self.assertIn("lint.sfx_min_gap_sec 0,8", text)
        self.assertNotIn("caption.size 78", text)

    def test_context_lists_effects_turned_off(self) -> None:
        self.assertNotIn("đang tắt", "\n".join(self.lines("explainer")))
        self.change(EXPLAINER, effects=[name for name in FIFTEEN if name not in ("pop", "whip")])
        self.assertIn("Hiệu ứng đang tắt: whip, pop", self.lines("explainer"))
        self.assertNotIn("đang tắt", "\n".join(self.lines("footage-edit")))

    def test_broken_kind_file_does_not_stop_context(self) -> None:
        for path, broken, kind in ((PUNCHY, '{"settings": ', ("footage-edit", "footage-edit-punchy")),
                                   (EXPLAINER, '{"settings": {"master": {"lufs": "to"}}}', ("explainer",))):
            with self.subTest(path):
                self.write(path, broken)
                lines = self.lines(*kind)
                self.assertEqual(len([line for line in lines if line.startswith("! ") and path in line]), 1, lines)
                self.assertTrue(any(line.startswith("Đọc: ") for line in lines))


if __name__ == "__main__":
    unittest.main()

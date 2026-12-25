import json
import os
import tempfile
import unittest
from pathlib import Path

from harness.context import NEXT, active_episode, approved_gate, gate_docs, sections, summary

ROOT = Path(__file__).resolve().parents[1]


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
    def test_state_comes_from_the_live_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            files = {
                "harness/config.json": {"core_root": "core", "brand_root": "brand", "episodes_root": "episodes"},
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
                         'Owner: "chữ bị sai"', "| Hình V1 | Bác sĩ |", "Mục mới nhất: Góp ý 1"):
                self.assertIn(part, text)
            self.assertNotIn("Điểm |", text)

    def test_every_real_episode_fits_one_screen(self) -> None:
        for path in ROOT.glob("episodes/*/episode.json"):
            with self.subTest(path.parent.name):
                self.assertLessEqual(len(summary(ROOT, path.parent.name)), 40)


if __name__ == "__main__":
    unittest.main()

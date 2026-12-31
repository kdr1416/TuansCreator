import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tools import build_edit, edit as tool, lint_edit
from tools.edit import EditError, apply_change, diff, dump_like, fresh

EDIT = {"revision": "r1", "captionStyle": {"phrase": True, "top": 1500}, "segments": [{"id": "E01", "in": 0.0, "out": 2.0}, {"id": "E02", "in": 3, "out": 5}],
        "overlays": [{"id": "O1", "type": "text", "segment": "E01", "text": "Đá", "size": 92}, {"id": "O2", "type": "broll", "segment": "E01", "holdUntil": "E02"}],
        "sfx": [{"id": "S1", "on": "O1", "volume": 0.9}]}


class ChangeTest(unittest.TestCase):
    def test_set_add_remove(self):
        new = apply_change(EDIT, {
            "remove": ["S1"], "set": {"O1": {"size": 140, "text": None}, "root": {"captionStyle": {"top": 1400}}},
            "add": {"segments": [{"id": "E00", "after": None}, {"id": "E01b", "after": "E01"}], "overlays": [{"id": "O3", "segment": "E01b"}]}})
        self.assertEqual([s["id"] for s in new["segments"]], ["E00", "E01", "E01b", "E02"])
        self.assertEqual(new["overlays"][0], {"id": "O1", "type": "text", "segment": "E01", "size": 140})
        self.assertEqual(new["overlays"][-1], {"id": "O3", "segment": "E01b"})
        self.assertEqual((new["sfx"], new["captionStyle"]), ([], {"phrase": True, "top": 1400}))
        self.assertEqual(EDIT["overlays"][0]["size"], 92)
        self.assertIn("O1.size: 92 → 140", diff(EDIT, new))
        self.assertIn('O1.text: "Đá" → (bỏ)', diff(EDIT, new))

    def test_wrong_ids_and_broken_references_are_errors(self):
        for change in ({"set": {"O9": {"size": 1}}}, {"remove": ["O9"]}, {"remove": ["O1"]}, {"remove": ["E02"]}, {"set": {"O1": {"pairWith": "O9"}}},
                       {"add": {"overlays": [{"id": "E01"}]}}, {"add": {"overlays": [{"type": "text"}]}}, {"add": {"sfx": [{"id": "S2", "after": "O1"}]}},
                       {"add": {"overlay": []}}, {"set": {"root": {"overlays": []}}}, {"sett": {}}, {}, {"set": {"O1": {"id": "O2"}}},
                       {"set": {"root": {"cine": {"leak": ["E09"]}}}}):
            with self.subTest(change), self.assertRaises(EditError):
                apply_change(EDIT, change)

    def test_layout_is_kept(self):
        for indent in (1, 2):
            for end in ("", "\n"):
                for newline in ("\n", "\r\n"):
                    text = (json.dumps(EDIT, ensure_ascii=False, indent=indent) + end).replace("\n", newline)
                    self.assertEqual(dump_like(text, EDIT), text)

    def test_a_moved_time_is_not_a_new_finding(self):
        old = [{"code": "GAP", "detail": "overlay O1 ends 0.52 s before E02"}]
        self.assertEqual(fresh(old, [{"code": "GAP", "detail": "overlay O1 ends 1.4 s before E02"}]), [])
        self.assertEqual(len(fresh(old, old * 2)), 1)
        self.assertEqual(len(fresh(old, [{"code": "GAP", "detail": "overlay O2 ends 0.52 s before E02"}])), 1)


class ApplyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ep = Path(temp.name) / "episodes" / "demo"
        (self.ep / "build").mkdir(parents=True)
        self.path, self.props = self.ep / "edit.json", self.ep / "build" / "props.json"
        self.raw = json.dumps(EDIT, ensure_ascii=False, indent=2).replace("\n", "\r\n").encode()
        self.path.write_bytes(self.raw)
        self.props.write_bytes(b"old props")
        self.findings = lambda edit: []  # blockers the fake lint reports
        self.build_error = None
        for target, name, value in ((tool, "ROOT", Path(temp.name)), (lint_edit, "lint_edit", self.lint), (build_edit, "build_props", self.build)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def lint(self, path, episode_id):
        return {"status": "", "blockers": self.findings(json.loads(path.read_text(encoding="utf-8"))), "warnings": []}

    def build(self, episode_id):
        edit = json.loads(self.path.read_text(encoding="utf-8"))
        if self.build_error and edit["overlays"][0]["size"] != 92:
            raise self.build_error
        return {"fps": 30, "durationInFrames": 120, "overlays": [{"id": o["id"], "startFrame": 0, "durationFrames": 30} for o in edit["overlays"]]}

    def run_tool(self, change, *options):
        stdin = SimpleNamespace(buffer=io.BytesIO(json.dumps(change).encode()))
        out = io.StringIO()
        with mock.patch.object(tool.sys, "stdin", stdin), contextlib.redirect_stdout(out):
            code = tool.main(["--episode", "demo", "apply", *options])
        self.assertFalse((self.ep / "edit.tmp.json").exists())
        return code, out.getvalue()

    def assert_untouched(self):
        self.assertEqual((self.path.read_bytes(), self.props.read_bytes()), (self.raw, b"old props"))

    def test_only_the_changed_line_differs(self):
        code, out = self.run_tool({"set": {"O1": {"size": 140}}})
        self.assertEqual(code, 0, out)
        self.assertEqual(self.path.read_bytes(), self.raw.replace(b'"size": 92', b'"size": 140'))
        self.assertEqual(json.loads(self.props.read_text(encoding="utf-8"))["durationInFrames"], 120)
        self.assertEqual([p.read_bytes() for p in (self.ep / "build" / "history").iterdir()], [self.raw])
        self.assertIn("O1: 0:00.0–0:01.0", out)

    def test_nothing_is_written_on_error(self):
        block = [{"code": "X", "detail": "size"}]
        self.findings = lambda edit: block if edit["overlays"][0]["size"] != 92 else []
        for change, options in (({"set": {"O1": {"size": 140}}}, ()), ({"set": {"O9": {"size": 1}}}, ()), ({"set": {"O1": {"size": 92}}}, ())):
            code, _ = self.run_tool(change, *options)
            self.assertEqual(code, 2)
            self.assert_untouched()
        self.findings = lambda edit: []
        self.assertEqual(self.run_tool({"set": {"O1": {"size": 140}}}, "--dry-run")[0], 0)
        self.assert_untouched()

    def test_failed_build_restores_both_files(self):
        self.build_error = ValueError("no media")
        code, out = self.run_tool({"set": {"O1": {"size": 140}}})
        self.assertEqual(code, 2)
        self.assertIn("no media", out)
        self.assert_untouched()

    def test_old_blocker_does_not_stop_the_edit_but_stops_the_build(self):
        self.findings = lambda edit: [{"code": "X", "detail": "old"}]
        code, out = self.run_tool({"set": {"O1": {"size": 140}}})
        self.assertEqual(code, 0)
        self.assertIn("có sẵn", out)
        self.assertNotEqual(self.path.read_bytes(), self.raw)
        self.assertEqual(self.props.read_bytes(), b"old props")

    def undo(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = tool.main(["--episode", "demo", "undo"])
        self.assertFalse((self.ep / "edit.tmp.json").exists())
        return code, out.getvalue()

    def test_undo_goes_one_change_back_each_time(self):
        self.run_tool({"set": {"O1": {"size": 140}}})
        second = self.path.read_bytes()
        with mock.patch.object(tool.time, "strftime", return_value="20990101-000000"):  # the later change
            self.run_tool({"set": {"O1": {"size": 150}}})
        third = self.path.read_bytes()
        code, out = self.undo()
        self.assertEqual((code, self.path.read_bytes()), (0, second), out)
        self.assertIn("O1.size: 150 → 140", out)
        self.assertEqual(self.undo()[0], 0)
        self.assertEqual(self.path.read_bytes(), self.raw)
        self.assertEqual({p.read_bytes() for p in (self.ep / "build" / "history").glob("undone-*.json")}, {second, third})
        self.assertEqual(json.loads(self.props.read_text(encoding="utf-8"))["durationInFrames"], 120)
        code, out = self.undo()
        self.assertEqual((code, self.path.read_bytes()), (2, self.raw))
        self.assertIn("Không còn bản nào cũ hơn", out)

    def test_undo_skips_a_copy_that_is_the_same_as_now(self):
        self.build_error = ValueError("no media")
        self.run_tool({"set": {"O1": {"size": 140}}})  # its build failed, so the copy it left is today's file
        self.assertEqual(self.undo()[0], 2)
        self.assertEqual(self.path.read_bytes(), self.raw)

    def test_undo_that_cannot_build_changes_nothing(self):
        history = self.ep / "build" / "history"
        history.mkdir()
        old = history / "edit-20260101-000000-abcdef.json"
        old.write_bytes(self.raw.replace(b'"size": 92', b'"size": 140'))
        self.build_error = ValueError("no media")
        code, out = self.undo()
        self.assertEqual(code, 2)
        self.assertIn("no media", out)
        self.assert_untouched()
        self.assertEqual(list(history.iterdir()), [old])


if __name__ == "__main__":
    unittest.main()

"""desk/common/store.py: every save can be undone, nothing outside the allowed files is written."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from desk.common import store
from desk.common.store import StoreError

STYLE = "brand/STYLE.md"
RULE = "brand/rules/captions.md"


class StoreTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Nguyễn Văn A ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in (STYLE, RULE, f"template/{STYLE}"):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_bytes("mẫu\r\n".encode())

    def text(self, path=STYLE):
        file = self.root / path
        return file.read_bytes().decode() if file.exists() else None

    def test_reset_then_undo(self):
        store.write(self.root, "Sửa phong cách", {STYLE: "của tôi".encode()})
        store.write(self.root, "Về bản mẫu", {STYLE: store.template(self.root, STYLE)})
        self.assertEqual(self.text(), "mẫu\r\n")
        self.assertEqual(store.undo(self.root), "Về bản mẫu")
        self.assertEqual(self.text(), "của tôi")
        self.assertIsNone(store.template(self.root, RULE))

    def test_three_undos_walk_back(self):
        new = "brand/rules/rieng.md"
        store.write(self.root, "một", {STYLE: b"1", RULE: b"r1"})
        store.write(self.root, "hai", {new: b"moi"})
        store.write(self.root, "ba", {STYLE: None})
        self.assertIsNone(self.text())
        self.assertEqual([store.undo(self.root) for _ in range(3)], ["ba", "hai", "một"])
        self.assertEqual([self.text(), self.text(RULE), self.text(new)], ["mẫu\r\n", "mẫu\r\n", None])
        with self.assertRaisesRegex(StoreError, "Không còn"):
            store.undo(self.root)

    def test_same_content_is_not_a_step(self):
        store.write(self.root, "không đổi gì", {STYLE: "mẫu\r\n".encode()})
        with self.assertRaises(StoreError):
            store.undo(self.root)

    def test_undo_refuses_a_file_changed_elsewhere(self):
        store.write(self.root, "một", {STYLE: b"1"})
        (self.root / STYLE).write_bytes(b"tro ly sua")
        with self.assertRaisesRegex(StoreError, "đã đổi ở nơi khác"):
            store.undo(self.root)
        self.assertEqual(self.text(), "tro ly sua")

    def test_undo_of_a_step_that_also_wrote_the_field_card(self):  # version 1.0.1 did; the card belongs to the program now
        store.write(self.root, "một", {STYLE: b"1"})
        step = next((self.root / store.HISTORY).glob("*.json"))
        entry = json.loads(step.read_text(encoding="utf-8"))
        entry["files"]["docs/edit-fields.md"] = {"before": "eA==", "after": "0"}
        step.write_text(json.dumps(entry), encoding="utf-8")
        self.assertEqual(store.undo(self.root), "một")
        self.assertEqual((self.text(), self.text("docs/edit-fields.md")), ("mẫu\r\n", None))

    def test_path_escape_refused(self):
        for path in ("../x", "C:/x", "/x", "brand/../core/rules/workflow.md", "core/rules/medical-release.md", "brand/rules/privacy.md",
                     "brand/rules/Privacy.md", "brand/rules/privacy.md.", "brand\\STYLE.md", "tools/edit.py", "episodes/a/edit.json"):
            with self.subTest(path), self.assertRaises(StoreError):
                store.write(self.root, "x", {path: b"x"})
        self.assertFalse((self.root / "core").exists())

    def test_failed_write_keeps_every_file(self):
        real, calls = os.replace, []

        def fail_on_second(source, target):
            if Path(target).name == "captions.md":
                calls.append(1)
                raise PermissionError("in use")
            real(source, target)

        with mock.patch.object(store.os, "replace", fail_on_second), mock.patch.object(store.time, "sleep"):
            with self.assertRaisesRegex(StoreError, "Không ghi được"):
                store.write(self.root, "hai file", {STYLE: b"1", RULE: b"2"})
        self.assertGreater(len(calls), 1)
        self.assertEqual([self.text(), self.text(RULE)], ["mẫu\r\n"] * 2)
        self.assertEqual([p.name for p in self.root.rglob("*") if p.is_file() and p.name not in ("STYLE.md", "captions.md")], [])


if __name__ == "__main__":
    unittest.main()

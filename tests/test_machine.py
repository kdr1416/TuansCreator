"""tools.machine: how this computer runs the heavy steps (local/machine.json)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import machine
from tools.machine import choose, load, write


class MachineTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def save(self, data) -> None:
        (self.root / "local").mkdir(exist_ok=True)
        (self.root / "local/machine.json").write_text(
            data if isinstance(data, str) else json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_missing_file_keeps_today_values(self):
        got = load(self.root)
        self.assertEqual((got["lanes"], got["whisper_model"], got["device"], got["compute_type"]),
                         (3, "large-v3", "auto", "auto"))
        if Path("D:/").exists():
            self.assertEqual(got["temp"], "D:/Temp/remotion")
        self.assertEqual(set(got), {"lanes", "whisper_model", "device", "compute_type", "temp", "chrome", "user", "backup_dir"})

    def test_broken_file_falls_back(self):
        self.save("{hỏng")
        self.assertEqual(load(self.root)["lanes"], 3)

    def test_tiers(self):
        self.assertEqual(choose({"ram_gb": 32, "free_gb": 200, "vram_gb": 8})["lanes"], 3)
        middle = choose({"ram_gb": 24, "free_gb": 200, "vram_gb": 6})
        self.assertEqual((middle["compute_type"], middle["lanes"]), ("int8_float16", 2))
        self.assertEqual(choose({"ram_gb": 15.8, "free_gb": 200, "vram_gb": 6})["lanes"], 1)
        light = choose({"ram_gb": 15.8, "free_gb": 200, "vram_gb": 0})
        self.assertEqual((light["device"], light["lanes"], light["compute_type"], light["whisper_model"], light["refuse"]),
                         ("cpu", 1, "int8", "medium", None))
        self.assertIn("RAM", choose({"ram_gb": 8, "free_gb": 200, "vram_gb": 0})["refuse"])
        self.assertIn("ổ", choose({"ram_gb": 32, "free_gb": 39, "vram_gb": 8})["refuse"])

    def test_user_choice_survives_write(self):
        strong, weak = {"ram_gb": 32, "free_gb": 200, "vram_gb": 8}, {"ram_gb": 16, "free_gb": 200, "vram_gb": 0}
        with mock.patch.object(machine, "measure", return_value=strong):
            write(self.root)
        saved = json.loads((self.root / "local/machine.json").read_text(encoding="utf-8"))
        self.save({**saved, "user": "Ngọc", "backup_dir": "Z:/Sao lưu", "lanes": 2})
        with mock.patch.object(machine, "measure", return_value=weak):
            write(self.root)
        got = load(self.root)
        self.assertEqual((got["user"], got["backup_dir"], got["lanes"]), ("Ngọc", "Z:/Sao lưu", 2))
        self.assertEqual((got["device"], got["whisper_model"]), ("cpu", "medium"))  # untouched keys follow the new measure

    def test_write_goes_on_when_the_install_itself_used_the_free_space(self):
        with mock.patch.object(machine, "measure", return_value={"ram_gb": 32, "free_gb": 33, "vram_gb": 8, "gpu": "RTX"}), \
                mock.patch.object(machine, "write") as wrote, mock.patch("builtins.print"):
            self.assertEqual((machine.main([]), wrote.called), (1, False))
            self.assertEqual((machine.main(["--write"]), wrote.called), (0, True))

    def test_measure_reads_this_computer(self):
        got = machine.measure()
        self.assertGreater(got["ram_gb"], 1)
        self.assertGreater(got["free_gb"], 0)
        self.assertGreaterEqual(got["vram_gb"], 0)


if __name__ == "__main__":
    unittest.main()

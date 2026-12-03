import json
import subprocess
import sys
import unittest
from pathlib import Path

from tools.check_seek import check_seek


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "check_seek"
TEST_FRAMES = (0, 25, 60, 95, 120, 149)


class CheckSeekTest(unittest.TestCase):
    def _assert_passing_report(self, report: dict, expected_globals: dict) -> None:
        self.assertEqual(report["result"], "pass", report)
        self.assertIn(report["engine"], ("playwright-chromium", "node-dom-canvas-verifier"))
        self.assertEqual(report["frames"], list(TEST_FRAMES))
        self.assertEqual(report["orders"]["forward"], list(TEST_FRAMES))
        self.assertEqual(report["orders"]["backward"], list(reversed(TEST_FRAMES)))
        self.assertGreaterEqual(len(report["orders"]["random"]), len(TEST_FRAMES) + 2)
        self.assertEqual(report["mismatchedFrames"], [])

        env = report["environment"]
        self.assertTrue(env["platform"])
        self.assertTrue(env["pythonVersion"])
        self.assertTrue(env["browserOrRuntimeVersion"])

        seen_hashes = set()
        for f in TEST_FRAMES:
            entry = report["hashes"][str(f)]
            self.assertTrue(entry["match"], f"Frame {f} mismatched: {entry}")
            self.assertEqual(len(entry["forward"]), 64)
            self.assertEqual(entry["forward"], entry["backward"])
            self.assertEqual(entry["forward"], entry["random"])
            seen_hashes.add(entry["forward"])

        # Ensure frames actually change over time (not a frozen/empty render)
        self.assertGreater(len(seen_hashes), 1, "All frames produced identical hashes")
        self.assertEqual(report["loadedGlobals"], expected_globals)

    def test_core_scene_passes_forward_backward_random_seek(self):
        report = check_seek(FIXTURES / "core-scene", frames=TEST_FRAMES, seed=20261120)
        self._assert_passing_report(
            report,
            {"EDOPI": True, "paper": False, "PIXI": False, "THREE": False, "p5": False},
        )

        # Verify CLI exit code 0 and JSON output
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "tools.check_seek",
                "--scene-dir",
                str(FIXTURES / "core-scene"),
                "--frames",
                "0,25,60,95,120,149",
                "--seed",
                "20261120",
                "--json",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        cli_data = json.loads(proc.stdout)
        self.assertEqual(cli_data["result"], "pass")
        self.assertEqual(cli_data["mismatchedFrames"], [])

    def test_core_scene_does_not_load_unused_adapters(self):
        report = check_seek(FIXTURES / "core-scene", frames=(0, 60, 149), seed=20261120)
        self.assertEqual(report["result"], "pass", report)
        self.assertTrue(report["loadedGlobals"]["EDOPI"])
        self.assertFalse(report["loadedGlobals"]["paper"])
        self.assertFalse(report["loadedGlobals"]["PIXI"])
        self.assertFalse(report["loadedGlobals"]["THREE"])
        self.assertFalse(report["loadedGlobals"]["p5"])

    def test_paper_adapter_passes_check_seek(self):
        report = check_seek(FIXTURES / "paper-scene", frames=TEST_FRAMES, seed=20261120)
        self._assert_passing_report(
            report,
            {"EDOPI": True, "paper": True, "PIXI": False, "THREE": False, "p5": False},
        )

    def test_pixi_adapter_passes_check_seek(self):
        report = check_seek(FIXTURES / "pixi-scene", frames=TEST_FRAMES, seed=20261120)
        self._assert_passing_report(
            report,
            {"EDOPI": True, "paper": False, "PIXI": True, "THREE": False, "p5": False},
        )

    def test_three_adapter_passes_check_seek(self):
        report = check_seek(FIXTURES / "three-scene", frames=TEST_FRAMES, seed=20261120)
        self._assert_passing_report(
            report,
            {"EDOPI": True, "paper": False, "PIXI": False, "THREE": True, "p5": False},
        )

    def test_p5_adapter_passes_check_seek(self):
        report = check_seek(FIXTURES / "p5-scene", frames=TEST_FRAMES, seed=20261120)
        self._assert_passing_report(
            report,
            {"EDOPI": True, "paper": False, "PIXI": False, "THREE": False, "p5": True},
        )

    def test_stateful_nondeterministic_scene_fails_check_seek(self):
        report = check_seek(FIXTURES / "nondeterministic-scene", frames=TEST_FRAMES, seed=20261120)
        self.assertEqual(report["result"], "fail", report)
        self.assertTrue(len(report["mismatchedFrames"]) > 0)
        for f in report["mismatchedFrames"]:
            self.assertFalse(report["hashes"][str(f)]["match"])

        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "tools.check_seek",
                "--scene-dir",
                str(FIXTURES / "nondeterministic-scene"),
                "--frames",
                "0,25,60,95,120,149",
                "--seed",
                "20261120",
                "--json",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        cli_data = json.loads(proc.stdout)
        self.assertEqual(cli_data["result"], "fail")
        self.assertTrue(len(cli_data["mismatchedFrames"]) > 0)


if __name__ == "__main__":
    unittest.main()

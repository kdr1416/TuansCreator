import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CliTest(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "videocreator_harness", *args, "--episode", "tai-kham", "--json"],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        )

    def test_read_only_status_is_deterministic(self):
        sources = [ROOT / path for path in ("review/scenes.json", "review/claims.csv", "review/assets.csv")]
        before = [p.read_bytes() for p in sources]
        first = self.run_cli("status")
        second = self.run_cli("status")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        status = json.loads(first.stdout)
        self.assertEqual(status["revision"], "VS-09-r1")
        self.assertEqual(status["scene_count"], 9)
        self.assertEqual(len(status["trials"]), 4)
        self.assertFalse(status["final_execution_available"])
        self.assertEqual([p.read_bytes() for p in sources], before)

    def test_blocked_check_returns_structured_reason(self):
        # final-render is always blocked in M1, so it exercises the blocked path on the real episode.
        result = self.run_cli("check", "--action", "final-render")
        self.assertEqual(result.returncode, 2, result.stderr)
        blockers = json.loads(result.stdout)["blockers"]
        self.assertTrue(any(b["code"] == "final_execution_unavailable" and b["source"] and b["detail"]
                            for b in blockers))

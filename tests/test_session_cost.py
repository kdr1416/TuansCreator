import json
import tempfile
import unittest
from pathlib import Path

from tools.session_cost import cost_of, read_all

M = 10**6
FULL = {"input_tokens": M, "output_tokens": M, "cache_read_input_tokens": M, "cache_creation_input_tokens": 2 * M,
        "cache_creation": {"ephemeral_1h_input_tokens": M, "ephemeral_5m_input_tokens": M}}


def line(mid: str, minute: int, command: str = "", model: str = "claude-opus-5-6") -> str:
    return json.dumps({"type": "assistant", "timestamp": f"2026-12-25T10:{minute:02d}:00.000Z", "message": {
        "id": mid, "model": model, "usage": {"input_tokens": M},
        "content": [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]}}) + "\n"


class SessionCostTest(unittest.TestCase):
    def test_prices(self):
        self.assertAlmostEqual(cost_of("claude-opus-5-6", FULL), 37.2)
        self.assertAlmostEqual(cost_of("claude-sonnet-5-6", FULL), 18.6)

    def test_turns_follow_the_last_named_episode_and_agents_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            (logs / "s1.jsonl").write_text(
                line("a", 0) + line("b", 1, "cat episodes/tap-mot/edit.json") + line("b", 1) + line("c", 2)
                + line("d", 5, "python -m tools.x --episode tap-hai") + line("e", 6, "ls episodes/khong-co"), encoding="utf-8")
            (logs / "s1" / "subagents").mkdir(parents=True)
            (logs / "s1" / "subagents" / "x.jsonl").write_text(line("f", 3, "ls", "claude-sonnet-5-6"), encoding="utf-8")
            turns = read_all(logs, {"tap-mot", "tap-hai"}, 0)
        self.assertEqual([t.episode for t in turns if not t.agent], ["(chung)", "tap-mot", "tap-mot", "tap-hai", "tap-hai"])
        self.assertEqual([(t.episode, t.usd) for t in turns if t.agent], [("tap-mot", 2.0)])


if __name__ == "__main__":
    unittest.main()

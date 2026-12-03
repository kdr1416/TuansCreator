import unittest

from tools import sync_skills


class SkillsSyncTest(unittest.TestCase):
    """core/skills is the single source; .claude/skills must be the generated copy with working links."""

    def test_claude_skills_are_generated_and_links_resolve(self):
        self.assertEqual(sync_skills.main(["--check"]), 0)

    def test_links_are_rewritten_for_the_target_folder(self):
        src = sync_skills.SOURCE / "demo"
        dst = sync_skills.TARGET / "demo"
        text = "[a](../../WORKFLOW.md#x) [b](../../../brand/STYLE.md) [c](https://example.org/a)"
        self.assertEqual(
            sync_skills.rewrite_links(text, src, dst),
            "[a](../../../core/WORKFLOW.md#x) [b](../../../brand/STYLE.md) [c](https://example.org/a)",
        )

import re
import unittest

from tools import edit_fields


class EditFieldsTest(unittest.TestCase):
    def test_card_matches_code(self):
        self.assertEqual(edit_fields.main(["--check"]), 0)

    def test_every_field_the_builder_reads_is_on_the_card(self):
        source = (edit_fields.ROOT / "tools" / "build_edit.py").read_text(encoding="utf-8")
        read = set(re.findall(r'\b(?:edit|seg|ov|cue)\.get\("(\w+)"', source))
        read |= set(re.findall(r'\b(?:edit|seg|ov|cue)\["(\w+)"\]', source)) - {"startFrame", "durationFrames"}  # computed
        self.assertGreater(len(read), 40)
        shown = set(re.findall(r"`(\w+)`", edit_fields.render()))
        self.assertEqual(read - shown, set())


if __name__ == "__main__":
    unittest.main()

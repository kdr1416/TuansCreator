import unittest

from tools.illustration_steps import step_html

SRC = """<html><head></head><body><script>
ready(() => {
  base();
  tag(S, { x: 1 });
  tag(S, { x: 2 });
});
</script></body></html>"""


class IllustrationStepsTest(unittest.TestCase):
    def test_markers_tag_statements_and_hide_after_drawing(self):
        out = step_html(SRC, [("tag(S, { x: 1", 1), ("tag(S, { x: 2", 2)])
        self.assertIn("  __s(1); tag(S, { x: 1 });", out)
        self.assertIn("  __s(2); tag(S, { x: 2 });", out)
        self.assertLess(out.index("__s(2); tag"), out.index("__done();"))
        self.assertIn("const __done", out.split("</head>")[0])

    def test_marker_must_match_one_statement(self):
        with self.assertRaises(ValueError):
            step_html(SRC, [("tag(S", 1)])
        with self.assertRaises(ValueError):
            step_html(SRC, [("missing(", 1)])


if __name__ == "__main__":
    unittest.main()

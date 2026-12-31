import unittest

from tools.run_tests import related


class RelatedTest(unittest.TestCase):
    def test_follows_imports(self):
        found = related(["tools/plan_edit.py"])
        self.assertLessEqual({"test_plan_edit", "test_build_edit", "test_lint_edit"}, found)
        self.assertNotIn("test_session_cost", found)
        self.assertIn("test_policy", related(["tests/test_episode.py"]))

    def test_nested_module_reaches_its_test(self):
        self.assertLessEqual({"test_desk_settings", "test_desk_store"}, related(["desk/common/store.py"]))
        found = related(["desk/settings/values.py"])
        self.assertIn("test_desk_settings", found)
        self.assertNotIn("test_desk_store", found)

    def test_other_files_run_everything(self):
        self.assertLessEqual({"test_session_cost", "test_policy"}, related(["brand/brand.json"]))

    def test_wrong_name_is_an_error(self):
        with self.assertRaises(SystemExit):
            related(["tools/khong_co.py"])


if __name__ == "__main__":
    unittest.main()

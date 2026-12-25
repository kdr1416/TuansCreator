import os
import tempfile
import unittest
from pathlib import Path

from tools import clean_episode as ce


class CleanEpisodeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ep = Path(tmp.name) / "ep"

    def put(self, rel, age, text="x"):
        path = self.ep / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        os.utime(path, (1e9 - age, 1e9 - age))

    def names(self, paths):
        return sorted(p.relative_to(self.ep).as_posix() for p in paths)

    def plan(self):
        drop, keep, _ = ce.plan(self.ep, self.ep / "none.json")
        return self.names(drop), self.names(keep)

    def test_keeps_final_newest_draft_and_everything_in_use(self):
        self.put("output/final.mp4", 1)
        self.put("output/render-final.mp4", 2)
        self.put("output/draft-g4.mp4", 3)
        self.put("build/drafts/draft-g4-v1.mp4", 9)
        self.put("build/draft-used.mp4", 9)
        self.put("build/draft-voice.wav", 9)
        self.put("build/V1-face.mp4", 9)
        self.put("source/media/approved-candidates/draft.mp4", 9)
        self.put("review/render-old.mp4", 9)
        self.put("build/final-pre-r2.mp4", 9)
        self.put("edit.json", 1, '{"media": {"V2": "build/draft-used.mp4"}}')
        self.assertEqual(self.plan(), (["build/drafts/draft-g4-v1.mp4", "output/render-final.mp4"], ["output/draft-g4.mp4"]))

    def test_without_final_the_newest_render_stays(self):
        self.put("output/render-draft.mp4", 5)
        self.assertEqual(self.plan(), ([], ["output/render-draft.mp4"]))
        self.put("output/draft-g4.mp4", 4)
        self.put("build/render-g3-anim.mp4", 1)
        self.assertEqual(self.plan(), (["output/render-draft.mp4"], ["build/render-g3-anim.mp4", "output/draft-g4.mp4"]))

    def test_heavy_folders_go_whole_but_scripts_beside_them_stay(self):
        self.put("build/trial/media.py", 1)
        self.put("build/trial/b/bundle.js", 1)
        self.put("build/trial/b/public/media/V1.mp4", 1)
        self.put("review/m/node_modules/a/index.js", 1)
        self.assertEqual(self.plan()[0], ["build/trial/b", "review/m/node_modules"])

    def test_build_tmp_goes_except_files_in_use(self):
        for name in ("probe.py", "a.wav", "render-x.mp4", "used.jpg"):
            self.put(f"build/tmp/{name}", 1)
        self.put("build/probe.py", 1)
        self.put("edit.json", 1, '{"media": {"BR1": "build/tmp/used.jpg"}}')
        self.assertEqual(self.plan(), (["build/tmp/a.wav", "build/tmp/probe.py", "build/tmp/render-x.mp4"], []))

    def test_temp_only_old_remotion_folders(self):
        for name, age in (("remotion-v4-old", 90000), ("remotion-v4-new", 60), ("mine", 90000)):
            (self.ep / name).mkdir(parents=True)
            stamp = ce.time.time() - age
            os.utime(self.ep / name, (stamp, stamp))
        self.assertEqual(self.names(ce.stale_temp(self.ep)), ["remotion-v4-old"])


if __name__ == "__main__":
    unittest.main()

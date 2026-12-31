"""desk/export: what the page checks, copies, logs and backs up when a person exports the final video."""
import functools
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_desk_settings import ROOT, make_root
from test_lint_edit import ASSETS, LintEditFixture

from desk.common.store import StoreError
from desk.export import backup, flicker, release, videos
from desk.export.guard import decide
from desk.settings import values

ID, GRAY = "tap-thu", "color=gray:s=1080x1920:r=30"
CLAIMS = '"claim_id","claim","source_url","source_locator","medical_status","legal_status"\n"C01","Nên siêu âm","%s","Mục 2","approved","approved"\n'


def video(out: Path, seconds: float = 2, picture: str = GRAY, sound: bool = True) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(encoded(seconds, picture, sound))
    return out


@functools.lru_cache
def encoded(seconds: float, picture: str, sound: bool) -> bytes:
    audio = ["-f", "lavfi", "-i", "sine=440:r=48000", "-c:a", "aac"] if sound else []
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "v.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", picture, *audio, "-t", str(seconds),
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(out)], check=True)
        return out.read_bytes()


def blinking(per_second: float, box: str = "x=0:y=0:w=iw:h=ih") -> str:
    half = 0.5 / per_second
    return f"color=black:s=108x192:r=30,drawbox={box}:color=white:t=fill:enable='lt(mod(t,{2 * half}),{half})'"


class FlickerTest(LintEditFixture, unittest.TestCase):
    def count(self, picture):
        return flicker.worst_second(video(self.dir / "f.mp4", 3, picture, sound=False))[0]

    def test_flicker_counts(self):
        self.assertEqual(self.count(blinking(5)), 5)
        self.assertEqual(self.count(blinking(2)), 2)
        self.assertEqual(self.count(blinking(5, "x=0:y=0:w=20:h=20")), 0)

    def test_flicker_says_when(self):
        calm = "color=black:s=108x192:r=30,drawbox=color=white:t=fill:enable='gt(t,2)*lt(mod(t,0.2),0.1)'"
        self.assertAlmostEqual(flicker.worst_second(video(self.dir / "f.mp4", 4, calm, sound=False))[1], 2, delta=0.2)


class ReleaseTest(LintEditFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.root = self.dir / "Video của tôi"
        make_root(self.root)
        env = mock.patch.dict(os.environ, {"VIDEO_SETTINGS_ROOT": ""})  # the copied tools read this folder's own numbers
        env.start()
        self.addCleanup(env.stop)
        for name in ("tools", "videocreator_harness", "harness"):
            shutil.copytree(ROOT / name, self.root / name, ignore=shutil.ignore_patterns("__pycache__", "episodes"))
        self.machine(user="Người Làm", backup_dir=str(self.dir / "chung"))
        (self.dir / "chung").mkdir()
        self.episode = self.root / "episodes" / ID
        (self.episode / "source").mkdir(parents=True)
        self.put("episode.json", {"id": ID, "profile": "footage-edit", "topic": "Tập thử"})
        self.put("edit.json", self.edit)
        (self.episode / "source/claims.csv").write_text("\ufeff" + CLAIMS % "https://x.vn/a", encoding="utf-8")
        (self.episode / "source/assets.csv").write_text("\ufeff" + ASSETS, encoding="utf-8")
        shutil.copy(self.dir / "source/transcript.json", self.episode / "source")
        self.age("edit.json", 60)
        self.draft = video(self.episode / "output/draft-g4.mp4")
        self.final = self.episode / "output/final.mp4"

    def machine(self, **data):
        (self.root / "local").mkdir(exist_ok=True)
        (self.root / "local/machine.json").write_text(json.dumps(data), encoding="utf-8")

    def put(self, name, data):
        path = self.episode / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def age(self, name, seconds):
        path = self.episode / name
        os.utime(path, (path.stat().st_mtime - seconds,) * 2)

    def look(self):
        return videos.review(self.root, ID)

    def export(self, sha=None, ticks=release.TICKS):
        return release.export(self.root, ID, sha or self.look()["sha"], list(ticks))

    def refused(self, message, **options):
        before = self.final.read_bytes() if self.final.is_file() else None
        with self.assertRaisesRegex(StoreError, message):
            self.export(**options)
        self.assertEqual(self.final.read_bytes() if self.final.is_file() else None, before)

    def test_review_shows_every_sentence_with_its_source(self):
        seen = self.look()
        self.assertEqual(seen["problems"], [])
        self.assertEqual([(s["said"], bool(s["claim"]), bool(s["source_url"])) for s in seen["sentences"]],
                         [("Hãy siêu âm tuyến vú định kỳ.", True, True)])
        self.assertEqual(seen["unsourced"], [{"said": "Xin chào, tôi là bác sĩ.", "reason": "lời chào"}])

    def test_export_needs_five_ticks(self):
        sha = self.look()["sha"]
        for missing in release.TICKS:
            self.refused("5 ô", sha=sha, ticks=[t for t in release.TICKS if t != missing])

    def test_export_copies_viewed_bytes(self):
        sha = self.look()["sha"]
        self.export(sha)
        self.assertEqual(hashlib.sha256(self.final.read_bytes()).hexdigest(), sha)
        line = json.loads((self.episode / "release.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((line["who"], line["sha256"], line["ticks"]), ("Người Làm", sha, list(release.TICKS)))
        self.assertEqual(sorted(p.name for p in self.final.parent.iterdir()), ["draft-g4.mp4", "final.mp4"])

    def test_export_asks_who(self):
        self.machine()
        self.refused("tên của bạn")

    def test_rebuilt_draft_refused(self):
        sha = self.look()["sha"]
        data = bytearray(self.draft.read_bytes())
        data[-1] ^= 1
        self.draft.write_bytes(data)
        self.refused("xem lại bản nháp mới", sha=sha)

    def test_edit_newer_than_draft_refused(self):
        self.age("edit.json", -120)
        self.refused("sửa sau khi dựng")

    def test_claim_without_source_refused(self):
        for table in (CLAIMS.splitlines()[0] + "\n", CLAIMS % " "):
            (self.episode / "source/claims.csv").write_text("\ufeff" + table, encoding="utf-8")
            self.refused("chưa có nguồn")

    def test_sentence_without_claim_or_reason_refused(self):
        del self.edit["segments"][0]["noClaimReason"]
        self.put("edit.json", self.edit)
        self.age("edit.json", 60)
        self.refused("chưa có nguồn")

    def test_flashing_draft_refused(self):
        video(self.draft, 2, blinking(5).replace("108x192", "1080x1920"))
        self.refused("nháy")

    def test_wrong_picture_or_silent_draft_refused(self):
        video(self.draft, 2, "color=gray:s=1080x1080:r=30")
        self.refused("1080×1920")
        video(self.draft, 2, sound=False)
        self.refused("tiếng")

    def test_second_export_keeps_first(self):
        self.export()
        first = self.final.read_bytes()
        video(self.draft, 1)
        self.export()
        self.assertEqual([p.read_bytes() for p in (self.episode / "build/history").iterdir()], [first])
        self.assertEqual(len((self.episode / "release.jsonl").read_text(encoding="utf-8").splitlines()), 2)

    def test_check_uses_setting_just_saved(self):
        self.assertEqual(self.look()["problems"], [])
        values.set_values(self.root, "footage-edit", {"lint.min_segment_sec": {"value": 2.0, "level": "block"}}, values.sha(self.root, "footage-edit"))
        self.assertTrue(any("phải sửa" in p for p in self.look()["problems"]))

    def test_explainer(self):
        (self.episode / "edit.json").unlink()
        self.put("episode.json", {"id": ID, "topic": "Tập thử"})
        self.put("source/scenes.json", {"scenes": [
            {"id": "S01", "voice_text": "Nên siêu âm.", "claim_ids": ["C01"]}, {"id": "S02", "voice_text": "Cảm ơn.", "claim_ids": []}]})
        self.put("voice/segments/timeline.json", {"scenes": [{"sceneId": "S01"}, {"sceneId": "S02"}]})
        for name in ("S01-mo", "S02-ket"):
            scene = self.episode / "review/kit-v01-trials" / name / "index.html"
            scene.parent.mkdir(parents=True)
            scene.write_text("<!doctype html><title>x</title>", encoding="utf-8")
        for path in self.episode.rglob("*"):
            if path.is_file() and path != self.draft:
                os.utime(path, (self.draft.stat().st_mtime - 60,) * 2)
        seen = self.look()
        self.assertEqual([s["said"] for s in seen["sentences"]], ["Nên siêu âm."])
        self.assertEqual([s["said"] for s in seen["unsourced"]], ["Cảm ơn."])
        self.assertNotIn("sửa sau khi dựng", " ".join(seen["problems"]))
        self.put("output/render-draft.mp4", "x")  # the picture came from an older render than the mastered draft
        os.utime(self.episode / "output/render-draft.mp4", (self.draft.stat().st_mtime - 90,) * 2)
        self.assertIn("sửa sau khi dựng", " ".join(self.look()["problems"]))
        (self.episode / "output/render-draft.mp4").unlink()
        self.age("review/kit-v01-trials/S02-ket/index.html", -300)
        self.assertIn("sửa sau khi dựng", " ".join(self.look()["problems"]))

    def test_draft_without_its_words_refused(self):
        (self.episode / "edit.json").unlink()
        self.put("episode.json", {"id": ID, "topic": "Tập thử"})
        self.assertIn("Không thấy lời của video", " ".join(self.look()["problems"]))
        self.put("source/scenes.json", {"scenes": [{"id": "S01", "voice_text": " "}]})
        self.assertIn("Không thấy lời của video", " ".join(self.look()["problems"]))
        self.put("source/scenes.json", {"scenes": [{"id": "S01", "voice_text": "Cảm ơn."}]})
        self.assertNotIn("Không thấy lời của video", " ".join(self.look()["problems"]))

    def test_list_steps(self):
        def step():
            return next(v for v in videos.list_videos(self.root) if v["id"] == ID)
        self.assertEqual((step()["title"], step()["step"], step()["backed_up"]), ("Tập thử", "Chờ bạn xem bản nháp", False))
        self.export()
        self.assertEqual(step()["step"], "Đã xuất")
        backup.backup(self.root, ID)
        self.assertTrue(step()["backed_up"])
        shutil.rmtree(self.final.parent)
        for heading, name in (("", "Đang viết kịch bản"), ("## G1 · duyệt · 2026-12-01\n", "Đang làm hình mẫu"), ("## G2 · duyệt · 2026-12-02\n", "Đang dựng")):
            (self.episode / "decisions.md").write_text(heading, encoding="utf-8")
            self.assertEqual(step()["step"], name)
        (self.episode / "episode.json").write_text("{", encoding="utf-8")
        self.assertEqual(step()["title"], "tap thu")

    def test_unknown_video_refused(self):
        for name in ("khong-co", "../tools", "", "C:"):
            with self.assertRaises(StoreError):
                videos.review(self.root, name)

    def test_backup(self):
        self.export()
        work = ("voice/segments/timeline.json", "review/kit-v01-trials/S01-mo/index.html", "review/illustrations/H1.png", "AGENTS.md")
        for name in work:
            self.put(name, "x")
        self.put("build/props.json", "x")
        place = backup.backup(self.root, ID)
        self.assertEqual(place, self.dir / "chung" / "Người Làm" / ID)
        self.assertEqual((place / "output/final.mp4").read_bytes(), self.final.read_bytes())
        self.assertTrue((place / "source/claims.csv").is_file())
        self.assertEqual([name for name in work if not (place / name).is_file()], [])  # what a rebuild needs
        self.assertFalse((place / "output/draft-g4.mp4").exists())
        self.assertFalse((place / "build").exists())
        self.put("edit.json", {"moi": 1})
        backup.backup(self.root, ID)
        self.assertEqual((place / "edit.json").read_bytes(), (self.episode / "edit.json").read_bytes())

    def test_backup_without_folder_asks(self):
        self.machine(user="Người Làm")
        with self.assertRaisesRegex(StoreError, "Chọn thư mục"):
            backup.backup(self.root, ID)
        self.machine(user="Người Làm", backup_dir=str(self.dir / "o-da-rut"))
        with self.assertRaisesRegex(StoreError, "Không thấy thư mục"):
            backup.backup(self.root, ID)


class GuardTest(unittest.TestCase):
    def test_guard(self):
        blocked = [
            ("Bash", {"command": "cp output/draft-g4.mp4 output/final.mp4"}),
            ("PowerShell", {"command": "python -B -c \"from desk.export import release\""}),
            ("Bash", {"command": "echo {} >> episodes/a/release.jsonl"}),
            ("Bash", {"command": "cat local/machine.json"}),
            ("Read", {"file_path": r"D:\V\local\page.json"}),
            ("Bash", {"command": "curl http://127.0.0.1:8770/api/export"}),
            ("mcp__Claude_Browser__navigate", {"url": "http://localhost:8771/?k=1"}),
            ("Edit", {"file_path": r"C:\x\brand\rules\privacy.md"}),
            ("Write", {"file_path": "D:/V/desk/export/release.py", "content": ""}),
            ("Edit", {"file_path": r"D:\V\core\rules\medical-release.md"}),
            ("Write", {"file_path": r"D:\V\.claude\settings.json", "content": "{}"}),
            ("Bash", {"command": "sed -i s/3/9/ tools/lint_edit.py"}),
            ("Bash", {"command": "echo x > ./videocreator_harness/profile.py"}),
        ]
        allowed = [
            ("Bash", {"command": "python -B -m tools.render_edit --episode a"}),
            ("Bash", {"command": "python tools/x.py > episodes/a/build/tmp/log.txt"}),
            ("Bash", {"command": "ls C:/Users/a/AppData/Local/Temp"}),
            ("Bash", {"command": "python -B -m desk.settings.values set captions.size 60"}),
            ("Edit", {"file_path": r"D:\V\episodes\a\decisions.md", "new_string": "xem output/final.mp4 và tools/"}),
            ("Read", {"file_path": r"D:\V\tools\edit.py"}),
            ("Write", {"file_path": r"D:\V\episodes\a\source\claims.csv", "content": "x"}),
        ]
        for name, given in blocked:
            self.assertTrue(decide(name, given), (name, given))
        for name, given in allowed:
            self.assertIsNone(decide(name, given), (name, given))

    def test_hook_answers_on_stdin(self):
        def hook(text):
            return subprocess.run(["python", "-B", "-m", "desk.export.guard"], cwd=ROOT, input=text.encode(), capture_output=True).stdout
        self.assertIn(b'"deny"', hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm output/final.mp4"}})))
        self.assertEqual(hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})), b"")
        self.assertIn(b'"deny"', hook("không phải json"))


if __name__ == "__main__":
    unittest.main()

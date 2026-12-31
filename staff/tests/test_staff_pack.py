"""The package handed to staff: only listed files, nothing private, ready to run."""

import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from desk.common import store
from staff.build import pack
from tools import run_tests

ROOT = Path(__file__).resolve().parents[2]
READY = (ROOT / "brand/fonts/barlow/Barlow-Bold.ttf").is_file() and (ROOT / "desk/library/previews").is_dir()


def files(folder):
    return {p.relative_to(folder).as_posix(): p for p in Path(folder).rglob("*") if p.is_file()}


@unittest.skipUnless(READY, "fonts and preview clips are not in git")
class PackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.addClassCleanup(temp.cleanup)
        cls.temp = Path(temp.name)
        cls.zip = pack.build(cls.temp / "Gói thử của tôi", "1.0.0")
        with zipfile.ZipFile(cls.zip) as archive:
            archive.extractall(cls.temp / "Giải nén ở đây")
        cls.root = next((cls.temp / "Giải nén ở đây").iterdir())
        cls.files = files(cls.root)

    def run_in(self, *command):
        done = subprocess.run([sys.executable, "-B", *command], cwd=self.root, capture_output=True, encoding="utf-8",
                              env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": "", "VIDEO_SETTINGS_ROOT": ""})
        self.assertEqual(done.returncode, 0, done.stderr[-2000:] + done.stdout[-2000:])
        return done.stdout

    def fake(self, name):
        """A copy of the project to spoil."""
        root = self.temp / name
        pack.copy(ROOT, root)
        return root

    def refused(self, root, message):
        out = self.temp / "không ra gì"
        with self.assertRaisesRegex(ValueError, message):
            pack.build(out, "1.0.0", root=root)
        self.assertEqual(files(out) if out.exists() else {}, {})

    def test_nothing_of_the_owner_is_inside(self):
        for name in self.files:
            self.assertNotRegex(name, r"^(episodes|staff|local|build|tests|desk/tests|harness/episodes|brand/refs|core/archive|docs/superpowers)/"
                                      r"|node_modules|\.venv|__pycache__|/public/|genbridge|higgsfield|CHANGELOG|^README|src/demo/.*(Demo|wav)")

    def test_manifest_lists_every_file(self):
        manifest = json.loads(self.files["manifest.json"].read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "1.0.0")
        self.assertEqual(manifest["files"], {name: hashlib.sha256(path.read_bytes()).hexdigest()
                                             for name, path in self.files.items() if name != "manifest.json"})

    def test_the_listening_part_is_pinned_whole(self):
        """faster-whisper 1.2.1 stops with av 19: a part left to pip breaks every new computer on some later day."""
        lines = self.files["install/requirements-voice.txt"].read_text(encoding="utf-8").split()
        self.assertIn("av==15.1.0", lines)
        self.assertGreater(len(lines), 40)
        self.assertEqual([line for line in lines if "==" not in line or "+" in line], [])

    def test_template_is_the_editable_files(self):
        first = {name.removeprefix("template/"): path.read_bytes() for name, path in self.files.items() if name.startswith("template/")}
        now = {name: path.read_bytes() for name, path in self.files.items() if store.WRITABLE.fullmatch(name) and not name.startswith(".")}
        self.assertEqual(first.keys(), now.keys())
        self.assertEqual(first, now)
        self.assertIn("brand/settings.json", first)

    def test_settings_and_font(self):
        values = json.loads(self.files["brand/settings.json"].read_text(encoding="utf-8"))
        self.assertEqual((values["caption"]["font"], values["work"]["stops"]), ("barlow", pack.STOPS))
        self.assertFalse([name for name in self.files if "bebas" in name.lower()])
        self.assertNotIn("bebas", self.files["brand/fonts/fonts.json"].read_text(encoding="utf-8").lower())
        for font in json.loads(self.files["brand/fonts/fonts.json"].read_text(encoding="utf-8")):
            self.assertIn(font["file"], self.files)
        css = self.files["brand/components/edopi-tokens.css"].read_text(encoding="utf-8")
        self.assertRegex(css, r'--caption-font: "Barlow"')
        rules = json.loads(self.files["core/profiles/footage-edit/rules.json"].read_text(encoding="utf-8"))
        self.assertEqual(rules["levels"]["CLAIM_PENDING"], "off")

    def test_only_sounds_free_to_copy(self):
        rows = list(csv.DictReader(self.files["brand/assets/sfx/sfx.csv"].read_text(encoding="utf-8-sig").splitlines()))
        self.assertTrue(rows)
        self.assertFalse([row["file"] for row in rows if "content" in row["license"].lower() or "mixkit" in row["license"].lower()])
        shipped = {Path(name).name for name in self.files if name.startswith("brand/assets/sfx/") and name.endswith(".wav")}
        self.assertEqual(shipped, {row["file"] for row in rows})
        sound = json.loads(self.files["brand/settings.json"].read_text(encoding="utf-8"))["effects"]["sound"]
        self.assertEqual({s for s in sound.values() if s and s != "accent"} - {Path(name).stem for name in shipped}, set())

    def test_every_command_and_module_named_is_inside(self):
        missing = set()
        for name, path in self.files.items():
            if path.suffix == ".py":
                wanted = {f.relative_to(ROOT).as_posix() for f in run_tests.links(ROOT / name)} if (ROOT / name).is_file() else set()
            elif path.suffix == ".md" and not name.startswith("template/"):
                wanted = {f"tools/{tool}" for tool in re.findall(r"\btools[./](\w+)\b", path.read_text(encoding="utf-8"))}
                wanted = {w + ("/__init__.py" if (ROOT / w).is_dir() else ".py") for w in wanted}
            else:
                continue
            missing |= {f"{name} → {w}" for w in wanted if w not in self.files}
        self.assertEqual(sorted(missing), [])

    def test_a_captioned_frame_renders_without_bebas(self):
        shown = self.run_in("-c", "import sys\nfrom playwright.sync_api import sync_playwright\nfrom tools import frame_kit, machine\n"
                            "html = '<html><head><style>' + frame_kit.CSS + '</style></head><body><div class=cap>Ngực đều hai bên</div></body></html>'\n"
                            "open('khung.html', 'w', encoding='utf-8').write(html)\n"
                            "with sync_playwright() as p:\n"
                            "    b = p.chromium.launch(executable_path=machine.load()['chrome']); page = b.new_page()\n"
                            "    page.goto(__import__('pathlib').Path('khung.html').resolve().as_uri()); page.evaluate('document.fonts.ready.then(() => 0)')\n"
                            "    print(page.evaluate('[...document.fonts].map(f => f.family + \" \" + f.status).join()')); b.close()")
        self.assertIn("Bebas loaded", shown)

    def test_the_parts_start_in_the_package(self):
        self.assertIn("barlow", self.run_in("-m", "desk.settings.values", "list", "caption.font"))
        self.run_in("-m", "tools.sync_skills", "--check")
        self.assertRegex(self.run_in("-m", "harness.context"), "Chưa có video nào\\.[\\s\\S]*work\\.score_min")

    def test_an_episode_name_in_a_comment_stops_the_build(self):
        root = self.fake("có tên tập")
        (root / "episodes" / "seo-xau-khong-duoc-lo").mkdir(parents=True)
        path = root / "tools" / "lint_edit.py"
        path.write_text(path.read_text(encoding="utf-8") + "# xem seo-xau-khong-duoc-lo\n", encoding="utf-8")
        line = len(path.read_text(encoding="utf-8").splitlines())
        self.refused(root, rf"tools/lint_edit\.py:{line}: .*seo-xau-khong-duoc-lo")

    def test_a_stray_picture_stops_the_build(self):
        folder = self.temp / "lạc"
        (folder / "brand" / "rules").mkdir(parents=True)
        (folder / "brand" / "rules" / "mat.PNG").write_bytes(b"x")
        (folder / "brand" / "assets").mkdir()
        (folder / "brand" / "assets" / "ok.png").write_bytes(b"x")
        (folder / "a.py").write_text('x = r"D:\\Khach\\a.mp4"\n', encoding="utf-8")
        (folder / "b.md").write_text("1\nBenh-Vien-Thu\n", encoding="utf-8")
        found = pack.leaks(folder, ["benh-vien-thu"])
        self.assertEqual([line.split(": ")[0] for line in found], ["a.py:1", "b.md:2", "brand/rules/mat.PNG"])

    def test_a_changed_sentence_stops_the_build(self):
        root = self.fake("đổi câu")
        row = json.loads((pack.TEXT / "replace.json").read_text(encoding="utf-8"))[0]
        path = root / row["file"]
        path.write_text(path.read_text(encoding="utf-8").replace(row["old"], "đã đổi"), encoding="utf-8")
        self.refused(root, "0 lần")

    def test_bebas_only_when_asked(self):
        with zipfile.ZipFile(pack.build(self.temp / "có Bebas", "1.0.1", bebas=True)) as archive:
            names = [n for n in archive.namelist() if "bebas" in n.lower()]
            settings = json.loads(archive.read(next(n for n in archive.namelist() if n.endswith("/brand/settings.json") and "template" not in n)))
        self.assertEqual([Path(n).name for n in names], ["BebasNeuePro-Bold.otf"])
        self.assertEqual(settings["caption"]["font"], "bebas")

    def test_a_strange_version_is_refused(self):
        with self.assertRaisesRegex(ValueError, "1.0.0"):
            pack.build(self.temp / "x", "../1")


if __name__ == "__main__":
    unittest.main()

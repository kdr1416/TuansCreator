import hashlib
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from staff.install import update

ROOT = Path(__file__).resolve().parents[2]
NEW = {"desk/__main__.py": "trang 2", "tools/edit.py": "sửa 2", "tools/moi.py": "mới", "AGENTS.md": "chỉ dẫn 2",
       "brand/rules/captions.md": "phụ đề 2", "core/skills/video-voice/SKILL.md": "giọng 2",
       ".claude/skills/video-voice/SKILL.md": "giọng 2", "brand/assets/sfx/sfx.csv": "bảng 2",
       "brand/settings.json": '{"sfx": {"max_gap": 4, "moi": 7}, "phan_moi": {"a": 1}, "caption": {"size": 62}}',
       "template/brand/rules/captions.md": "phụ đề 2"}
OLD = {"desk/__main__.py": "trang 1", "tools/edit.py": "sửa 1", "tools/cu.py": "cũ", "AGENTS.md": "chỉ dẫn 1",
       "brand/rules/captions.md": "phụ đề 1", "core/skills/video-voice/SKILL.md": "giọng 1",
       ".claude/skills/video-voice/SKILL.md": "giọng 1", "brand/assets/sfx/sfx.csv": "bảng 1",
       "brand/settings.json": '{"sfx": {"max_gap": 4}, "caption": {"size": 62}}', "template/brand/rules/captions.md": "phụ đề 1"}
MINE = {"brand/rules/captions.md": "của tôi", "brand/rules/rieng.md": "luật riêng", "brand/assets/sfx/sfx.csv": "bảng của tôi",
        "brand/assets/sfx/cua-toi.wav": "tiếng", "core/skills/video-voice/SKILL.md": "giọng tôi",
        ".claude/skills/video-voice/SKILL.md": "giọng tôi", "episodes/tai-kham/edit.json": "video",
        "episodes/tai-kham/output/final.mp4": "phim", "local/machine.json": "{}", "node_modules/p5/p5.js": "tải về"}


def lay(folder: Path, files: dict, version: str | None = None) -> Path:
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
    if version:
        shas = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in files.items()}
        (folder / "manifest.json").write_text(json.dumps({"version": version, "files": shas}), encoding="utf-8")
    return folder


def files(folder: Path, without=("backup",)) -> dict:
    return {name: path.read_bytes() for path in folder.rglob("*") if path.is_file() and (name := path.relative_to(folder).as_posix()).split("/")[0] not in without}


class UpdateTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.package = lay(Path(temp.name) / "Gói mới", NEW, "1.1.0")
        self.root = lay(Path(temp.name) / "Nguyễn Văn A" / "Video của tôi", OLD, "1.0.0")
        lay(self.root, MINE)
        (self.root / "brand/settings.json").write_text('{"sfx": {"max_gap": 2}, "caption": {"size": 70}, "rieng": 1}', encoding="utf-8")
        self.before = files(self.root)

    def read(self, name):
        return (self.root / name).read_text(encoding="utf-8")

    def broken_at(self, count):
        """The disk refuses the file number count, and works again afterwards."""
        real, calls = update.store._put, []

        def put(file, data):
            if not file.is_relative_to(self.root / "backup"):
                calls.append(file)
                if len(calls) == count:
                    raise OSError("đĩa đầy")
            real(file, data)
        return mock.patch.object(update.store, "_put", put)

    def test_first_install_takes_everything(self):
        root = self.root.parent / "Máy mới"
        found = update.apply(self.package, root)
        self.assertEqual(files(root), files(self.package))
        self.assertEqual((found["kept"], found["backup"]), ([], None))

    def test_the_persons_files_stay_byte_for_byte(self):
        found = update.apply(self.package, self.root)
        after = files(self.root)
        for name in [*MINE, "template/brand/rules/captions.md"]:
            self.assertEqual(after[name], self.before[name], name)
        self.assertIn("brand/rules/captions.md", found["kept"])

    def test_new_code_comes_in_and_dropped_code_goes(self):
        found = update.apply(self.package, self.root)
        for name in ("desk/__main__.py", "tools/edit.py", "tools/moi.py", "AGENTS.md"):
            self.assertEqual(self.read(name), NEW[name])
        self.assertFalse((self.root / "tools/cu.py").exists())
        self.assertEqual(json.loads(self.read("manifest.json"))["version"], "1.1.0")
        self.assertEqual(self.read("template-moi/brand/rules/captions.md"), "phụ đề 2")
        self.assertIn("tools/edit.py", found["replaced"])
        backup = Path(found["backup"])
        self.assertEqual((backup.parent, backup.name), (self.root / "backup", "1.0.0"))
        self.assertEqual((backup / "tools/cu.py").read_text(encoding="utf-8"), "cũ")

    def test_settings_keep_their_numbers_and_gain_the_new_ones(self):
        update.apply(self.package, self.root)
        self.assertEqual(json.loads(self.read("brand/settings.json")),
                         {"sfx": {"max_gap": 2, "moi": 7}, "caption": {"size": 70}, "rieng": 1, "phan_moi": {"a": 1}})

    def test_settings_with_nothing_new_are_not_rewritten(self):
        lay(self.package, {**NEW, "brand/settings.json": '{"sfx": {"max_gap": 4}}'}, "1.1.0")
        update.apply(self.package, self.root)
        self.assertEqual(files(self.root)["brand/settings.json"], self.before["brand/settings.json"])

    def test_a_failure_on_any_file_puts_everything_back(self):
        for count in range(1, 9):
            with self.subTest(count=count), self.broken_at(count), self.assertRaises(OSError):
                update.apply(self.package, self.root)
            self.assertEqual(files(self.root), self.before)

    def test_an_edited_code_file_is_kept_in_the_backup(self):
        (self.root / "tools/edit.py").write_text("tôi sửa", encoding="utf-8")
        found = update.apply(self.package, self.root)
        self.assertEqual((Path(found["backup"]) / "tools/edit.py").read_text(encoding="utf-8"), "tôi sửa")

    def test_power_cut_then_run_again(self):
        real = update._undo
        with self.broken_at(3), mock.patch.object(update, "_undo", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            update.apply(self.package, self.root)
        self.assertNotEqual(files(self.root), self.before)
        self.assertIs(update._undo, real)
        update.apply(self.package, self.root)
        self.assertEqual(self.read("tools/edit.py"), "sửa 2")
        update.rollback(self.root)
        self.assertEqual(files(self.root), self.before)

    def test_rollback_to_the_version_before(self):
        update.apply(self.package, self.root)
        update.rollback(self.root)
        self.assertEqual(files(self.root), self.before)
        with self.assertRaises(update.StoreError):
            update.rollback(self.root)

    def test_rollback_keeps_what_was_changed_since(self):
        update.apply(self.package, self.root)
        settings = json.loads(self.read("brand/settings.json"))
        settings["caption"]["size"] = 90
        (self.root / "brand/settings.json").write_text(json.dumps(settings), encoding="utf-8")
        (self.root / "brand/rules/captions.md").write_text("sửa sau", encoding="utf-8")
        update.rollback(self.root)
        self.assertEqual(json.loads(self.read("brand/settings.json"))["caption"]["size"], 90)
        self.assertEqual(self.read("brand/rules/captions.md"), "sửa sau")

    def test_same_version_again_keeps_both_backups(self):
        update.apply(self.package, self.root)
        first = files(self.root / "backup")
        update.apply(self.package, self.root)
        self.assertEqual(first, {name: data for name, data in files(self.root / "backup").items() if name in first})
        self.assertEqual(self.read("tools/edit.py"), "sửa 2")

    def test_same_version_over_a_first_install_does_nothing(self):
        fresh = lay(self.root.parent / "moi", {})
        update.apply(self.package, fresh)
        before = files(fresh)
        self.assertEqual(update.apply(self.package, fresh)["replaced"], [])
        self.assertEqual(files(fresh), before)

    def test_damaged_package_refused_before_anything_changes(self):
        (self.package / "tools/edit.py").write_text("tải dở", encoding="utf-8")
        with self.assertRaisesRegex(update.StoreError, "[Tt]ải lại"):
            update.apply(self.package, self.root)
        self.assertEqual(files(self.root), self.before)
        self.assertFalse((self.root / "backup").exists())


EXPLAINER, FOOTAGE = "core/profiles/explainer/rules.json", "core/profiles/footage-edit/rules.json"
PUNCHY = "core/profiles/footage-edit/styles/footage-edit-punchy.json"
BORROWED = {"sfx_min_gap_sec": 0.8, "cut_tail_breath_sec": 0.15, "cut_tail_max_sec": 0.2, "min_segment_sec": 1}
OLD_KINDS = {"brand/settings.json": {"caption": {"size": 62, "gap": 3}}, EXPLAINER: {"profile": "explainer", "lint_scene": {"disabled": []}},
             FOOTAGE: {"profile": "footage-edit", "lint_edit": {**BORROWED, "zoom_max": 1.5}},
             PUNCHY: {"style": "footage-edit-punchy", "extends": "footage-edit", "effects": ["mono", "shake"]}}
SYSTEM = {"name": "Video giải thích", "about": "Cảnh vẽ", "engine": "html", "uses": ["explainer", "work"]}
NEW_KINDS = {"brand/settings.json": {"caption": {"size": 62, "gap": 3}, "explainer": {"lead_sec": 0.2}},
             EXPLAINER: {"profile": "explainer", **SYSTEM, "settings": {"caption": {"size": 78}}, "lint_edit": BORROWED,
                         "lint_scene": {"disabled": []}, "levels": {}, "effects": ["punch", "flash"]},
             FOOTAGE: {"profile": "footage-edit", "name": "Footage cơ bản", "settings": {}, "lint_edit": {**BORROWED, "zoom_max": 1.5}},
             PUNCHY: {"style": "footage-edit-punchy", "extends": "footage-edit", "name": "Footage nhịp nhanh",
                      "settings": {"caption": {"size": 80, "gap": 2}}, "effects": ["mono", "shake", "warp"]}}


class KindsBase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        text = lambda data: {name: json.dumps(value, ensure_ascii=False) for name, value in data.items()}
        self.root = lay(Path(temp.name) / "may", {**text(OLD_KINDS), **{f"template/{name}": value for name, value in text(OLD_KINDS).items()}}, "1.0.1")
        self.package = lay(Path(temp.name) / "goi", {**text(NEW_KINDS), **{f"template/{name}": value for name, value in text(NEW_KINDS).items()}}, "1.1.0")

    def data(self, name):
        return json.loads((self.root / name).read_text(encoding="utf-8"))

    def tune(self, name, *keys, value):
        data = part = self.data(name)
        for key in keys[:-1]:
            part = part.setdefault(key, {})
        part[keys[-1]] = value
        (self.root / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class KindsTest(KindsBase):
    """An update from the version that had no numbers per kind of video, and the ones after it."""

    def test_first_update_keeps_the_borrowed_thresholds(self):
        self.tune(FOOTAGE, "lint_edit", "sfx_min_gap_sec", value=2)
        update.apply(self.package, self.root)
        self.assertEqual(self.data(EXPLAINER)["lint_edit"], {**BORROWED, "sfx_min_gap_sec": 2})
        self.assertEqual(self.data(FOOTAGE)["lint_edit"]["sfx_min_gap_sec"], 2)

    def test_second_update_leaves_the_explainers_own(self):
        update.apply(self.package, self.root)
        self.tune(EXPLAINER, "lint_edit", "sfx_min_gap_sec", value=1.2)
        self.tune(FOOTAGE, "lint_edit", "sfx_min_gap_sec", value=2)
        update.apply(self.package, self.root)
        self.assertEqual(self.data(EXPLAINER)["lint_edit"]["sfx_min_gap_sec"], 1.2)

    def test_new_difference_never_covers_a_tuned_number(self):
        self.tune("brand/settings.json", "caption", "size", value=70)
        update.apply(self.package, self.root)
        self.assertNotIn("caption", self.data(EXPLAINER)["settings"])
        self.assertEqual(self.data(PUNCHY)["settings"], {"caption": {"gap": 2}})

    def test_new_difference_never_covers_a_number_tuned_for_the_kind_it_extends(self):
        update.apply(self.package, self.root)
        self.tune(PUNCHY, "settings", value={})
        self.tune(FOOTAGE, "settings", "caption", "size", value=66)
        update.apply(self.package, self.root)
        self.assertEqual(self.data(PUNCHY)["settings"], {"caption": {"gap": 2}})

    def test_new_difference_comes_when_untouched(self):
        update.apply(self.package, self.root)
        self.assertEqual(self.data(EXPLAINER)["settings"], {"caption": {"size": 78}})

    def test_new_difference_comes_over_a_number_an_earlier_update_brought(self):
        update.apply(self.package, self.root)
        newer = json.loads((self.package / EXPLAINER).read_text(encoding="utf-8"))
        newer["settings"]["explainer"] = {"lead_sec": 0.4}
        update.apply(lay(self.package, {EXPLAINER: json.dumps(newer, ensure_ascii=False)}, "1.2.0"), self.root)
        self.assertEqual(self.data(EXPLAINER)["settings"]["explainer"], {"lead_sec": 0.4})

    def test_without_a_template_every_number_counts_as_tuned(self):
        (self.root / "template/brand/settings.json").unlink()
        update.apply(self.package, self.root)
        self.assertEqual(self.data(PUNCHY)["settings"], {})

    def test_field_card_is_the_programs(self):  # generated from the code: an old one would name wrong fields
        card = "docs/edit-fields.md"
        lay(self.root, {card: "bảng 1"}), lay(self.package, {**{path: data.decode() for path, data in files(self.package).items() if path != "manifest.json"}, card: "bảng 2"}, "1.1.0")
        update.apply(self.package, self.root)
        self.assertEqual((self.root / card).read_text(encoding="utf-8"), "bảng 2")

    def test_names_come_from_the_new_version(self):
        self.tune(EXPLAINER, "name", value="Tên cũ")
        self.tune(EXPLAINER, "uses", value=["explainer"])
        update.apply(self.package, self.root)
        self.assertEqual({key: self.data(EXPLAINER)[key] for key in SYSTEM}, SYSTEM)
        self.assertEqual(self.data(PUNCHY)["name"], "Footage nhịp nhanh")

    def test_a_style_of_their_own_is_left_alone(self):
        own = lay(self.root, {"core/profiles/footage-edit/styles/cua-toi.json": '{"extends": "footage-edit", "name": "Của tôi"}'}) / "core/profiles/footage-edit/styles/cua-toi.json"
        before = own.read_bytes()
        update.apply(self.package, self.root)
        self.assertEqual(own.read_bytes(), before)

    def test_turned_off_effects_stay_off(self):
        self.tune(PUNCHY, "effects", value=["mono"])
        update.apply(self.package, self.root)
        self.tune(EXPLAINER, "effects", value=["punch"])
        update.apply(self.package, self.root)
        self.assertEqual((self.data(PUNCHY)["effects"], self.data(EXPLAINER)["effects"]), (["mono"], ["punch"]))

    def test_rollback_from_the_new_mold(self):
        before = files(self.root)
        update.apply(self.package, self.root)
        self.tune("brand/settings.json", "caption", "size", value=90)
        self.tune(EXPLAINER, "settings", "caption", "size", value=44)
        update.rollback(self.root)
        self.assertEqual(self.data("brand/settings.json"), {"caption": {"size": 90, "gap": 3}})
        self.assertEqual({name: self.data(name) for name in (EXPLAINER, FOOTAGE, PUNCHY)}, {name: OLD_KINDS[name] for name in (EXPLAINER, FOOTAGE, PUNCHY)})
        self.assertEqual({name: data for name, data in files(self.root).items() if "rules.json" in name and "template" in name},
                         {name: data for name, data in before.items() if "rules.json" in name and "template" in name})


class KindsRollbackTest(KindsBase):
    """Back from a version to the one before it, both with numbers per kind."""

    PROGRAM = "videocreator_harness/profile.py"

    def setUp(self):
        super().setUp()
        lay(self.package, {self.PROGRAM: 'RULES = "ZOOM_LIMIT SFX_GAP" # mono shake warp punch flash'})
        names = {path: data.decode() for path, data in files(self.package).items() if path != "manifest.json"}
        update.apply(lay(self.package, names, "1.1.0"), self.root)
        self.tune(PUNCHY, "settings", "caption", "gap", value=9)
        newer = json.loads(names[PUNCHY])
        newer |= {"about": "Mới", "effects": ["mono", "shake", "warp", "tia"]}
        newer["settings"]["caption"]["size"] = 81
        self.newer = lay(self.package, {**names, PUNCHY: json.dumps(newer, ensure_ascii=False), self.PROGRAM: "ZOOM_LIMIT SFX_GAP NEW_RULE mono shake warp tia punch flash",
                                        FOOTAGE: names[FOOTAGE].replace("Footage cơ bản", "Footage thường"),
                                        "brand/settings.json": '{"caption": {"size": 62, "gap": 3, "glow": 1}, "explainer": {"lead_sec": 0.2, "tail": 1}}'}, "1.2.0")

    def test_numbers_tuned_since_stay(self):
        before = self.data(PUNCHY)
        update.apply(self.newer, self.root)
        self.assertNotEqual(self.data(PUNCHY), before)
        self.tune(PUNCHY, "settings", "caption", "size", value=300)
        self.tune(PUNCHY, "lint_edit", value={"sfx_min_gap_sec": 1.5, "sfx_kind_max": {"kick": 2}})
        self.tune(PUNCHY, "levels", value={"ZOOM_LIMIT": "off"})
        self.tune(FOOTAGE, "settings", "explainer", value={"lead_sec": 0.5, "tail": 2})
        update.rollback(self.root)
        self.assertEqual(self.data(PUNCHY), {**before, "settings": {"caption": {"size": 300, "gap": 9}},
                                             "lint_edit": {"sfx_min_gap_sec": 1.5, "sfx_kind_max": {"kick": 2}}, "levels": {"ZOOM_LIMIT": "off"}})
        self.assertEqual((self.data(FOOTAGE)["settings"], self.data(FOOTAGE)["name"]), ({"explainer": {"lead_sec": 0.5}}, "Footage cơ bản"))

    def test_what_the_program_before_does_not_know_goes(self):  # it would refuse the whole file
        update.apply(self.newer, self.root)
        self.tune(PUNCHY, "settings", value={"caption": {"glow": 2, "gap": 7}, "moi": {"a": 1}})
        self.tune(PUNCHY, "levels", value={"NEW_RULE": "off", "SFX_GAP": "off"})
        update.rollback(self.root)
        found = self.data(PUNCHY)
        self.assertEqual((found["settings"], found["levels"]), ({"caption": {"gap": 7}}, {"SFX_GAP": "off"}))

    def test_no_sound_is_a_choice_that_stays(self):
        update.apply(self.newer, self.root)
        self.tune(PUNCHY, "settings", "caption", "size", value=None)
        update.rollback(self.root)
        self.assertEqual(self.data(PUNCHY)["settings"], {"caption": {"size": None, "gap": 9}})

    def test_a_number_given_back_since_stays_given_back(self):
        update.apply(self.newer, self.root)
        self.tune(PUNCHY, "settings", value={})
        update.rollback(self.root)
        self.assertEqual(self.data(PUNCHY)["settings"], {})


class InstallerTest(unittest.TestCase):
    """What a wrong save would break: Windows reads both files by their first bytes and line ends."""

    def test_files_windows_can_read(self):
        self.assertTrue((ROOT / "staff/install/install.ps1").read_bytes().startswith(b"\xef\xbb\xbf"))
        for name in ("Cai-dat.cmd", "Mo-trang.cmd"):
            with self.subTest(name):
                start = (ROOT / "staff/install" / name).read_bytes()
                self.assertTrue(start.startswith(b"@echo off\r\nchcp 65001"))
                self.assertEqual(start.count(b"\n"), start.count(b"\r\n"))

    def test_script_parses(self):
        code = "$e=$null; [void][Management.Automation.Language.Parser]::ParseFile($env:FILE,[ref]$null,[ref]$e); $e | % { $_.ToString() }"
        done = subprocess.run(["powershell", "-NoProfile", "-Command", code], capture_output=True, text=True,
                                     env={**os.environ, "FILE": str(ROOT / "staff/install/install.ps1")})
        self.assertEqual((done.returncode, done.stdout.strip()), (0, ""))

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_icon_opens_a_folder_with_vietnamese_marks(self):
        code = """$ErrorActionPreference = 'Stop'; [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false); $Folder = $env:HOME_
$tree = [Management.Automation.Language.Parser]::ParseFile($env:FILE, [ref]$null, [ref]$null)
$tree.FindAll({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Make-Icon' }, $true) | % { . ([scriptblock]::Create($_.Extent.Text)) }
1..2 | % { Make-Icon $env:DESK }
Get-ChildItem -LiteralPath $env:DESK | % { $link = (New-Object -ComObject Shell.Application).NameSpace($env:DESK).ParseName($_.Name).GetLink; "$($_.Name)|$($link.Path)|$($link.WorkingDirectory)" }"""
        with tempfile.TemporaryDirectory() as made:
            folder, desk = Path(made).resolve() / "Nguyễn Thị Ạ", Path(made).resolve() / "Màn hình"
            lay(folder, {"Mo-trang.cmd": ""})
            desk.mkdir()
            done = subprocess.run(["powershell", "-NoProfile", "-Command", code], capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  env={**os.environ, "FILE": str(ROOT / "staff/install/install.ps1"), "HOME_": str(folder), "DESK": str(desk)})
            self.assertEqual((done.stdout.strip(), done.returncode), (f"Video của tôi.lnk|{folder}\\Mo-trang.cmd|{folder}", 0), done.stderr)

    def test_guide_fits_a_page(self):
        text = (ROOT / "staff/guide/HUONG-DAN.md").read_text(encoding="utf-8")
        self.assertLess(len(text), 4000)
        self.assertTrue(re.search("Cai-dat", text))


if __name__ == "__main__":
    unittest.main()

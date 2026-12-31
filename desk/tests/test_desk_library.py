"""desk/library: sounds, pictures and effects a person adds or hides."""
import csv
import hashlib
import io
import json
import shutil
import subprocess
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np
import tools.lint_edit as lint_edit_module
from PIL import Image
from test_desk_settings import PUNCHY, ROOT, make_root
from test_lint_edit import LintEditFixture

from desk.common import store
from desk.common.store import StoreError
from desk.library import items
from desk.rules import texts
from tools.build_edit import ACCENT_MOTION, ANNOTATION_SHAPES, BROLL_ENTER, CUT_FX, STYLE_MOTION

SFX, SFX_HIDDEN = "brand/assets/sfx/sfx.csv", "brand/assets/sfx/sfx-an.csv"
STYLE = f"core/profiles/footage-edit/styles/{PUNCHY}.json"
META = {"use": "tiếng gõ cửa", "author": "Người Làm", "license": "Pixabay Content License", "source_url": "https://pixabay.com/x"}


def sound(folder: Path, suffix: str, seconds: float = 0.5) -> bytes:
    """0.4 s of silence, then a loud 440 Hz tone, at 44.1 kHz."""
    tone = np.sin(np.arange(int(44100 * seconds)) * 440 * 2 * np.pi / 44100) * 32767
    samples = np.concatenate([np.zeros(17640), tone]).astype("<i2")
    file = folder / "in.wav"
    with wave.open(str(file), "wb") as out:
        out.setparams((1, 2, 44100, 0, "NONE", ""))
        out.writeframes(samples.tobytes())
    if suffix != ".wav":
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(file), str(folder / f"in{suffix}")], check=True)
    return (folder / f"in{suffix}").read_bytes()


def picture(kind: str = "PNG") -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (32, 48), "#1B8556").save(out, kind)
    return out.getvalue()


class LibraryTest(LintEditFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.root = self.dir / "Video của tôi"
        make_root(self.root)
        shutil.copy(ROOT / SFX, self.root / SFX)

    def rows(self, path=SFX):
        return list(csv.DictReader(io.StringIO((self.root / path).read_text(encoding="utf-8-sig"))))

    def shown(self, kind, style=PUNCHY):
        return {item["id"]: item for item in items.list_library(self.root, style)[kind]}

    def files(self):
        return sorted(p.relative_to(self.root).as_posix() for p in (self.root / "brand" / "assets").rglob("*") if p.is_file())

    def refuse(self, *args, says=""):
        before = self.files()
        with self.assertRaises(StoreError) as caught:
            items.add_item(self.root, *args)
        self.assertIn(says, str(caught.exception))
        self.assertEqual(self.files(), before)

    def test_add_sfx_needs_source_and_rights(self):
        data = sound(self.dir, ".wav")
        for missing in ("use", "author", "license", "source_url"):
            self.refuse("sfx", "Gõ cửa.wav", data, {**META, missing: " "})
        self.refuse("sfx", "Gõ cửa.wav", data, {**META, "source_url": "trên mạng"})
        items.add_item(self.root, "sfx", "Gõ cửa.wav", data, {**META, "license": "tự làm", "source_url": ""})

    def test_added_sfx_is_48k_wav_with_sha(self):
        new = items.add_item(self.root, "sfx", "Gõ cửa.mp3", sound(self.dir, ".mp3"), META)
        self.assertEqual(new, "SFX18")
        row = self.rows()[-1]
        self.assertEqual((row["sfx_id"], row["file"], row["use"], row["source_url"]), ("SFX18", "sfx-go-cua.wav", META["use"], META["source_url"]))
        file = self.root / "brand" / "assets" / "sfx" / row["file"]
        self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), row["sha256"])
        with wave.open(str(file)) as wav:
            self.assertEqual(wav.getframerate(), 48000)
            samples = np.frombuffer(wav.readframes(wav.getnframes()), "<i2").reshape(-1, wav.getnchannels())
        loud = np.abs(samples).max(axis=1)
        self.assertLess(np.argmax(loud > 1000), 48000 * 0.05, "leading silence is cut")
        self.assertLessEqual(loud.max(), 0.9 * 32768)
        self.assertEqual(self.shown("sfx")["SFX18"]["title"], "Gõ cửa")
        store.undo(self.root)
        self.assertNotIn("SFX18", self.shown("sfx"))
        self.assertFalse(file.exists())

    def test_heavy_sound_carries_its_kind_in_the_name(self):
        """The lint counts heavy sounds by file name."""
        for kind in ("thud", "kick", "bass"):
            items.add_item(self.root, "sfx", f"Trống {kind}x", sound(self.dir, ".wav"), {**META, "kind": kind})
            self.assertTrue(lint_edit_module.SFX_KINDS[kind].search(Path(self.rows()[-1]["file"]).stem.removeprefix("sfx-")))
        self.refuse("sfx", "Trống", sound(self.dir, ".wav"), {**META, "kind": "khác"})

    def test_not_audio_refused(self):
        self.refuse("sfx", "a.wav", b"abc", META, says="không phải")
        self.refuse("sfx", "a.wav", b"\0" * (20 * 1024 * 1024 + 1), META, says="20 MB")
        self.refuse("sfx", "a.wav", sound(self.dir, ".wav", 61), META, says="60 giây")
        self.refuse("sfx", "im.wav", sound(self.dir, ".wav", 0), META, says="im lặng")
        self.refuse("images", "a.png", b"abc", META, says="không phải")
        self.refuse("sfx", "...", sound(self.dir, ".wav"), META, says="tên")
        self.refuse("fonts", "a.ttf", b"abc", META)

    def test_same_name_does_not_overwrite(self):
        items.add_item(self.root, "sfx", "Gõ cửa.wav", sound(self.dir, ".wav"), META)
        self.refuse("sfx", "gõ cửa.wav", sound(self.dir, ".wav"), META, says="đã có")
        items.set_hidden(self.root, PUNCHY, "sfx", "SFX18", True)
        self.refuse("sfx", "Gõ cửa.wav", sound(self.dir, ".wav"), META, says="đã có")
        self.assertEqual(items.add_item(self.root, "sfx", "Khác.wav", sound(self.dir, ".wav"), META), "SFX19")

    def test_added_picture(self):
        for kind, ext in (("PNG", "png"), ("JPEG", "jpg"), ("WEBP", "webp")):
            items.add_item(self.root, "images", f"Ảnh {kind}.bin", picture(kind), META)
            row = self.rows("brand/assets/images/images.csv")[-1]
            self.assertEqual(row["file"], f"anh-{kind.lower()}.{ext}")
            self.assertEqual((self.root / "brand" / "assets" / "images" / row["file"]).read_bytes(), picture(kind))
        self.assertEqual(list(self.shown("images")), ["IMG1", "IMG2", "IMG3"])
        header = (self.root / "brand/assets/images/images.csv").read_bytes().splitlines()[0]
        self.assertEqual(header, (ROOT / SFX).read_bytes().splitlines()[0].replace(b"sfx_id", b"image_id"))
        items.set_hidden(self.root, None, "images", "IMG2", True)
        self.assertTrue(self.shown("images")["IMG2"]["hidden"])
        self.assertEqual([r["image_id"] for r in self.rows("brand/assets/images/images.csv")], ["IMG1", "IMG3"])

    def test_hidden_sfx_leaves_csv_and_returns(self):
        before, files = (self.root / SFX).read_bytes(), self.files()
        items.set_hidden(self.root, PUNCHY, "sfx", "SFX15", True)
        self.assertNotIn("SFX15", [r["sfx_id"] for r in self.rows()])
        self.assertEqual([r["sfx_id"] for r in self.rows(SFX_HIDDEN)], ["SFX15"])
        self.assertTrue(self.shown("sfx")["SFX15"]["hidden"])
        items.set_hidden(self.root, PUNCHY, "sfx", "SFX15", False)
        self.assertEqual((self.root / SFX).read_bytes(), before)
        self.assertEqual(self.files(), files)
        self.assertFalse(self.shown("sfx")["SFX15"]["hidden"])
        with self.assertRaises(StoreError):
            items.set_hidden(self.root, PUNCHY, "sfx", "SFX99", True)

    def test_sound_an_effect_plays_is_not_hidden(self):
        before = (self.root / SFX).read_bytes()
        with self.assertRaises(StoreError) as caught:
            items.set_hidden(self.root, PUNCHY, "sfx", "SFX17", True)
        self.assertIn("Phóng nhẹ vào người nói", str(caught.exception))
        self.assertEqual((self.root / SFX).read_bytes(), before)

    def test_sound_one_kind_of_video_plays_is_not_hidden(self):
        path = self.root / f"core/profiles/footage-edit/styles/{PUNCHY}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["settings"] = {"effects": {"sound": {"whip": "sfx-reveal-bass"}}}
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        for kind in ("footage-edit", PUNCHY, "explainer"):  # wherever the page stands
            with self.subTest(kind=kind), self.assertRaisesRegex(StoreError, r"\(Footage nhịp nhanh\)"):
                items.set_hidden(self.root, kind, "sfx", "SFX12", True)

    def test_hidden_effect_blocked_by_lint(self):
        (self.dir / "episode.json").write_text(json.dumps({"profile": "footage-edit", "style": PUNCHY}), encoding="utf-8")

        def lint():
            with mock.patch.object(lint_edit_module, "ROOT", self.root):
                return "STYLE_EFFECT" in self.codes(self.run_lint(lambda e: e["overlays"].append({"id": "F1", "type": "fx", "fx": "shake", "segment": "E01", "start": 0, "end": 0.3})))
        self.assertFalse(lint())
        before = (self.root / STYLE).read_bytes()
        items.set_hidden(self.root, PUNCHY, "effects", "shake", True)
        self.assertTrue(lint())
        self.assertTrue(self.shown("effects")["shake"]["hidden"])
        items.set_hidden(self.root, PUNCHY, "effects", "shake", False)
        self.assertEqual((self.root / STYLE).read_bytes(), before, "back in its old place")

    def test_effect_that_needs_a_reason_still_does_after_return(self):
        shutil.rmtree(self.root / "template")
        items.set_hidden(self.root, PUNCHY, "effects", "invert", True)
        self.assertNotIn("invert", json.loads((self.root / STYLE).read_text(encoding="utf-8"))["opt_in"])
        items.set_hidden(self.root, PUNCHY, "effects", "invert", False)
        data = json.loads((self.root / STYLE).read_text(encoding="utf-8"))
        self.assertEqual(data["opt_in"], ["invert"])
        self.assertNotIn("opt_in_an", data)

    def test_every_effect_has_a_name_and_a_use(self):
        effects = items.list_library(ROOT, PUNCHY)["effects"]
        self.assertEqual({e["id"] for e in effects}, set(items.SHARED) | set(items.STYLE_EFFECTS))
        self.assertEqual([e["id"] for e in effects if not e["title"] or not e["use"] or e["group"] not in items.GROUPS], [])
        self.assertEqual([e["id"] for e in effects if e["hidden"]], [])

    def test_every_approved_effect_is_in_the_library(self):
        """What the engine takes and the rules approve, by the name the video file uses."""
        effects = items.list_library(ROOT, PUNCHY)["effects"]
        codes = {e["code"] for e in effects}
        self.assertLessEqual({f'transIn: "{name}"' for name in set(CUT_FX) - {"glide", "sway"}}, codes)
        self.assertLessEqual({name if name == '"push"' else f"enter: {name}" for name in (f'"{enter}"' for enter in BROLL_ENTER)}, codes)
        self.assertLessEqual({*ACCENT_MOTION, *STYLE_MOTION, *ANNOTATION_SHAPES}, codes)
        self.assertEqual(len(codes), len(effects))

    def test_every_effect_leads_to_the_rule_that_names_it(self):
        effects = {e["id"]: e for e in items.list_library(ROOT, PUNCHY)["effects"]}
        for effect in effects.values():
            path, _, title = effect["rule"].partition("#")
            self.assertIn(f"`{effect['code']}`", next(r["raw"] for r in texts._load(ROOT, path)[1] if r["title"] == title), effect["id"])
        self.assertEqual(effects["enter-pop"]["rule"], "brand/rules/effects.md#Mọi tập footage-edit")
        self.assertEqual(effects["stone"]["rule"].partition("#")[2][:14], "Chữ diễn nghĩa")
        self.assertEqual(items.list_library(self.root, PUNCHY)["effects"][0]["rule"], "", "no such rule here")

    def test_the_plain_kind_has_the_shared_effects(self):
        effects = items.list_library(self.root, "footage-edit")["effects"]
        self.assertEqual([e["id"] for e in effects], list(items.SHARED))
        self.assertTrue(all(e["always"] for e in effects))
        self.assertEqual(items.list_library(self.root, "explainer")["effects"], [])

    def test_shared_effects_cannot_be_hidden(self):
        with self.assertRaises(StoreError):
            items.set_hidden(self.root, None, "effects", "shake", True)
        with self.assertRaises(StoreError):
            items.set_hidden(self.root, PUNCHY, "effects", "nope", True)
        with self.assertRaises(StoreError):
            items.set_hidden(self.root, PUNCHY, "effects", "whip", True)

    def test_fonts_are_listed(self):
        self.assertIn("be-vietnam-pro", self.shown("fonts"))
        for font in items.list_library(ROOT, None)["fonts"]:
            self.assertTrue((ROOT / font["file"]).is_file(), font["file"])

    def test_csv_keeps_bom_and_columns(self):
        before = (self.root / SFX).read_bytes()
        items.add_item(self.root, "sfx", 'Gõ "nhẹ".wav', sound(self.dir, ".wav"), {**META, "use": 'gõ, "cộc"\ncộc'})
        after = (self.root / SFX).read_bytes()
        self.assertTrue(after.startswith(before))
        self.assertEqual(self.rows()[-1]["use"], 'gõ, "cộc" cộc')
        self.assertEqual(list(self.rows()[-1]), list(self.rows()[0]))


if __name__ == "__main__":
    unittest.main()

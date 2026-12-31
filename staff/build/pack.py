"""The package staff install, built from the Owner's files with staff/text laid over them.

    python -B -m staff.build.pack --out <folder> --version 1.0.0 [--bebas] [--sounds]

Copies only what allow.txt lists and stops when something private is inside. --bebas and --sounds add the font and the
stock sounds whose licences are not cleared for several computers yet.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from desk.common import store

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "staff"
PLACED = {"install/Cai-dat.cmd": "", "install/Mo-trang.cmd": "", "guide/HUONG-DAN.md": "", "install/install.ps1": "install/", "install/update.py": "install/",
          "build/requirements.txt": "install/", "build/requirements-voice.txt": "install/"}  # file in staff/ -> folder in the package
WORDS = ROOT / "build" / "staff-words.txt"  # outside git: words only the Owner's machine may hold, one a line
MEDIA = re.compile(r"\.(png|jpe?g|webp|gif|heic|tiff?|bmp|dcm|psd|mp4|mov|webm|mkv|avi|m4v|wav|mp3|m4a|aac|flac|ogg|srt|vtt)$", re.I)
MEDIA_HOME = ("brand/assets/", "brand/fonts/", "desk/library/previews/", "desk/onboard/previews/")
PRIVATE_PATH = re.compile(r"\bD:[\\/]+\w|\bC:[\\/]+Users\b", re.I)
PATH_HOME = {"tools/machine.py", "engines/remotion/remotion.config.ts"}
OWN_SOUND = ("self-made", "tự tạo")
BARLOW_SIZE = 62  # Barlow is 1.56 times wider than Bebas at 86
TEXT = ROOT / "staff" / "text"  # files/: whole files; replace.json: single sentences
STOPS = ["kịch bản", "hình mẫu", "bản nháp"]


def lay_text(root: Path) -> None:
    """Lay the staff texts over a copy of the project. ValueError when a sentence to replace is not there exactly once."""
    wrong = []
    for row in json.loads((TEXT / "replace.json").read_text(encoding="utf-8")):
        path = root / row["file"]
        text = path.read_bytes().decode("utf-8")
        if (count := text.count(row["old"])) != 1:
            wrong.append(f"{row['file']}: tìm thấy {count} lần \"{row['old'][:80]}\"")
        path.write_bytes(text.replace(row["old"], row["new"]).encode("utf-8"))
    if wrong:
        raise ValueError("Câu gốc đã đổi, sửa lại staff/text/replace.json:\n" + "\n".join(wrong))
    for source in (TEXT / "files").rglob("*"):
        if source.is_file():
            target = root / source.relative_to(TEXT / "files")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
    settings = root / "brand" / "settings.json"
    values = json.loads(settings.read_text(encoding="utf-8"))
    values["work"]["stops"] = STOPS
    settings.write_text(json.dumps(values, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def copy(root: Path, folder: Path) -> None:
    """The files allow.txt lists. ValueError when a line finds nothing: something moved."""
    keep, empty = set(), []
    for line in (HERE / "build" / "allow.txt").read_text(encoding="utf-8").splitlines():
        if not (name := line.strip()) or name.startswith("#"):
            continue
        found = {file for hit in root.glob(name.lstrip("!")) for file in ([hit] if hit.is_file() else hit.rglob("*"))
                 if file.is_file() and "__pycache__" not in file.parts}
        keep = keep - found if name.startswith("!") else keep | found
        if not found and not name.startswith("!"):
            empty.append(name)
    if empty:
        raise ValueError("Không thấy file nào cho các dòng này trong staff/build/allow.txt: " + ", ".join(empty))
    for file in keep:
        target = folder / file.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, target)


def _files(folder: Path) -> dict[str, Path]:
    return {path.relative_to(folder).as_posix(): path for path in sorted(folder.rglob("*")) if path.is_file()}


def leaks(folder: Path, words: list[str]) -> list[str]:
    """What must not leave the Owner's computer: these words, media outside its folders, paths of this computer."""
    found, words = [], [word.lower() for word in words]
    for name, path in _files(folder).items():
        found += [f"{name}: tên file có chữ \"{word}\"" for word in words if word in name.lower()]
        if MEDIA.search(name) and not name.startswith(MEDIA_HOME):
            found.append(f"{name}: hình, video hoặc tiếng nằm ngoài thư viện")
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(lines, 1):
            found += [f"{name}:{number}: có chữ \"{word}\"" for word in words if word in line.lower()]
            if name not in PATH_HOME and (match := PRIVATE_PATH.search(line)):
                found.append(f"{name}:{number}: đường dẫn của máy này \"{match[0]}\"")
    return found


def _private_words(root: Path) -> list[str]:
    episodes = {path.name for path in (root / "episodes").glob("*") if path.is_dir()} | {path.stem for path in (root / "harness" / "episodes").glob("*.json")}
    return sorted(episodes - {"tai-kham"}) + (WORDS.read_text(encoding="utf-8").split("\n") if WORDS.is_file() else [])


def _json(path: Path, change) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(change(data) or data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sounds(folder: Path, every: bool) -> None:
    """Leave only the sounds made in house, unless every; an effect whose sound is not there plays none."""
    home = folder / "brand" / "assets" / "sfx"
    rows = list(csv.DictReader(io.StringIO((home / "sfx.csv").read_text(encoding="utf-8-sig"))))
    own = [{**row, "note": ""} for row in rows if every or row["license"].startswith(OWN_SOUND)]  # notes name the Owner's episodes
    out = io.StringIO()
    writer = csv.DictWriter(out, list(rows[0]), quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writeheader()
    writer.writerows(own)
    (home / "sfx.csv").write_text(out.getvalue(), encoding="utf-8-sig", newline="")
    kept = {row["file"] for row in own}
    for path in home.glob("*.wav"):
        if path.name not in kept:
            path.unlink()

    def quiet(values):
        sounds = values["effects"]["sound"]
        sounds.update({key: None for key, sound in sounds.items() if sound and sound != "accent" and f"{sound}.wav" not in kept})
    _json(folder / "brand" / "settings.json", quiet)


def _run(folder: Path, *command: str) -> None:
    done = subprocess.run([sys.executable, "-B", "-m", *command], cwd=folder, capture_output=True, encoding="utf-8",
                          env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": "", "VIDEO_SETTINGS_ROOT": ""})
    if done.returncode:
        raise ValueError(f"{command[0]} lỗi trong gói: {(done.stdout + done.stderr)[-1500:]}")


def _own_font(folder: Path) -> None:
    """Captions in Barlow, free to hand out, instead of Bebas Neue Pro."""
    _run(folder, "desk.settings.values", "set", "caption.font=barlow", f"caption.size={BARLOW_SIZE}")
    shutil.rmtree(folder / "local")  # the step just saved is not the person's
    shutil.rmtree(folder / "brand" / "fonts" / "bebas_neue")
    _json(folder / "brand" / "fonts" / "fonts.json", lambda fonts: [font for font in fonts if font["id"] != "bebas"])


def _no_doctor(rules: dict) -> None:
    rules.setdefault("levels", {})["CLAIM_PENDING"] = "off"


def build(out: Path, version: str, bebas: bool = False, sounds: bool = False, root: Path = ROOT) -> Path:
    """Zip for staff. ValueError, and no zip, when the Owner's files changed under the staff texts or something private is inside."""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Phiên bản viết dạng 1.0.0")
    name = f"Video-cua-toi-{version}"
    with tempfile.TemporaryDirectory(prefix="goi-") as temp:
        folder = Path(temp, name)
        copy(root, folder)
        lay_text(folder)
        _json(folder / "core" / "profiles" / "footage-edit" / "rules.json", _no_doctor)
        _sounds(folder, sounds)
        if not bebas:
            _own_font(folder)
        for source, place in PLACED.items():
            (folder / place).mkdir(exist_ok=True)
            shutil.copyfile(HERE / source, folder / place / Path(source).name)
        if found := leaks(folder, _private_words(root)):
            raise ValueError("Dừng đóng gói, có thứ không được giao đi:\n" + "\n".join(found))
        _run(folder, "tools.sync_skills")
        for path, file in _files(folder).items():
            if store.WRITABLE.fullmatch(path) and not path.startswith("."):
                (target := folder / "template" / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target)
        files = {path: hashlib.sha256(file.read_bytes()).hexdigest() for path, file in _files(folder).items()}
        (folder / "manifest.json").write_text(json.dumps({"version": version, "files": files}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        ready = Path(temp, "goi.zip")
        with zipfile.ZipFile(ready, "w", zipfile.ZIP_DEFLATED) as archive:
            for path, file in _files(folder).items():
                archive.write(file, f"{name}/{path}")
        out.mkdir(parents=True, exist_ok=True)
        return Path(shutil.move(ready, out / f"{name}.zip"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--bebas", action="store_true")
    parser.add_argument("--sounds", action="store_true")
    a = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not WORDS.is_file():
        print(f"Chưa có {WORDS}: không soát được các từ riêng, chỉ soát tên tập và đường dẫn.")
    try:
        path = build(a.out, a.version, a.bebas, a.sounds)
    except ValueError as error:
        print(error)
        return 1
    print(f"{path} · {path.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

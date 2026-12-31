"""Library page: sounds, pictures, effects and fonts of this copy; add one, or hide one from the assistant.

A hidden sound or picture moves to the list beside the one the assistant reads; its file stays, so older videos keep it.
A hidden effect leaves the style's list, and the lint then blocks it. The effects of shared.json are in every edited video and stay on.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import subprocess
import tempfile
import unicodedata
import wave
from pathlib import Path

from desk.common import store
from desk.common.store import StoreError
from desk.rules import texts
from tools.edit import dump_like
from videocreator_harness import settings
from videocreator_harness.profile import STYLE_EFFECTS, STYLE_NAME

ROOT = Path(__file__).resolve().parents[2]
MOTIONS = json.loads(Path(__file__).with_name("motions.json").read_text(encoding="utf-8"))
SHARED = json.loads(Path(__file__).with_name("shared.json").read_text(encoding="utf-8"))  # id -> group, name in the video file, title, use
GROUPS = ("Hiệu ứng chỗ cắt", "Hiệu ứng hình chèn", "Hiệu ứng chỉ vào hình", "Hiệu ứng chữ nhấn", "Hiệu ứng trên footage")
CODES = {"float": 'enter: "float"', "fill-blur": 'fill: "blur"'}  # every other style effect goes by its own name
EFFECTS = json.loads((ROOT / "desk" / "common" / "effects.json").read_text(encoding="utf-8"))
RULES = "brand/rules/effects.md"
PREVIEWS = "desk/library/previews"
FOLDER = {"sfx": "brand/assets/sfx", "images": "brand/assets/images"}
COLUMNS = ["file", "original", "use", "author", "license", "source_url", "sha256", "note"]
KEY, PREFIX = {"sfx": "sfx_id", "images": "image_id"}, {"sfx": "SFX", "images": "IMG"}
NOUN = {"sfx": "âm thanh", "images": "hình"}
HEAVY = {"thud": "thụp trầm", "kick": "trống", "bass": "bass ngắn"}  # tools/lint_edit.py SFX_KINDS counts these by file name
PICTURES = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp"}
MAX_MB, MAX_SEC = 20, 60
OWN = "tự làm"


def _list(kind: str, hidden: bool = False) -> str:
    return f"{FOLDER[kind]}/{kind}{'-an' if hidden else ''}.csv"


def _rows(root: Path, kind: str, hidden: bool = False) -> list[dict]:
    file = Path(root) / _list(kind, hidden)
    return list(csv.DictReader(io.StringIO(file.read_bytes().decode("utf-8-sig"), newline=""))) if file.is_file() else []


def _dump(kind: str, rows: list[dict]) -> bytes:
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, [KEY[kind], *COLUMNS], restval="", quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8-sig")


def _number(row: dict, kind: str) -> int:
    return int(re.sub(r"\D", "", row[KEY[kind]]) or 0)


def _style(root: Path, style: str | None) -> tuple[str, str, dict] | None:
    """(path, text, data) of the style's file; None without a style of its own."""
    path = f"core/profiles/{settings.PROFILE}/styles/{style}.json"
    if not isinstance(style, str) or not STYLE_NAME.fullmatch(style) or not (Path(root) / path).is_file():
        return None
    text = (Path(root) / path).read_bytes().decode("utf-8")
    try:
        return path, text, settings._record(root, path)
    except ValueError as error:
        raise StoreError(f"File {path} đang hỏng nên chưa đọc được: {error}") from error


def _uses(root: Path) -> dict[str, str]:
    """What each effect is for, from the table the assistant reads."""
    file = Path(root) / RULES
    text = file.read_text(encoding="utf-8") if file.is_file() else ""
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("| `")]
    names = {code: name for name, code in CODES.items()}
    return {names.get(row[0].strip("`"), row[0].strip("`")): row[2].replace("`", "") for row in rows if len(row) == 4}


def _effects(root: Path, style: str | None) -> list[dict]:
    if any(kind["id"] == style and kind["engine"] != "remotion" for kind in settings.kinds(root)):
        return []
    own, uses = _style(root, style), _uses(root)
    on = own[2].get("effects", []) if own else []
    found = [{"id": name, "group": group, "code": code, "title": title, "use": use, "always": True, "hidden": False}
             for name, (group, code, title, use) in SHARED.items()]
    for name in [*on, *sorted(STYLE_EFFECTS - set(on))] if own else []:
        text = name in MOTIONS
        found.append({"id": name, "group": GROUPS[1 if name in CODES else 3 if text else 4], "code": CODES.get(name, name),
                      "title": MOTIONS[name][0] if text else EFFECTS.get(name.removeprefix("fill-"), name),
                      "use": MOTIONS[name][1] if text else uses.get(name, ""), "always": False, "hidden": name not in on})
    text_rules, other_rules = texts.sections(root, texts.MOTION), texts.sections(root, RULES)
    for effect in found:
        clip = f"{PREVIEWS}/{effect['id']}.mp4"
        effect |= {"author": "", "license": "", "source_url": "", "file": clip if (Path(root) / clip).is_file() else "",
                   "rule": texts.rule_of(effect["code"], text_rules if effect["group"] == GROUPS[3] else other_rules)}
    return found


def list_library(root: Path, style: str | None) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = {}
    for kind, folder in FOLDER.items():
        rows = [(row, hidden) for hidden in (False, True) for row in _rows(root, kind, hidden)]
        found[kind] = [{"id": row[KEY[kind]], "title": row["original"] if row["original"] and "/" not in row["original"] else Path(row["file"]).stem.removeprefix("sfx-"),
                        **{key: row[key] for key in ("use", "author", "license", "source_url")}, "file": f"{folder}/{row['file']}", "hidden": hidden}
                       for row, hidden in sorted(rows, key=lambda pair: _number(pair[0], kind))]
    blank = {"author": "", "license": "", "source_url": "", "hidden": False}
    found["effects"] = _effects(root, style)
    fonts = Path(root) / "brand" / "fonts" / "fonts.json"
    found["fonts"] = [{**blank, "id": font["id"], "title": font["name"], "use": "Phụ đề", "license": font["license"], "file": font["file"]}
                      for font in (json.loads(fonts.read_text(encoding="utf-8-sig")) if fonts.is_file() else [])]
    return found


def _sound(data: bytes) -> tuple[bytes, str]:
    """48 kHz WAV without its leading silence, peak at most 0.89."""
    with tempfile.TemporaryDirectory() as folder:
        given, out = Path(folder) / "in", Path(folder) / "out.wav"
        given.write_bytes(data)
        try:
            done = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file", "-i", str(given), "-map", "0:a:0", "-t", str(MAX_SEC + 5), "-af",
                                   "silenceremove=start_periods=1:start_threshold=-50dB,aresample=48000,alimiter=limit=0.89:level=disabled",
                                   "-c:a", "pcm_s16le", "-map_metadata", "-1", "-bitexact", str(out)], capture_output=True, timeout=120)
        except subprocess.TimeoutExpired as error:
            raise StoreError("File này xử lý quá lâu. Thử một file ngắn hơn.") from error
        if done.returncode or not out.is_file():
            raise StoreError("File này không phải âm thanh máy đọc được. Dùng MP3 hoặc WAV.")
        with wave.open(str(out)) as wav:
            seconds = wav.getnframes() / wav.getframerate()
        if not seconds:
            raise StoreError("File này im lặng từ đầu tới cuối.")
        if seconds > MAX_SEC:
            raise StoreError(f"Âm thanh dài quá {MAX_SEC} giây. Cắt ngắn rồi thêm lại.")
        return out.read_bytes(), "wav"


def _picture(data: bytes) -> tuple[bytes, str]:
    from PIL import Image  # only this needs it
    try:
        with Image.open(io.BytesIO(data), formats=list(PICTURES)) as image:
            kind = image.format
            image.load()
    except Exception as error:  # Pillow raises many kinds on a broken file
        raise StoreError("File này không phải hình máy đọc được. Dùng PNG, JPG hoặc WEBP.") from error
    return data, PICTURES[kind]


def add_item(root: Path, kind: str, name: str, data: bytes, meta: dict) -> str:
    """Put one file in the library; returns its id. `meta`: use, author, license, source_url, and for a heavy sound its kind."""
    if kind not in FOLDER:
        raise StoreError("Chỉ thêm được âm thanh hoặc hình.")
    noun = NOUN[kind]
    row = {key: " ".join(str(meta.get(key) or "").split()) for key in ("use", "author", "license", "source_url")}
    if not all(row[key] for key in ("use", "author", "license")):
        raise StoreError(f"Ghi đủ: dùng khi nào, ai làm, giấy phép. {noun.capitalize()} bạn tự làm thì ghi giấy phép là “{OWN}”.")
    if row["license"].lower() != OWN and not re.match(r"https?://\S+$", row["source_url"]):
        raise StoreError("Dán địa chỉ trang bạn đã tải file này về (bắt đầu bằng https://).")
    heavy = meta.get("kind") or ""
    if heavy and (kind != "sfx" or heavy not in HEAVY):
        raise StoreError(f"Loại tiếng nặng chỉ có: {', '.join(HEAVY.values())}.")
    if len(data) > MAX_MB * 1024 * 1024:
        raise StoreError(f"File nặng quá {MAX_MB} MB.")
    title = " ".join(re.sub(r"\.[A-Za-z0-9]{1,5}$", "", name).replace("/", " ").replace("\\", " ").split())
    plain = unicodedata.normalize("NFKD", title.lower().replace("đ", "d")).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:60].strip("-")
    if not slug:
        raise StoreError(f"Đặt tên cho {noun} bằng chữ hoặc số.")
    stem = "-".join(filter(None, ("sfx" if kind == "sfx" else "", heavy, slug)))
    ready, ext = _sound(data) if kind == "sfx" else _picture(data)
    path = f"{FOLDER[kind]}/{stem}.{ext}"
    with store.LOCK:
        rows, hidden = _rows(root, kind), _rows(root, kind, True)
        if (Path(root) / path).exists() or any(Path(r["file"]).stem == stem for r in rows + hidden):
            raise StoreError(f"Thư viện đã có {noun} tên “{title}”. Đặt tên khác.")
        new = f"{PREFIX[kind]}{max((_number(r, kind) for r in rows + hidden), default=0) + 1}"
        rows.append({KEY[kind]: new, "file": Path(path).name, "original": title, **row, "sha256": hashlib.sha256(ready).hexdigest()})
        store.write(root, f"Thêm {noun}: {title}", {path: ready, _list(kind): _dump(kind, rows)})
    return new


def _hide_effect(root: Path, style: str | None, name: str, hidden: bool) -> None:
    own = _style(root, style)
    if own is None or name not in STYLE_EFFECTS:
        raise StoreError("Không có hiệu ứng này trong phong cách đang chọn.")
    path, text, data = own
    effects, title = data.get("effects", []), next(e["title"] for e in list_library(root, style)["effects"] if e["id"] == name)
    if hidden == (name not in effects):
        return
    waiting = data.pop("opt_in_an", [])  # hidden effects that ask for a reason, to ask again when they come back
    if hidden:
        data["effects"] = [e for e in effects if e != name]
        if name in data.get("opt_in", []):
            data["opt_in"].remove(name)
            waiting.append(name)
    else:
        first = store.template(root, path)
        order = json.loads(first.decode("utf-8-sig")).get("effects", []) if first else []
        later = set(order[order.index(name) + 1:]) if name in order else set()
        at = next((i for i, e in enumerate(effects) if e in later), len(effects))
        data["effects"] = [*effects[:at], name, *effects[at:]]
        if name in waiting:
            waiting.remove(name)
            data["opt_in"].append(name)
    if waiting:
        data["opt_in_an"] = waiting
    store.write(root, f"{'Ẩn' if hidden else 'Hiện'} hiệu ứng: {title}", {path: dump_like(text, data).encode("utf-8")})


def _plays(root: Path, sound: str) -> list[str]:
    """The effects that play this sound, each with the place that says so."""
    places = [("Bản chung", settings.load(root))]
    for kind in settings.kinds(root):
        try:
            places.append((kind["name"], settings.layers(root, kind["profile"], kind["style"])[-1][1]))
        except ValueError:
            continue  # a broken file says so on its own page
    return [f"{EFFECTS.get(key, key)} ({place})" for place, layer in places
            for key, name in layer.get("effects", {}).get("sound", {}).items() if name == sound]


def set_hidden(root: Path, style: str | None, kind: str, item_id: str, hidden: bool) -> None:
    with store.LOCK:
        if kind == "effects":
            return _hide_effect(root, style, item_id, hidden)
        if kind not in FOLDER:
            raise StoreError("Mục này không ẩn được.")
        lists = {side: _rows(root, kind, side) for side in (False, True)}
        row = next((r for r in lists[not hidden] if r[KEY[kind]] == item_id), None)
        if row is None:
            if any(r[KEY[kind]] == item_id for r in lists[hidden]):
                return
            raise StoreError(f"Không còn {NOUN[kind]} này trong thư viện. Tải lại trang.")
        if hidden and kind == "sfx":
            plays = _plays(root, Path(row["file"]).stem)
            if plays:
                raise StoreError(f"Tiếng này đang đi với hiệu ứng: {', '.join(plays)}. Vào Cấu hình, chọn đúng nơi ghi trong ngoặc, "
                                 "mục Tiếng đi với hiệu ứng, chọn tiếng khác trước rồi ẩn.")
        lists[not hidden].remove(row)
        lists[hidden].append(row)
        store.write(root, f"{'Ẩn' if hidden else 'Hiện'} {NOUN[kind]}: {Path(row['file']).stem}",
                    {_list(kind, side): _dump(kind, sorted(rows, key=lambda r: _number(r, kind))) if rows or not side else None for side, rows in lists.items()})

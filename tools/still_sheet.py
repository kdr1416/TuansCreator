"""Frames of an episode as they would render, on one sheet, without rendering the video (tools.edit --sheet).

The Remotion bundle stays in build/tmp/still-bundle and is rebuilt when the engine source, fonts or tokens change.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from tools import check_render, render_edit

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engines" / "remotion"


def moments(props: dict, ids: list[str], seconds: list[float] = ()) -> list[tuple[int, str]]:
    """(frame, label): entering, middle and leaving of each item with a picture, then the seconds asked for."""
    fps, shots = props["fps"], []
    for item in [*props.get("segments", []), *props.get("overlays", [])]:
        if item["id"] in ids:
            first, last = item["startFrame"], item["startFrame"] + item["durationFrames"] - 1
            shots += [(f, item["id"]) for f in dict.fromkeys((min(first + 3, last), (first + last) // 2, max(last - 3, first)))]
    shots += [(round(t * fps), "") for t in seconds]
    shots = [(min(max(f, 0), props["durationInFrames"] - 1), name) for f, name in shots]
    return [(f, f"{int(f / fps // 60)}:{f / fps % 60:04.1f} {name}".strip()) for f, name in shots]


def bundle_key(roots: list[Path]) -> str:
    digest = hashlib.sha256()
    for root in roots:
        for file in sorted(root.rglob("*")) if root.is_dir() else [root]:
            if file.is_file():
                digest.update(file.relative_to(root.parent).as_posix().encode() + b"\0" + file.read_bytes() + b"\0")
    return digest.hexdigest()


def link_media(episode: Path, media: dict[str, str], public: Path) -> None:
    """Only this episode's media, linked: copying hundreds of MB per look is waste."""
    shutil.rmtree(public / "media", ignore_errors=True)
    for name, rel in media.items():
        target = public / name
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(episode / rel, target)
        except OSError:  # another drive, or a file system without hard links
            shutil.copyfile(episode / rel, target)


def make(episode: Path, props: dict, shots: list[tuple[int, str]]) -> Path:
    if not shots:
        raise ValueError("không có mục nào có hình")
    tmp = episode / "build" / "tmp"
    work, log = tmp / "still-bundle", episode / "build" / "log" / "stills.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("", encoding="utf-8")
    key = bundle_key([ENGINE / "src", ENGINE / "remotion.config.ts", ENGINE / "package.json", ROOT / "brand" / "fonts",
                      ROOT / "brand" / "components" / "edopi-tokens.css"])
    stamp = work / "key.txt"
    if not stamp.is_file() or stamp.read_text() != key:
        shutil.rmtree(work, ignore_errors=True)
        render_edit.bundle_engine(work, log)
        stamp.write_text(key)
    bundle = work / "bundle"
    link_media(episode, props["media"], bundle / "public")
    frames = tmp / "stills"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    (frames / "props.json").write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    files = [frames / f"{i:03d}.jpg" for i in range(len(shots))]
    (frames / "spec.json").write_text(json.dumps({"bundle": str(bundle), "props": str(frames / "props.json"),
                                                  "shots": [[f, str(file)] for (f, _), file in zip(shots, files)]}), encoding="utf-8")
    with log.open("a", encoding="utf-8") as stream:
        code = subprocess.run([shutil.which("node") or "node", "scripts/stills.mjs", str(frames / "spec.json")], cwd=ENGINE,
                              stdout=stream, stderr=subprocess.STDOUT,
                              env={**os.environ, "TEMP": str(frames), "TMP": str(frames)}).returncode  # Remotion copies the source there
    if code or not all(f.is_file() for f in files):
        raise RuntimeError(f"stills failed, see {log}")
    from PIL import Image

    out = check_render.board([Image.open(f).convert("RGB").resize(check_render.TILE) for f in files], [label for _, label in shots],
                             tmp / "edit-sheet.jpg")
    shutil.rmtree(frames, ignore_errors=True)
    return out

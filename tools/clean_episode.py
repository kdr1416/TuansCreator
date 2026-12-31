#!/usr/bin/env python3
"""List, then delete, what a finished or superseded render leaves behind in an episode.

    python -B -m tools.clean_episode --episode <id> | --all [--apply]

Without --apply nothing is deleted. Goes: old draft/render MP4s in output/ and build/, Remotion bundles, node_modules, .piper,
agent scratch files in build/tmp/,
and Remotion temp folders untouched for a day. Stays: output/final.mp4, the newest draft, anything newer than those,
every file named in the episode's edit/props/scene JSON or its registration, all of source/ and voice/, every WAV outside build/tmp/.
Large files it does not recognise are listed as ASK: the Owner decides.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import time
from pathlib import Path

from tools import machine

ROOT = Path(__file__).resolve().parents[1]
TEMP = Path(machine.load()["temp"])  # same folder as engines/remotion/remotion.config.ts
RENDER = re.compile(r"^(render|draft|trial|final-render|g\d\w*-(render|draft|preview))", re.I)
RAW = re.compile(r"render|-video", re.I)  # not mastered: never "the newest draft"
NAMED = re.compile(r"[\w.\-]+\.(?:mp4|mov|webm|mkv|jpe?g|png|webp|wav)")
ASK_BYTES = 50 * 2**20


def walk(folder: Path):
    """Files and heavy folders below `folder`; junctions and links are never entered."""
    for entry in os.scandir(folder):
        path = Path(entry.path)
        if entry.is_symlink() or entry.is_junction():
            continue
        if entry.is_dir():
            if entry.name in ("node_modules", ".piper") or ((path / "bundle.js").is_file() and (path / "public").is_dir()):
                yield path, True
            else:
                yield from walk(path)
        else:
            yield path, False


def size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) if path.is_dir() else path.stat().st_size


def named(episode: Path, registration: Path) -> set[str]:
    texts = [*episode.glob("*.json"), *episode.glob("build/*.json"), *episode.glob("review/*.json"), registration]
    return {n for t in texts if t.is_file() and not t.name.endswith(".master.json")
            for n in NAMED.findall(t.read_text(encoding="utf-8", errors="ignore"))}


def plan(episode: Path, registration: Path) -> tuple[list[Path], list[Path], list[Path]]:
    """(delete, keep, ask)"""
    used, drop, ask, renders = named(episode, registration), [], [], []
    for path, heavy in walk(episode):
        rel = path.relative_to(episode).as_posix()
        if heavy:
            drop.append(path)
        elif rel.startswith(("source/", "voice/")) or path.name in used or rel == "output/final.mp4":
            continue
        elif rel.startswith("build/tmp/"):
            drop.append(path)
        elif path.suffix.lower() == ".mp4" and rel.startswith(("output/", "build/")) and rel.count("/") <= 2 and RENDER.match(path.name):
            renders.append(path)
        elif path.stat().st_size > ASK_BYTES:
            ask.append(path)
    when = lambda p: p.stat().st_mtime
    keep = [p for p in [max((p for p in renders if not RAW.search(p.name)), key=when, default=None)] if p]
    final = episode / "output" / "final.mp4"
    latest = max(map(when, [*keep, *([final] if final.is_file() else [])]), default=0)
    if latest:
        keep += [p for p in renders if when(p) > latest]
    elif renders:
        keep = [max(renders, key=when)]
    return drop + [p for p in renders if p not in keep], keep, ask


def stale_temp(folder: Path = TEMP, hours: float = 24) -> list[Path]:
    """Remotion's own temp folders that no running render can still be using."""
    if not folder.is_dir():
        return []
    return [p for p in folder.iterdir() if p.name.startswith(("remotion-", "puppeteer_dev_", "react-motion"))
            and p.stat().st_mtime < time.time() - hours * 3600]


def delete(paths: list[Path]) -> int:
    """Delete and return the number of paths still there (open in another program)."""
    for path in paths:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        else:
            try:
                path.unlink()
            except OSError:
                pass
    return sum(p.exists() for p in paths)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--episode")
    p.add_argument("--all", action="store_true")
    p.add_argument("--apply", action="store_true", help="Delete what the list shows")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    base = ROOT / "episodes"
    names = sorted(d.name for d in base.iterdir() if (d / "episode.json").is_file())
    if not a.all and a.episode not in names:
        p.error("--episode <id> (a folder in episodes/) or --all")
    total, left = 0, 0
    for name in names if a.all else [a.episode]:
        drop, keep, ask = plan(base / name, ROOT / "harness" / "episodes" / f"{name}.json")
        sizes = {path: size(path) for path in drop}
        total += sum(sizes.values())
        if drop or ask:
            print(f"{name}: {sum(sizes.values()) >> 20} MB · keep {', '.join(x.relative_to(base / name).as_posix() for x in keep) or '-'}")
        for tag, paths in (("DEL", drop), ("ASK", ask)):
            loose = [x for x in paths if tag == "DEL" and x.is_file() and x.parent == base / name / "build" / "tmp"]
            if loose:
                print(f"  {tag} {sum(sizes[x] for x in loose) >> 20:5d} MB  build/tmp/ ({len(loose)} files)")
            for path in (x for x in paths if x not in loose):
                print(f"  {tag} {(sizes.get(path) or size(path)) >> 20:5d} MB  {path.relative_to(base / name).as_posix()}")
        if a.apply:
            left += delete(drop)
    temp = stale_temp()
    total += sum(map(size, temp))
    print(f"temp: {len(temp)} Remotion folders older than a day")
    if a.apply:
        left += delete(temp)
    print(f"{'deleted' if a.apply else 'would delete'} {total / 2**30:.2f} GB" + (f", {left} still in use" if left else ""))
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Generate each tool's skill folder from core/skills/ (the single source), fixing relative links.

    python -B -m tools.sync_skills          # write .claude, .agents, .codex and .gemini skills
    python -B -m tools.sync_skills --check  # exit 1 if a copy is out of date, a link is broken or a file is too long
    python -B -m tools.sync_skills --prune  # also remove copies whose source is gone (archive the source first)

Only skills that exist in core/skills are managed. A copy without a core source is
reported as stale; --prune removes it only if the folder holds nothing but SKILL.md.
Every source and copy must stay under MAX_CHARS characters (AGENTS.md).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "core" / "skills"
TARGET = ROOT / ".claude" / "skills"
TARGETS = (TARGET, ROOT / ".agents" / "skills", ROOT / ".codex" / "skills", ROOT / ".gemini" / "skills")
MAX_CHARS = 12_000
LINK = re.compile(r"\]\(([^)\s#]+)(#[^)\s]*)?\)")
HEADER = "<!-- Generated from core/skills/{name}/SKILL.md by tools/sync_skills.py. Edit the source. -->\n"


def _is_relative(target: str) -> bool:
    return not re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) and not target.startswith("/")


def rewrite_links(text: str, src_dir: Path, dst_dir: Path) -> str:
    def fix(match: re.Match) -> str:
        target, anchor = match.group(1), match.group(2) or ""
        if not _is_relative(target):
            return match.group(0)
        absolute = (src_dir / target).resolve()
        return f"]({Path(os.path.relpath(absolute, dst_dir)).as_posix()}{anchor})"
    return LINK.sub(fix, text)


def broken_links(path: Path, text: str | None = None) -> list[str]:
    text = path.read_text(encoding="utf-8") if text is None else text
    return [m.group(1) for m in LINK.finditer(text)
            if _is_relative(m.group(1)) and not (path.parent / m.group(1)).exists()]


def render(name: str, target_root: Path = TARGET, text: str | None = None) -> str:
    text = (SOURCE / name / "SKILL.md").read_text(encoding="utf-8") if text is None else text
    body = rewrite_links(text, SOURCE / name, target_root / name)
    if body.startswith("---\n"):  # keep YAML front matter first
        end = body.index("\n---\n", 4) + 5
        return body[:end] + HEADER.format(name=name) + body[end:]
    return HEADER.format(name=name) + body


def _rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--prune", action="store_true")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    names = sorted(p.parent.name for p in SOURCE.glob("*/SKILL.md"))
    problems = []
    for name in names:
        source = SOURCE / name / "SKILL.md"
        for link in broken_links(source):
            problems.append(f"core/skills/{name}: broken link {link}")
        if len(source.read_text(encoding="utf-8")) >= MAX_CHARS:
            problems.append(f"core/skills/{name}: >= {MAX_CHARS} characters")
    stale_left = False
    for root in TARGETS:
        for name in names:
            wanted = render(name, root)
            target = root / name / "SKILL.md"
            current = target.read_text(encoding="utf-8") if target.is_file() else None
            if current == wanted:
                continue
            if args.check:
                problems.append(f"{_rel(target.parent)}: out of date (run python -B -m tools.sync_skills)")
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with open(target, "w", encoding="utf-8", newline="\n") as stream:
                    stream.write(wanted)
                print(f"synced {_rel(target.parent)}")
        for folder in sorted(p.parent for p in root.glob("*/SKILL.md") if p.parent.name not in names):
            only_skill = [p.name for p in folder.iterdir()] == ["SKILL.md"]
            if args.prune and not args.check and only_skill:
                (folder / "SKILL.md").unlink()
                folder.rmdir()
                print(f"pruned {_rel(folder)}")
            else:
                stale_left = True
                problems.append(f"{_rel(folder)}: no source in core/skills (stale; archive the source, then --prune)")
    for item in problems:
        print(item)
    print(f"{len(names)} skills x {len(TARGETS)} targets, {len(problems)} problem(s).")
    return 1 if problems and (args.check or stale_left) else 0

if __name__ == "__main__":
    sys.exit(main())

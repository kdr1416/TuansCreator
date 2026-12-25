#!/usr/bin/env python3
"""What the Claude Code sessions of this project cost, per episode, from the logs on this machine.

    python -B -m tools.session_cost [--days 7] [--kinds]

A turn belongs to the episode last named in a tool call (episodes/<id> or --episode <id>). Subagent logs count too.
USD at API prices; WEEK_USD is what 1% of the weekly quota was worth when measured on 2026-12-25.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
LOGS = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(ROOT))
# USD per million tokens: input, output, cache read, cache write 5 min, cache write 1 h
PRICES = {"opus": (4, 20, 0.2, 5, 8), "sonnet": (2, 10, 0.1, 2.5, 4), "haiku": (0.1, 0.5, 0.01, 0.125, 0.2)}
WEEK_USD = 4.25
EPISODE = re.compile(r"(?:episodes[\\/]+|--episode[ =]+)([a-z0-9][a-z0-9-]+)")
KINDS = (("sửa edit.json", r"tools\.edit\b|edit\.json.*(dump|write)"), ("lint, build", r"lint_\w+|build_edit"),
         ("render, ảnh tĩnh", r"render_edit|remotion (still|render)|still_sheet"), ("xem ảnh", r"\.(png|jpe?g)"),
         ("test", r"unittest|run_tests"), ("đọc luật", r"(brand|core)[\\/]+\S*\.md"))


class Turn(NamedTuple):
    when: float
    episode: str
    kind: str
    usd: float
    agent: bool


def cost_of(model: str, usage: dict) -> float:
    price = next((p for name, p in PRICES.items() if name in model), PRICES["opus"])
    made = usage.get("cache_creation") or {}
    hour = made.get("ephemeral_1h_input_tokens") or 0
    short = (usage.get("cache_creation_input_tokens") or 0) - hour
    counts = (usage.get("input_tokens") or 0, usage.get("output_tokens") or 0, usage.get("cache_read_input_tokens") or 0, short, hour)
    return sum(n * p for n, p in zip(counts, price)) / 1e6


def read_session(path: Path, known: set[str]) -> list[Turn]:
    """One Turn per API message: a message is logged once per content block, always with the same usage."""
    messages: dict[str, dict] = {}
    with path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            if '"assistant"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            message = entry.get("message") or {}
            if entry.get("type") != "assistant" or not message.get("usage"):
                continue
            seen = messages.setdefault(message.get("id", ""), {"entry": entry, "input": ""})
            seen["entry"] = entry
            seen["input"] += "".join(json.dumps(b.get("input"), ensure_ascii=False) for b in message.get("content") or []
                                     if isinstance(b, dict) and b.get("type") == "tool_use" and "ccd_turn" not in b.get("name", ""))
    episode, turns = "(chung)", []
    for item in messages.values():
        entry, text = item["entry"], item["input"]
        named = [e for e in EPISODE.findall(text) if e in known]
        episode = named[-1] if named else episode
        kind = next((k for k, pattern in KINDS if re.search(pattern, text)), "khác")
        when = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp()
        turns.append(Turn(when, episode, kind, cost_of(entry["message"].get("model", ""), entry["message"]["usage"]),
                          bool(entry.get("isSidechain")) or "subagents" in path.parts))
    return turns


def read_all(logs: Path, known: set[str], since: float) -> list[Turn]:
    turns = []
    for path in logs.glob("*.jsonl"):
        if path.stat().st_mtime < since:
            continue
        main = read_session(path, known)
        turns += main
        for child in (logs / path.stem).glob("subagents/**/*.jsonl"):
            for turn in read_session(child, known):
                if turn.episode == "(chung)":  # the brief named no episode: the parent's at that moment
                    turn = turn._replace(episode=next((t.episode for t in reversed(main) if t.when <= turn.when), "(chung)"))
                turns.append(turn)
    return [t for t in turns if t.when >= since]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--days", type=float, default=7)
    p.add_argument("--kinds", action="store_true", help="Also split the total by kind of work")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    known = {d.name for d in (ROOT / "episodes").iterdir() if d.is_dir()} | {f.stem for f in (ROOT / "harness" / "episodes").glob("*.json")}
    turns = read_all(LOGS, known, time.time() - a.days * 86400)
    if not turns:
        print(f"Không có phiên nào trong {a.days:g} ngày ở {LOGS}")
        return 1
    for title, key in (("Tập", "episode"), *((("Loại việc", "kind"),) if a.kinds else ())):
        rows: dict[str, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
        for t in turns:
            row = rows[getattr(t, key)]
            row[0] += 1
            row[1] += t.usd
            row[2] += t.usd if t.agent else 0
        print(f"{title:42}{'lượt':>6}{'USD':>8}{'agent':>8}")
        for name, (n, usd, agent) in sorted(rows.items(), key=lambda r: -r[1][1]):
            print(f"{name:42}{n:6}{usd:8.1f}{agent:8.1f}")
    total, agent = sum(t.usd for t in turns), sum(t.usd for t in turns if t.agent)
    print(f"{a.days:g} ngày: {total:.0f} USD ≈ {total / WEEK_USD:.0f}% một tuần; agent {agent:.0f} USD ≈ {agent / WEEK_USD:.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Hear the edit again: join the kept audio as edit.json cuts it, transcribe the join, print only what differs from the text.

    .venv/Scripts/python -B -m tools.listen_cuts --episode <id> [--only E05,E06]

Short overlapping windows, each heard twice (plain, and hinted with the edit's own text). LOST = never heard: the cut clipped the
word or the text is wrong. UNSURE = missed more often than heard: a person has to listen. Sentences Whisper invents are dropped.
The join is kept in build/log/listen.wav, every hearing in build/log/listen.json.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

from tools.lint_edit import SPELLING, _json, _rows, normalize
from tools.lint_media import AUDIO

ROOT = Path(__file__).resolve().parents[1]
RATE = 16000
INVENTED = re.compile(r"subscribe|đăng ký kênh|ghiền mì gõ|video hấp dẫn|cảm ơn các bạn đã (theo dõi|xem)|hẹn gặp lại", re.I)


def join_audio(edit: dict, path_of, out: Path) -> None:
    """The kept ranges back to back with the short fades the engine plays."""
    args, graph = [], ""
    for i, seg in enumerate(edit["segments"]):
        length = seg["out"] - seg["in"]
        args += ["-ss", f"{seg['in']:.3f}", "-t", f"{length:.3f}", "-i", str(path_of(seg["clip"]))]
        graph += (f"[{i}:a:0]aresample=48000,aformat=channel_layouts=mono,afade=t=in:d=0.01,"
                  f"afade=t=out:st={max(0, length - 0.012):.3f}:d=0.012[a{i}];")
    n = len(edit["segments"])
    graph += "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,loudnorm=I=-16:TP=-1.5[o]"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", graph, "-map", "[o]", "-ar", str(RATE), "-ac", "1", str(out)],
                   check=True)


def clean(sentences: list[str], spelling: dict[str, str]) -> list[str]:
    """Heard words, without the sentences Whisper makes up and with its usual misspellings put right."""
    text = " ".join(normalize(s) for s in sentences if not INVENTED.search(s))
    for wrong, right in spelling.items():
        text = re.sub(rf"\b{re.escape(wrong)}\b", right, text)
    return text.split()


def windows(lengths: list[float], narrated: list[bool], longest: float = 10.0) -> list[range]:
    """Runs of segments up to `longest` seconds, each starting on the last segment of the run before: every join is
    heard inside a window. Longer audio, or a change of speaker, makes Whisper skip whole sentences."""
    out, first, n = [], 0, len(lengths)
    while first < n:
        end = first + 1
        while end < n and narrated[end] == narrated[first] and (end == first + 1 or sum(lengths[first:end + 1]) <= longest):
            end += 1
        out.append(range(first, end))
        first = end if end == n or narrated[end] != narrated[first] else end - 1
    return out


def missed(want: list[str], heard: list[str]) -> dict[int, str]:
    """Index of each expected word that was not heard -> what was heard there."""
    miss = {}
    for op, a0, a1, b0, b1 in SequenceMatcher(None, want, heard, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            miss.update(dict.fromkeys(range(a0, a1), " ".join(heard[b0:b1])))
    return miss


def report(words: list[tuple[str, str]], hearings: list[tuple[range, dict[int, str]]]) -> list[dict]:
    """(segment, word) list + per hearing (word indexes covered, missed) -> runs of LOST / UNSURE words."""
    out: list[dict] = []
    for i, (segment, word) in enumerate(words):
        got = [miss.get(i) for span, miss in hearings if i in span]
        times = sum(h is not None for h in got)
        if times * 2 <= len(got):  # heard right at least half the time
            continue
        code = "LOST" if times == len(got) else "UNSURE"
        heard = {h for h in got if h}
        if out and out[-1]["last"] == i - 1 and (out[-1]["code"], out[-1]["segment"]) == (code, segment):
            out[-1].update(last=i, want=f"{out[-1]['want']} {word}", heard=sorted({*out[-1]["heard"], *heard}))
        else:
            out.append({"code": code, "segment": segment, "want": word, "heard": sorted(heard), "last": i})
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--episode", required=True)
    p.add_argument("--only", default="", help="Segment ids, comma separated")
    p.add_argument("--language", default="vi")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from tools.transcribe import load_whisper  # needs .venv

    episode = ROOT / "episodes" / a.episode
    edit = json.loads((episode / "edit.json").read_text(encoding="utf-8-sig"))
    if a.only:
        edit["segments"] = [s for s in edit["segments"] if s["id"] in a.only.split(",")]
    assets = _rows(episode / "source" / "assets.csv", "asset_id")
    spelling = {normalize(k): normalize(v) for k, v in _json(SPELLING).get("pairs", {}).items()} if SPELLING.exists() else {}
    wav = episode / "build" / "log" / "listen.wav"

    def path_of(clip: str) -> Path:
        return episode / ((edit.get("media") or {}).get(clip) or assets[clip]["asset"])

    join_audio(edit, path_of, wav)
    from faster_whisper import decode_audio

    audio, model = decode_audio(str(wav), sampling_rate=RATE), load_whisper()
    segments = edit["segments"]
    lengths = [s["out"] - s["in"] for s in segments]
    starts = [sum(lengths[:i]) for i in range(len(segments) + 1)]
    words, first = [], [0]
    for seg in segments:
        words += [(seg["id"], tok) for tok in normalize(seg.get("text", "")).split()]
        first.append(len(words))
    hearings, kept = [], []
    for run in windows(lengths, [str(path_of(s["clip"])).lower().endswith(AUDIO) for s in segments]):
        piece = audio[int(starts[run[0]] * RATE):int(starts[run[-1] + 1] * RATE)]
        span = range(first[run[0]], first[run[-1] + 1])
        want = [words[i][1] for i in span]
        for hint in (None, " ".join(segments[i].get("text", "") for i in run)):
            found = [s.text.strip() for s in model.transcribe(piece, language=a.language, initial_prompt=hint, vad_filter=False, temperature=0,
                                                              condition_on_previous_text=False)[0]]
            kept.append({"segments": [segments[i]["id"] for i in run], "hinted": bool(hint), "heard": found})
            hearings.append((span, {span[i]: h for i, h in missed(want, clean(found, spelling)).items()}))
    result = report(words, hearings)
    wav.with_suffix(".json").write_text(json.dumps({"differences": result, "hearings": kept}, ensure_ascii=False, indent=1), encoding="utf-8")
    at = {seg["id"]: t for seg, t in zip(segments, starts)}
    for d in result:
        t = at[d["segment"]]
        print(f"  {d['code']:6} {d['segment']} ({int(t // 60)}:{t % 60:04.1f}) text {d['want']!r}, heard {' / '.join(d['heard']) or '(nothing)'}")
    print(f"listen_cuts: {sum(d['code'] == 'LOST' for d in result)} lost, {sum(d['code'] == 'UNSURE' for d in result)} unsure in "
          f"{len(segments)} segments (build/log/listen.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

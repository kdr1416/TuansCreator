#!/usr/bin/env python3
"""Word-level transcript for the footage-edit profile, using faster-whisper (run on Windows).

    pip install faster-whisper
    python -B -m tools.transcribe --episode <id> --clip V1=source/media/approved-candidates/V1.mp4 [--clip ...]
        [--model large-v3] [--language vi] [--device auto] [--compute-type auto]   (defaults: tools.machine)

Writes episodes/<id>/source/transcript.json (clips are merged, re-running a clip replaces it)
and transcript-review.txt (one line per segment with timecodes) for the human check.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Iterable

from tools import machine

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def add_cuda_dlls() -> None:
    """ctranslate2 looks for cublas64_12.dll on PATH; pip puts it in site-packages/nvidia/*/bin,
    and torch built for CUDA carries its own copy in torch/lib."""
    if sys.platform != "win32":
        return
    site = Path(sys.prefix) / "Lib/site-packages"
    for folder in [*site.glob("nvidia/*/bin")] or [*site.glob("torch/lib")]:
        os.add_dll_directory(str(folder))
        os.environ["PATH"] = str(folder) + os.pathsep + os.environ.get("PATH", "")


def load_whisper(model: str | None = None, device: str | None = None, compute_type: str | None = None) -> Any:
    """None = this computer's setting (tools.machine)."""
    here = machine.load()
    add_cuda_dlls()
    from faster_whisper import WhisperModel
    return WhisperModel(model or here["whisper_model"], device=device or here["device"],
                        compute_type=compute_type or here["compute_type"])


def words_from_segments(segments: Iterable[Any]) -> tuple[list[dict], list[dict]]:
    """Convert faster-whisper segments (with word_timestamps=True) to plain JSON rows."""
    words, lines = [], []
    for seg in segments:
        lines.append({"start": round(float(seg.start), 3), "end": round(float(seg.end), 3), "text": str(seg.text).strip()})
        for w in getattr(seg, "words", None) or []:
            words.append({"word": str(w.word), "start": round(float(w.start), 3), "end": round(float(w.end), 3),
                          "prob": round(float(getattr(w, "probability", 0.0)), 3)})
    return words, lines


def timecode(seconds: float) -> str:
    minutes, sec = divmod(max(0.0, seconds), 60)
    return f"{int(minutes):02d}:{sec:06.3f}"


def transcribe_clip(model: Any, media: Path, language: str) -> dict:
    segments, info = model.transcribe(str(media), language=language, word_timestamps=True,
                                      vad_filter=True, beam_size=5)
    words, lines = words_from_segments(segments)  # the generator runs the model here
    return {"duration": round(float(info.duration), 3), "language": info.language, "words": words, "lines": lines}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode", required=True)
    parser.add_argument("--clip", action="append", required=True, metavar="ID=PATH",
                        help="Asset ID and media path relative to the episode folder")
    parser.add_argument("--model", default=machine.load()["whisper_model"])
    parser.add_argument("--language", default="vi")
    parser.add_argument("--device", default=None)
    parser.add_argument("--compute-type", default=None)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    episode = ROOT / "episodes" / args.episode
    clips = {}
    for item in args.clip:
        clip_id, _, rel = item.partition("=")
        media = episode / rel
        if not clip_id or not rel or not media.is_file():
            parser.error(f"--clip {item!r}: expected ID=PATH to an existing file under {episode}")
        clips[clip_id] = (rel.replace("\\", "/"), media)

    try:
        model = load_whisper(args.model, args.device, args.compute_type)
    except ImportError:
        print("faster-whisper is not installed: pip install faster-whisper", file=sys.stderr)
        return 1

    out = episode / "source" / "transcript.json"
    data = json.loads(out.read_text(encoding="utf-8-sig")) if out.is_file() else {}
    data.setdefault("clips", {})
    data.update(tool="faster-whisper", model=args.model, language=args.language)
    for clip_id, (rel, media) in clips.items():
        print(f"{clip_id}: transcribing {rel} …")
        result = transcribe_clip(model, media, args.language)
        data["clips"][clip_id] = {"media": rel, "sha256": sha256(media), **result}
        print(f"{clip_id}: {len(result['words'])} words, {result['duration']}s")
    review = []
    for clip_id, clip in sorted(data["clips"].items()):
        review.append(f"# {clip_id} · {clip.get('media')} · {clip.get('duration')}s")
        review += [f"[{timecode(l['start'])} → {timecode(l['end'])}] {l['text']}" for l in clip.get("lines", [])]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out.parent / "transcript-review.txt").write_text("\n".join(review) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}. Review names, terms, numbers and units before approving.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

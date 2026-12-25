#!/usr/bin/env python3
"""Re-time transcript words by CTC forced alignment on the clip audio (Vietnamese wav2vec2 or MMS_FA).

    .venv/Scripts/python -B -m tools.align_words --episode <id> [--model vi|mms] [--out source/transcript-aligned.json]

Whisper word times come from attention and drift (often 0.2-0.5 s). This keeps the transcript text and
re-times the words of each cut segment (edit.json in/out, which the Owner set on word boundaries) against
the audio, using the caption's shown form for renamed words. Output has the transcript.json schema (words split one per entry),
with the Whisper times kept as asr_start/asr_end and a per-word align score (mean token prob, 0-1).
Models are cached in .venv (hf-cache, torch-hub). Point edit.json "transcript" at the output to use it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SR = 16000
PAD_SEC = float(os.environ.get("ALIGN_PAD", 0.0))   # audio beyond the approved cut (0: cuts sit on word edges)
EDGE_STAR = os.environ.get("ALIGN_STAR", "0") == "1"  # let unscripted sound at the edges go unmatched

_DIGITS = "không một hai ba bốn năm sáu bảy tám chín".split()


def vi_number(n: int) -> str:
    """Spoken Vietnamese for 0..999999 (enough for clinic talk: 2 tuần, 340, 10 ngày)."""
    if n < 10:
        return _DIGITS[n]
    if n < 100:
        tens, unit = divmod(n, 10)
        head = "mười" if tens == 1 else f"{_DIGITS[tens]} mươi"
        tail = "" if unit == 0 else " mốt" if unit == 1 and tens > 1 else " lăm" if unit == 5 else f" {_DIGITS[unit]}"
        return head + tail
    if n < 1000:
        hund, rest = divmod(n, 100)
        tail = "" if rest == 0 else f" lẻ {_DIGITS[rest]}" if rest < 10 else f" {vi_number(rest)}"
        return f"{_DIGITS[hund]} trăm{tail}"
    thou, rest = divmod(n, 1000)
    return f"{vi_number(thou)} nghìn" + ("" if rest == 0 else f" {vi_number(rest)}")


def romanize(word: str) -> str:
    """Vietnamese word -> MMS_FA alphabet (a-z and '): strip tones/marks, đ -> d, digits spoken."""
    word = re.sub(r"\d+", lambda m: " " + vi_number(int(m.group())) + " ", word.lower())
    word = unicodedata.normalize("NFD", word.replace("đ", "d"))
    word = "".join(ch for ch in word if not unicodedata.combining(ch))
    return re.sub(r"[^a-z' ]", "", word)


def spoken_words(seg: dict, words: list[dict]) -> list[tuple[dict, str]]:
    """Pair each transcript word of a segment with what is said: the caption's shown form when the card
    renames it ("lầu=lồi"), else the ASR word (fillers, stutters). Mirrors build_edit.align_cards."""
    from tools.plan_edit import _canon, split_cards
    shown: dict[int, str] = {}
    i = 0
    cards, _ = split_cards(seg.get("captions") or [])
    for token in (t for card in cards for t in card.replace("*", "").split()):
        asr, _, alias = token.partition("=")
        while i < len(words) and _canon(words[i]["word"]) != _canon(asr):
            i += 1
        if i == len(words):
            break
        shown[i] = alias if "=" in token else words[i]["word"]  # "không" on a card is said "hông"
        i += 1
    return [(w, shown.get(k, w["word"])) for k, w in enumerate(words)]


class MmsAligner:
    """torchaudio MMS_FA: multilingual, romanized (tones dropped). Cached in .venv/torch-hub."""
    name = "torchaudio MMS_FA"

    def __init__(self, device: str):
        os.environ.setdefault("TORCH_HOME", str(ROOT / ".venv" / "torch-hub"))
        from torchaudio.pipelines import MMS_FA
        self.model = MMS_FA.get_model(with_star=True).to(device)
        self.labels = {c: i for i, c in enumerate(MMS_FA.get_labels(star="*"))}
        self.blank, self.sep, self.star = 0, None, self.labels["*"]

    def tokens(self, word: str) -> list[list[int]]:
        return [[self.labels[c] for c in part] for part in romanize(word).split()]

    def emit(self, wave):
        return self.model(wave)[0]


class VietAligner:
    """dragonSwing/wav2vec2-base-vietnamese (Apache-2.0): Vietnamese letters with tones. Cached in .venv/hf-cache."""
    name = "wav2vec2-base-vietnamese (dragonSwing)"
    REPO = "dragonSwing/wav2vec2-base-vietnamese"

    def __init__(self, device: str):
        os.environ.setdefault("HF_HOME", str(ROOT / ".venv" / "hf-cache"))
        from huggingface_hub import snapshot_download
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
        path = snapshot_download(self.REPO, allow_patterns=["*.json", "model.safetensors"])
        self.model = Wav2Vec2ForCTC.from_pretrained(path).to(device).eval()
        self.vocab = Wav2Vec2Processor.from_pretrained(path).tokenizer.get_vocab()
        self.blank, self.sep, self.star = self.vocab["<pad>"], self.vocab["|"], None

    def tokens(self, word: str) -> list[list[int]]:
        word = re.sub(r"\d+", lambda m: " " + vi_number(int(m.group())) + " ", word.lower())
        word = unicodedata.normalize("NFC", word)
        return [[self.vocab[c] for c in part if c in self.vocab] for part in word.split()]

    def emit(self, wave):
        import torch
        wave = (wave - wave.mean()) / (wave.std() + 1e-7)  # the processor's normalisation
        return torch.log_softmax(self.model(wave).logits, dim=-1)


def align_segment(pairs: list[tuple[dict, str]], audio, lo: float, hi: float, aligner, device: str) -> None:
    """Re-time the words of one cut segment inside its approved in/out window (in place)."""
    if not pairs:  # silent segment (text "")
        return
    import torch
    import torchaudio.functional as F

    tokens, owner = ([aligner.star], [None]) if EDGE_STAR and aligner.star is not None else ([], [])
    for k, (_, said) in enumerate(pairs):
        for part in filter(None, aligner.tokens(said)):
            if aligner.sep is not None and tokens:
                tokens.append(aligner.sep)
                owner.append(None)
            tokens += part
            owner += [k] * len(part)
    if EDGE_STAR and aligner.star is not None:
        tokens.append(aligner.star)
        owner.append(None)
    a, b = max(0.0, lo - PAD_SEC), min(len(audio) / SR, hi + PAD_SEC)
    wave = torch.from_numpy(audio[int(a * SR):int(b * SR)].copy()).unsqueeze(0).to(device)
    with torch.inference_mode():
        emission = aligner.emit(wave)
    stride = wave.shape[1] / emission.shape[1] / SR
    path, scores = F.forced_align(emission, torch.tensor([tokens], dtype=torch.int32, device=device),
                                  blank=aligner.blank)
    spans: dict[int, list] = {}
    for span, who in zip(F.merge_tokens(path[0], scores[0].exp()), owner):
        if who is not None:
            spans.setdefault(who, []).append(span)
    prev_end = lo
    for k, (w, _) in enumerate(pairs):
        got = spans.get(k)
        if got:
            start, end = a + got[0].start * stride, a + got[-1].end * stride
            w["align_score"] = round(sum(s.score for s in got) / len(got), 3)
        else:  # nothing to say (empty alias): sits at the end of the previous word
            start = end = prev_end
            w["align_score"] = None
        w["start"], w["end"] = round(min(max(start, lo), hi), 3), round(min(max(end, lo), hi), 3)
        prev_end = w["end"]


def load_audio(media: Path):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode", required=True)
    parser.add_argument("--out", default="source/transcript-aligned.json")
    parser.add_argument("--model", choices=("vi", "mms"), default="vi")
    args = parser.parse_args(argv)
    episode = ROOT / "episodes" / args.episode
    edit = json.loads((episode / "edit.json").read_text(encoding="utf-8-sig"))
    src_path = episode / "source" / "transcript.json"
    data = json.loads(src_path.read_text(encoding="utf-8-sig"))
    clips = sorted({s["clip"] for s in edit["segments"]})

    import torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    aligner = (VietAligner if args.model == "vi" else MmsAligner)(device)
    from tools.build_edit import split_words
    audio: dict = {}
    for cid in clips:
        clip = data["clips"][cid]
        clip["words"] = [{**w, "asr_start": w["start"], "asr_end": w["end"]} for w in split_words(clip["words"])]
    for seg in edit["segments"]:
        if seg["clip"] not in clips:
            continue
        clip = data["clips"][seg["clip"]]
        if seg["clip"] not in audio:
            audio[seg["clip"]] = load_audio(episode / clip["media"])
        lo, hi = float(seg["in"]), float(seg["out"])
        words = [w for w in clip["words"] if w["asr_start"] >= lo - 0.04 and w["asr_end"] <= hi + 0.04]  # = build_edit
        align_segment(spoken_words(seg, words), audio[seg["clip"]], lo, hi, aligner, device)
        low = [w["word"].strip() for w in words if (w.get("align_score") or 1) < 0.2]
        moved = max((abs(w["start"] - w["asr_start"]) for w in words), default=0)
        print(f"{seg['id']}: {len(words)} words, max shift {moved:.2f}s, low score: {' '.join(low) or '-'}")
    data.update(aligner=aligner.name, aligned_from="source/transcript.json")
    out = episode / args.out
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

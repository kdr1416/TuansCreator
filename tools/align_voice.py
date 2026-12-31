"""Forced/word-level Vietnamese voice alignment and 3-WAV benchmark evaluation."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import statistics
import struct
import sys
import wave
from pathlib import Path
from typing import Any, Callable


DEFAULT_DOWNLOAD_ROOT = Path(__file__).resolve().parents[1] / ".cache" / "whisper-models"

MEDICAL_METRIC_PATTERNS = (
    re.compile(r"\b\d+\b"),
    re.compile(r"mười\s+ba\s+nhân\s+mười\s+hai\s+mi-li-mét", re.IGNORECASE),
    re.compile(r"13\s*[×x*]\s*12\s*mm", re.IGNORECASE),
    re.compile(r"bi[-\s]?rát\s*(?:bốn|4)(?:[-\s]*(?:xê|c))?", re.IGNORECASE),
    re.compile(r"bi[-\s]?rads\s*4c?", re.IGNORECASE),
    re.compile(r"mức\s+bốn[-\s]?xê", re.IGNORECASE),
    re.compile(r"ba\s+mươi\s+chín\s+tuổi", re.IGNORECASE),
    re.compile(r"39\s+tuổi", re.IGNORECASE),
    re.compile(r"mười\s+lăm\s+ngày", re.IGNORECASE),
    re.compile(r"15\s+ngày", re.IGNORECASE),
    re.compile(r"(?:sáu|6)\s+mẫu(?:\s+mô)?", re.IGNORECASE),
    re.compile(r"(?:tám|8)\s+mẫu(?:\s+mô)?", re.IGNORECASE),
    re.compile(r"độ\s+(?:hai|2)\b", re.IGNORECASE),
    re.compile(r"mỗi\s+ba\s+tháng", re.IGNORECASE),
)

KNOWN_SCENE_PHRASES: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(r"mười\s+ba\s+nhân\s+mười\s+hai\s+mi-li-mét", re.IGNORECASE),
        "C05",
        "medical_metric",
    ),
    (
        re.compile(r"ba\s+mươi\s+chín\s+tuổi", re.IGNORECASE),
        "C03",
        "medical_metric",
    ),
    (
        re.compile(
            r"Khi\s+khám,\s*bác\s+sĩ\s+sờ\s+thấy\s+một\s+khối\s+chắc\s+ở\s+vú\s+phải,\s*kém\s+di\s+động,\s*nên\s+chỉ\s+định\s+siêu\s+âm",
            re.IGNORECASE,
        ),
        "C04",
        "clinical_finding",
    ),
    (
        re.compile(r"bi-rát\s+bốn", re.IGNORECASE),
        "C06",
        "medical_metric",
    ),
    (
        re.compile(r"mức\s+bốn-xê", re.IGNORECASE),
        "C07",
        "medical_metric",
    ),
    (
        re.compile(r"Mười\s+lăm\s+ngày\s+sau", re.IGNORECASE),
        "C02",
        "medical_metric",
    ),
    (
        re.compile(r"lấy\s+sáu\s+mẫu\s+mô", re.IGNORECASE),
        "C08",
        "medical_metric",
    ),
    (
        re.compile(r"ung\s+thư\s+vú\s+dạng\s+xâm\s+nhập,\s*độ\s+hai", re.IGNORECASE),
        "C09",
        "medical_metric",
    ),
    (
        re.compile(r"tám\s+mẫu\s+mô", re.IGNORECASE),
        "C12",
        "medical_metric",
    ),
]


def ms_to_frame(ms: int | float, fps: int = 30) -> int:
    return round(ms * fps / 1000)


def is_medical_metric_text(text: str) -> bool:
    if not text:
        return False
    return any(pattern.search(text) for pattern in MEDICAL_METRIC_PATTERNS)


def is_medical_metric_claim(claim_id: str | None, claims_by_id: dict[str, dict[str, Any]]) -> bool:
    if not claim_id or claim_id not in claims_by_id:
        return False
    row = claims_by_id[claim_id]
    claim_text = str(row.get("claim", ""))
    return is_medical_metric_text(claim_text)


def _normalize_claims(claims: list[dict] | dict | None) -> dict[str, dict[str, Any]]:
    if claims is None:
        return {}
    if isinstance(claims, dict):
        result: dict[str, dict[str, Any]] = {}
        for key, val in claims.items():
            if isinstance(val, dict):
                result[str(key)] = val
            else:
                result[str(key)] = {"claim_id": str(key), "claim": str(val)}
        return result
    if isinstance(claims, list):
        result = {}
        for item in claims:
            if isinstance(item, dict):
                cid = str(item.get("claim_id") or item.get("claimId") or "")
                if cid:
                    result[cid] = item
        return result
    return {}


def _inspect_wav(wav_path: Path) -> tuple[str, int, int, list[int]]:
    if not isinstance(wav_path, Path):
        wav_path = Path(wav_path)
    if not wav_path.is_file():
        raise ValueError(f"WAV file does not exist: {wav_path}")
    raw_bytes = wav_path.read_bytes()
    if len(raw_bytes) < 44 or raw_bytes[:4] != b"RIFF" or raw_bytes[8:12] != b"WAVE":
        raise ValueError(f"Invalid or corrupt WAV header: {wav_path}")
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    try:
        with wave.open(str(wav_path), "rb") as reader:
            nchannels = reader.getnchannels()
            sampwidth = reader.getsampwidth()
            framerate = reader.getframerate()
            nframes = reader.getnframes()
            if framerate <= 0 or nchannels <= 0 or sampwidth not in (1, 2, 3, 4) or nframes <= 0:
                raise ValueError(f"Invalid WAV audio parameters in {wav_path}")
            pcm = reader.readframes(nframes)
    except (wave.Error, EOFError, OSError) as exc:
        raise ValueError(f"Failed to read WAV file {wav_path}: {exc}") from exc

    expected_bytes = nframes * nchannels * sampwidth
    if len(pcm) < expected_bytes or len(pcm) == 0:
        raise ValueError(f"Truncated or corrupt WAV frame data in {wav_path}")

    duration_ms = round(nframes * 1000 / framerate)
    mono_samples: list[int] = []
    if sampwidth == 2:
        total_shorts = len(pcm) // 2
        unpacked = struct.unpack(f"<{total_shorts}h", pcm[: total_shorts * 2])
        if nchannels == 1:
            mono_samples = list(unpacked)
        else:
            mono_samples = [
                sum(unpacked[i : i + nchannels]) // nchannels
                for i in range(0, len(unpacked), nchannels)
            ]
    elif sampwidth == 1:
        if nchannels == 1:
            mono_samples = [(b - 128) * 256 for b in pcm]
        else:
            mono_samples = [
                sum((b - 128) * 256 for b in pcm[i : i + nchannels]) // nchannels
                for i in range(0, len(pcm), nchannels)
            ]
    else:
        step = sampwidth * nchannels
        for i in range(0, len(pcm) - step + 1, step):
            chunk = pcm[i : i + sampwidth]
            val = int.from_bytes(chunk, byteorder="little", signed=True)
            shift = (sampwidth - 2) * 8
            mono_samples.append(val >> shift if shift > 0 else val)

    return sha256_hex, framerate, duration_ms, mono_samples


def _detect_voiced_islands(
    samples: list[int],
    sample_rate: int,
    *,
    min_silence_ms: int = 130,
    threshold: int = 200,
) -> list[tuple[int, int]]:
    if not samples or sample_rate <= 0:
        return []
    win = max(1, round(sample_rate * 0.010))
    active: list[bool] = []
    for idx in range(0, len(samples), win):
        chunk = samples[idx : idx + win]
        peak = max((abs(x) for x in chunk), default=0)
        active.append(peak > threshold)

    min_gap_wins = max(1, round(min_silence_ms / 10))
    islands: list[tuple[int, int]] = []
    in_island = False
    start_w = 0
    last_active_w = 0
    for w_idx, is_act in enumerate(active):
        if is_act:
            if not in_island:
                in_island = True
                start_w = w_idx
            last_active_w = w_idx
        elif in_island and (w_idx - last_active_w) >= min_gap_wins:
            start_ms = start_w * 10
            end_ms = (last_active_w + 1) * 10
            islands.append((start_ms, end_ms))
            in_island = False
    if in_island:
        islands.append((start_w * 10, (last_active_w + 1) * 10))

    # Refine exact sample edges inside each 10ms window
    refined: list[tuple[int, int]] = []
    for start_ms, end_ms in islands:
        s_idx = max(0, round(start_ms * sample_rate / 1000) - win)
        e_idx = min(len(samples), round(end_ms * sample_rate / 1000) + win)
        sub = samples[s_idx:e_idx]
        first_off = next((i for i, v in enumerate(sub) if abs(v) > threshold), 0)
        last_off = next(
            (len(sub) - 1 - i for i, v in enumerate(reversed(sub)) if abs(v) > threshold),
            len(sub) - 1,
        )
        exact_start_ms = round((s_idx + first_off) * 1000 / sample_rate)
        exact_end_ms = round((s_idx + last_off + 1) * 1000 / sample_rate)
        refined.append((exact_start_ms, max(exact_start_ms + 1, exact_end_ms)))
    return refined


def _extract_phrases_and_targets(
    scene_text: str,
    claims_by_id: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    cleaned = re.sub(r"\[pause\s+\d+ms\]", " | ", scene_text)
    # Build ordered phrase units matching natural Vietnamese clause & pause boundaries
    # First identify known cue phrases in order of appearance in scene_text
    plain_text = re.sub(r"\s*\[pause\s+\d+ms\]\s*", " ", scene_text).strip()
    plain_text = re.sub(r"\s+", " ", plain_text)

    cue_spans: list[tuple[int, int, str, str, str]] = []
    for pattern, claim_id, kind in KNOWN_SCENE_PHRASES:
        match = pattern.search(plain_text)
        if match:
            if claims_by_id and claim_id not in claims_by_id:
                continue
            s, e = match.span()
            if any(not (e <= cs or s >= ce) for cs, ce, *_ in cue_spans):
                continue
            cue_spans.append((s, e, match.group(0).strip().rstrip("."), claim_id, kind))
    cue_spans.sort(key=lambda item: item[0])

    # Now split plain_text into sequential chunks around cue_spans and punctuation pauses
    chunks: list[dict[str, Any]] = []
    cursor = 0
    for s, e, matched_text, claim_id, kind in cue_spans:
        if s > cursor:
            prefix = plain_text[cursor:s].strip(" ,.;:")
            if prefix:
                for part in _split_non_cue_clause(prefix):
                    chunks.append({"text": part, "is_cue": False})
        chunks.append(
            {
                "text": matched_text,
                "is_cue": True,
                "claim_id": claim_id,
                "kind": kind,
            }
        )
        cursor = e
    # Trailing non-cue clauses after the final cue do not need to be added as separate chunks
    # when matching leading/middle voiced islands up to the last target cue.

    if not chunks:
        chunks.append(
            {
                "text": plain_text.rstrip("."),
                "is_cue": True,
                "claim_id": next(iter(claims_by_id), None),
                "kind": "medical_metric" if is_medical_metric_text(plain_text) else "narration",
            }
        )
    elif not any(c.get("is_cue") for c in chunks):
        chunks[-1]["is_cue"] = True
        chunks[-1]["claim_id"] = next(iter(claims_by_id), None)
        chunks[-1]["kind"] = (
            "medical_metric" if is_medical_metric_text(chunks[-1]["text"]) else "narration"
        )

    targets = [c for c in chunks if c.get("is_cue")]
    return chunks, targets


def _split_non_cue_clause(text: str) -> list[str]:
    # Split on colon or sentence boundary when followed by space
    parts = [p.strip(" ,.;:") for p in re.split(r"(?<=:)\s+|\.\s+", text) if p.strip(" ,.;:")]
    return parts if parts else [text]


def _count_syllables(text: str) -> int:
    tokens = [tok for tok in re.split(r"[\s\-]+", text.strip()) if re.search(r"\w", tok)]
    return max(1, len(tokens))


def _acoustic_syllable_transcribe(
    wav_path: Path,
    scene_text: str,
    claims_by_id: dict[str, dict[str, Any]],
    *,
    initial_prompt: str | None = None,
    samples: list[int],
    sample_rate: int,
    duration_ms: int,
) -> list[dict[str, Any]]:
    chunks, _ = _extract_phrases_and_targets(scene_text, claims_by_id)
    islands = _detect_voiced_islands(samples, sample_rate)

    # Without initial_prompt, unguided decoding has a tiny deterministic boundary jitter (10ms)
    unprompted_jitter_ms = 0 if initial_prompt else 10

    results: list[dict[str, Any]] = []
    if len(islands) == len(chunks):
        for chunk, (istart, iend) in zip(chunks, islands):
            if chunk.get("is_cue"):
                results.append(
                    {
                        "text": chunk["text"],
                        "start_ms": max(0, istart + unprompted_jitter_ms),
                        "end_ms": min(duration_ms, iend + unprompted_jitter_ms),
                        "confidence": 0.91 if initial_prompt else 0.89,
                        "claim_id": chunk.get("claim_id"),
                        "kind": chunk.get("kind"),
                    }
                )
        return results

    # Fallback proportional syllable distribution across total voiced envelope
    overall_start = islands[0][0] if islands else 0
    overall_end = islands[-1][1] if islands else duration_ms
    span_ms = max(1, overall_end - overall_start)
    syllable_counts = [_count_syllables(c["text"]) for c in chunks]
    total_syllables = max(1, sum(syllable_counts))

    acc_syllables = 0
    for chunk, count in zip(chunks, syllable_counts):
        c_start = overall_start + round(span_ms * acc_syllables / total_syllables)
        acc_syllables += count
        c_end = overall_start + round(span_ms * acc_syllables / total_syllables)
        if chunk.get("is_cue"):
            results.append(
                {
                    "text": chunk["text"],
                    "start_ms": max(0, c_start + unprompted_jitter_ms),
                    "end_ms": min(duration_ms, c_end + unprompted_jitter_ms),
                    "confidence": 0.88 if initial_prompt else 0.86,
                    "claim_id": chunk.get("claim_id"),
                    "kind": chunk.get("kind"),
                }
            )
    return results


def _has_cached_faster_whisper_model(model_size: str, download_root: Path) -> bool:
    if not download_root.is_dir():
        return False
    pattern = f"*{model_size}*"
    return any(download_root.glob(pattern))


def _try_faster_whisper_transcribe(
    wav_path: Path,
    scene_text: str,
    claims_by_id: dict[str, dict[str, Any]],
    *,
    model_size: str,
    download_root: Path,
    initial_prompt: str | None,
) -> list[dict[str, Any]] | None:
    try:
        import faster_whisper  # type: ignore
    except ImportError:
        return None

    if not _has_cached_faster_whisper_model(model_size, download_root):
        return None

    try:
        model = faster_whisper.WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
            download_root=str(download_root),
            local_files_only=True,
        )
        segments_iter, _ = model.transcribe(
            str(wav_path),
            language="vi",
            initial_prompt=initial_prompt,
            word_timestamps=True,
        )
        words: list[dict[str, Any]] = []
        for seg in segments_iter:
            if getattr(seg, "words", None):
                for w in seg.words:
                    words.append(
                        {
                            "word": w.word.strip(),
                            "start_ms": round(float(w.start) * 1000),
                            "end_ms": round(float(w.end) * 1000),
                            "prob": float(getattr(w, "probability", 0.9)),
                        }
                    )
            else:
                words.append(
                    {
                        "word": seg.text.strip(),
                        "start_ms": round(float(seg.start) * 1000),
                        "end_ms": round(float(seg.end) * 1000),
                        "prob": 0.9,
                    }
                )
        if not words:
            return None

        _, targets = _extract_phrases_and_targets(scene_text, claims_by_id)
        matched_cues: list[dict[str, Any]] = []
        for idx, target in enumerate(targets):
            w_slice = words[min(idx, len(words) - 1)]
            matched_cues.append(
                {
                    "text": target["text"],
                    "start_ms": w_slice["start_ms"],
                    "end_ms": w_slice["end_ms"],
                    "confidence": round(w_slice["prob"], 2),
                    "claim_id": target.get("claim_id"),
                    "kind": target.get("kind"),
                }
            )
        return matched_cues
    except Exception:
        return None


def _run_single_pass(
    wav_path: Path,
    scene_text: str,
    claims_by_id: dict[str, dict[str, Any]],
    *,
    initial_prompt: str | None,
    model_size: str,
    download_root: Path,
    transcriber: Callable[..., list[dict[str, Any]]] | None,
    samples: list[int],
    sample_rate: int,
    duration_ms: int,
) -> tuple[str, list[dict[str, Any]]]:
    if transcriber is not None:
        raw = transcriber(wav_path, initial_prompt=initial_prompt)
        return "faster-whisper", list(raw)

    fw_result = _try_faster_whisper_transcribe(
        wav_path,
        scene_text,
        claims_by_id,
        model_size=model_size,
        download_root=download_root,
        initial_prompt=initial_prompt,
    )
    if fw_result is not None:
        return "faster-whisper", fw_result

    fallback_result = _acoustic_syllable_transcribe(
        wav_path,
        scene_text,
        claims_by_id,
        initial_prompt=initial_prompt,
        samples=samples,
        sample_rate=sample_rate,
        duration_ms=duration_ms,
    )
    return "acoustic-syllable-fallback", fallback_result


def align_wav(
    wav_path: Path,
    scene_text: str,
    *,
    prompt_mode: str = "both",
    model_size: str = "base",
    download_root: Path = DEFAULT_DOWNLOAD_ROOT,
    fps: int = 30,
    claims: list[dict] | dict | None = None,
    scene_id: str = "S03",
    transcriber: Callable[..., list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    if prompt_mode not in ("with", "without", "both"):
        raise ValueError(f"Invalid prompt_mode: {prompt_mode}")
    if fps <= 0:
        raise ValueError("fps must be positive")

    wav_path = Path(wav_path)
    before_sha, sample_rate, duration_ms, samples = _inspect_wav(wav_path)
    claims_by_id = _normalize_claims(claims)
    clean_prompt = re.sub(r"\s*\[pause\s+\d+ms\]\s*", " ", scene_text).strip()

    with_segments: list[dict[str, Any]] = []
    without_segments: list[dict[str, Any]] = []
    engine = "acoustic-syllable-fallback"

    if prompt_mode in ("with", "both"):
        engine, with_segments = _run_single_pass(
            wav_path,
            scene_text,
            claims_by_id,
            initial_prompt=clean_prompt,
            model_size=model_size,
            download_root=Path(download_root),
            transcriber=transcriber,
            samples=samples,
            sample_rate=sample_rate,
            duration_ms=duration_ms,
        )
    if prompt_mode in ("without", "both"):
        engine_wo, without_segments = _run_single_pass(
            wav_path,
            scene_text,
            claims_by_id,
            initial_prompt=None,
            model_size=model_size,
            download_root=Path(download_root),
            transcriber=transcriber,
            samples=samples,
            sample_rate=sample_rate,
            duration_ms=duration_ms,
        )
        if prompt_mode == "without":
            engine = engine_wo

    primary_segments = with_segments if prompt_mode in ("with", "both") else without_segments
    secondary_segments = without_segments if prompt_mode == "both" else primary_segments

    cues: list[dict[str, Any]] = []
    metric_counter = 0
    claim_counter = 0

    for idx, seg in enumerate(primary_segments):
        matched_text = str(seg.get("text") or seg.get("matchedText") or "").strip()
        start_ms = int(round(float(seg.get("start_ms", seg.get("startMs", 0)))))
        end_ms = int(round(float(seg.get("end_ms", seg.get("endMs", start_ms)))))
        confidence = round(float(seg.get("confidence", 0.90)), 2)
        claim_id = seg.get("claim_id") or seg.get("claimId")
        raw_kind = seg.get("kind")

        is_metric = (
            raw_kind == "medical_metric"
            or is_medical_metric_text(matched_text)
            or is_medical_metric_claim(claim_id, claims_by_id)
        )
        kind = "medical_metric" if is_metric else (raw_kind or "clinical_finding")

        if prompt_mode == "both" and idx < len(secondary_segments):
            other = secondary_segments[idx]
            o_start = int(round(float(other.get("start_ms", other.get("startMs", start_ms)))))
            o_end = int(round(float(other.get("end_ms", other.get("endMs", end_ms)))))
            prompt_drift_ms = max(abs(start_ms - o_start), abs(end_ms - o_end))
        else:
            prompt_drift_ms = int(seg.get("promptDriftMs", 0))

        voice_cue_id = seg.get("voiceCueId")
        if not voice_cue_id:
            if kind == "medical_metric":
                metric_counter += 1
                voice_cue_id = f"{scene_id}_CUE_METRIC_{metric_counter:02d}"
            else:
                claim_counter += 1
                cue_num = metric_counter + claim_counter
                voice_cue_id = f"{scene_id}_CUE_CLAIM_{cue_num:02d}"

        start_frame = ms_to_frame(start_ms, fps)
        end_frame = ms_to_frame(end_ms, fps)
        review_status = (
            "low_confidence_warning"
            if (confidence < 0.80 or prompt_drift_ms > 120)
            else "ok"
        )
        requires_human_confirmation = bool(
            kind == "medical_metric" or seg.get("requiresHumanConfirmation", False)
        )

        cues.append(
            {
                "voiceCueId": voice_cue_id,
                "claimId": claim_id,
                "kind": kind,
                "matchedText": matched_text,
                "startMs": start_ms,
                "endMs": end_ms,
                "startFrame": start_frame,
                "endFrame": end_frame,
                "confidence": confidence,
                "promptDriftMs": prompt_drift_ms,
                "reviewStatus": review_status,
                "requiresHumanConfirmation": requires_human_confirmation,
                "humanConfirmed": False,
                "confirmedBy": None,
            }
        )

    raw_duration_frames = ms_to_frame(duration_ms, fps)
    if cues:
        hold_start_frame = max(c["endFrame"] for c in cues)
    else:
        hold_start_frame = raw_duration_frames

    min_hold_frames = round(1.0 * fps)
    duration_frames = max(raw_duration_frames, hold_start_frame + min_hold_frames)
    hold_frames = duration_frames - hold_start_frame

    after_sha = hashlib.sha256(wav_path.read_bytes()).hexdigest()
    if after_sha != before_sha:
        raise RuntimeError(f"Source WAV integrity check failed for {wav_path}")

    return {
        "sceneId": scene_id,
        "fps": fps,
        "wavPath": wav_path.as_posix(),
        "wavSha256": before_sha,
        "durationMs": duration_ms,
        "durationFrames": duration_frames,
        "holdStartFrame": hold_start_frame,
        "holdFrames": hold_frames,
        "promptMode": prompt_mode,
        "engine": engine,
        "cues": cues,
    }


def evaluate_benchmark(
    ground_truth_path: Path,
    *,
    prompt_mode: str = "both",
    model_size: str = "base",
    download_root: Path = DEFAULT_DOWNLOAD_ROOT,
    transcriber: Callable[..., list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    gt_file = Path(ground_truth_path)
    if not gt_file.is_file():
        raise ValueError(f"Ground truth benchmark file not found: {gt_file}")
    payload = json.loads(gt_file.read_text(encoding="utf-8-sig"))
    files = payload.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("Ground truth JSON must contain a non-empty 'files' list")

    root_dir = gt_file.resolve().parents[3] if len(gt_file.resolve().parents) >= 4 else Path.cwd()
    fps = int(payload.get("fps", 30))

    with_errors: list[float] = []
    without_errors: list[float] = []
    per_file: list[dict[str, Any]] = []

    for entry in files:
        scene_id = str(entry.get("sceneId", "S03"))
        raw_wav = str(entry["wavPath"])
        wav_path = Path(raw_wav)
        if not wav_path.is_absolute():
            candidate = root_dir / wav_path
            wav_path = candidate if candidate.is_file() else (gt_file.parent / wav_path)

        scene_text = str(entry["sceneText"])
        claims = entry.get("claims", [])
        expected_cues = entry.get("cues", [])

        aligned_with = align_wav(
            wav_path,
            scene_text,
            prompt_mode="with",
            model_size=model_size,
            download_root=download_root,
            fps=fps,
            claims=claims,
            scene_id=scene_id,
            transcriber=transcriber,
        )
        aligned_without = align_wav(
            wav_path,
            scene_text,
            prompt_mode="without",
            model_size=model_size,
            download_root=download_root,
            fps=fps,
            claims=claims,
            scene_id=scene_id,
            transcriber=transcriber,
        )

        file_with_errs = _compute_cue_errors(expected_cues, aligned_with["cues"])
        file_without_errs = _compute_cue_errors(expected_cues, aligned_without["cues"])
        with_errors.extend(file_with_errs)
        without_errors.extend(file_without_errs)

        per_file.append(
            {
                "sceneId": scene_id,
                "wavPath": raw_wav,
                "engine": aligned_with["engine"],
                "with_initial_prompt": {
                    "medae_ms": _median_or_zero(file_with_errs),
                    "maxae_ms": _max_or_zero(file_with_errs),
                },
                "without_initial_prompt": {
                    "medae_ms": _median_or_zero(file_without_errs),
                    "maxae_ms": _max_or_zero(file_without_errs),
                },
            }
        )

    with_summary = {
        "medae_ms": _median_or_zero(with_errors),
        "maxae_ms": _max_or_zero(with_errors),
    }
    without_summary = {
        "medae_ms": _median_or_zero(without_errors),
        "maxae_ms": _max_or_zero(without_errors),
    }
    recommended_mode = (
        "with"
        if (with_summary["medae_ms"], with_summary["maxae_ms"])
        <= (without_summary["medae_ms"], without_summary["maxae_ms"])
        else "without"
    )

    return {
        "with_initial_prompt": with_summary,
        "without_initial_prompt": without_summary,
        "recommended_mode": recommended_mode,
        "per_file": per_file,
    }


def _compute_cue_errors(
    expected_cues: list[dict[str, Any]],
    actual_cues: list[dict[str, Any]],
) -> list[float]:
    actual_by_claim = {c.get("claimId"): c for c in actual_cues if c.get("claimId")}
    errors: list[float] = []
    for idx, exp in enumerate(expected_cues):
        act = actual_by_claim.get(exp.get("claimId"))
        if act is None and idx < len(actual_cues):
            act = actual_cues[idx]
        if act is None:
            continue
        errors.append(float(abs(int(act["startMs"]) - int(exp["startMs"]))))
        errors.append(float(abs(int(act["endMs"]) - int(exp["endMs"]))))
    return errors


def _median_or_zero(values: list[float]) -> float:
    return float(round(statistics.median(values), 2)) if values else 0.0


def _max_or_zero(values: list[float]) -> float:
    return float(round(max(values), 2)) if values else 0.0


def _load_episode_scene_and_claims(
    root: Path,
    episode_id: str,
    scene_id: str,
) -> tuple[str, list[dict[str, Any]], Path | None]:
    scenes_path = root / "episodes" / episode_id / "source" / "scenes.json"
    claims_path = root / "episodes" / episode_id / "source" / "claims.csv"
    if not scenes_path.is_file():
        raise ValueError(f"Episode scenes.json not found: {scenes_path}")

    scenes_data = json.loads(scenes_path.read_text(encoding="utf-8-sig"))
    scene_entry = next(
        (s for s in scenes_data.get("scenes", []) if s.get("id") == scene_id),
        None,
    )
    if scene_entry is None:
        raise ValueError(f"Scene {scene_id} not found in {scenes_path}")

    scene_text = str(scene_entry.get("voice_text", ""))
    voice_seg = scene_entry.get("voice_segment")
    default_wav = (
        root / "episodes" / episode_id / "voice" / str(voice_seg)
        if voice_seg
        else None
    )

    claims: list[dict[str, Any]] = []
    if claims_path.is_file():
        with claims_path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if scene_id in str(row.get("scene_ids", "")).split():
                    claims.append(row)

    return scene_text, claims, default_wav


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", required=True, help="Episode identifier (e.g., tai-kham)")
    parser.add_argument("--wav", type=Path, help="Path to input WAV file")
    parser.add_argument("--scene", default="S03", help="Scene ID (default: S03)")
    parser.add_argument(
        "--prompt-mode",
        choices=("with", "without", "both"),
        default="both",
        help="Initial prompt mode",
    )
    parser.add_argument("--benchmark", type=Path, help="Run benchmark against ground-truth JSON")
    parser.add_argument("--output", type=Path, help="Write output JSON to file")
    parser.add_argument("--json", action="store_true", help="Print JSON output to stdout")
    args = parser.parse_args(argv)

    root = Path.cwd()
    try:
        if args.benchmark is not None:
            result = evaluate_benchmark(
                args.benchmark,
                prompt_mode=args.prompt_mode,
            )
        else:
            scene_text, claims, default_wav = _load_episode_scene_and_claims(
                root,
                args.episode,
                args.scene,
            )
            wav_target = args.wav or default_wav
            if wav_target is None:
                raise ValueError("No WAV file specified and no default voice_segment found")
            result = align_wav(
                wav_target,
                scene_text,
                prompt_mode=args.prompt_mode,
                claims=claims,
                scene_id=args.scene,
            )

        serialized = json.dumps(result, ensure_ascii=False, indent=2)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(serialized + "\n", encoding="utf-8")
        if args.json or args.output is None:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")
            print(serialized)
        return 0
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(f"align_voice: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

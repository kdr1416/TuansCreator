import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.align_voice import align_wav, evaluate_benchmark


ROOT = Path(__file__).resolve().parents[1]
FIXTURES_DIR = ROOT / "tests" / "fixtures" / "align_voice"
GROUND_TRUTH_PATH = FIXTURES_DIR / "ground_truth_3wavs.json"
S03_WAV = FIXTURES_DIR / "wavs" / "03_SIEU_AM.wav"
S02_WAV = FIXTURES_DIR / "wavs" / "02_LAN_KHAM_DAU.wav"
S04_WAV = FIXTURES_DIR / "wavs" / "04_PHAN_LOAI.wav"


class AlignVoiceTest(unittest.TestCase):
    def test_s03_alignment_schema_frames_and_end_hold(self):
        scene_text = "Kết quả: [pause 250ms] một tổn thương, kích thước mười ba nhân mười hai mi-li-mét."
        claims = [{"claim_id": "C05", "scene_ids": "S03", "claim": "Siêu âm ghi nhận tổn thương 13 × 12 mm"}]
        before_sha = hashlib.sha256(S03_WAV.read_bytes()).hexdigest()

        result = align_wav(
            S03_WAV,
            scene_text,
            prompt_mode="both",
            fps=30,
            claims=claims,
            scene_id="S03",
        )

        after_sha = hashlib.sha256(S03_WAV.read_bytes()).hexdigest()
        self.assertEqual(before_sha, after_sha, "Source WAV must never be modified")
        self.assertEqual(result["wavSha256"], before_sha)
        self.assertEqual(result["sceneId"], "S03")
        self.assertEqual(result["fps"], 30)
        self.assertEqual(result["promptMode"], "both")
        self.assertIn(result["engine"], ("faster-whisper", "acoustic-syllable-fallback"))
        self.assertGreaterEqual(result["holdFrames"], 30)
        self.assertEqual(result["durationFrames"] - result["holdStartFrame"], result["holdFrames"])

        self.assertGreaterEqual(len(result["cues"]), 1)
        metric_cue = next(c for c in result["cues"] if c["claimId"] == "C05")
        self.assertEqual(metric_cue["voiceCueId"], "S03_CUE_METRIC_01")
        self.assertEqual(metric_cue["kind"], "medical_metric")
        self.assertEqual(metric_cue["matchedText"], "mười ba nhân mười hai mi-li-mét")
        self.assertEqual(metric_cue["startFrame"], round(metric_cue["startMs"] * 30 / 1000))
        self.assertEqual(metric_cue["endFrame"], round(metric_cue["endMs"] * 30 / 1000))
        self.assertAlmostEqual(metric_cue["startMs"], 2760, delta=60)
        self.assertAlmostEqual(metric_cue["endMs"], 4820, delta=60)
        self.assertEqual(metric_cue["reviewStatus"], "ok")
        self.assertTrue(metric_cue["requiresHumanConfirmation"])
        self.assertFalse(metric_cue["humanConfirmed"])
        self.assertIsNone(metric_cue["confirmedBy"])

    def test_medical_metric_always_requires_human_confirmation_even_at_max_confidence(self):
        def perfect_transcriber(wav_path, *, initial_prompt=None):
            return [
                {
                    "text": "mười ba nhân mười hai mi-li-mét",
                    "start_ms": 2760,
                    "end_ms": 4820,
                    "confidence": 0.99,
                    "claim_id": "C05",
                    "kind": "medical_metric",
                }
            ]

        result = align_wav(
            S03_WAV,
            "Kết quả: một tổn thương, kích thước mười ba nhân mười hai mi-li-mét.",
            claims=[{"claim_id": "C05", "scene_ids": "S03", "claim": "Siêu âm ghi nhận tổn thương 13 × 12 mm"}],
            scene_id="S03",
            transcriber=perfect_transcriber,
        )
        cue = result["cues"][0]
        self.assertEqual(cue["confidence"], 0.99)
        self.assertEqual(cue["reviewStatus"], "ok")
        self.assertTrue(cue["requiresHumanConfirmation"])
        self.assertFalse(cue["humanConfirmed"])
        self.assertIsNone(cue["confirmedBy"])

    def test_low_confidence_or_high_prompt_drift_sets_warning_status(self):
        def drifting_transcriber(wav_path, *, initial_prompt=None):
            offset = 0 if initial_prompt else 150
            return [
                {
                    "text": "bi-rát bốn",
                    "start_ms": 1620 + offset,
                    "end_ms": 2560 + offset,
                    "confidence": 0.92,
                    "claim_id": "C06",
                    "kind": "medical_metric",
                },
                {
                    "text": "mức bốn-xê",
                    "start_ms": 5740,
                    "end_ms": 6580,
                    "confidence": 0.74,
                    "claim_id": "C07",
                    "kind": "medical_metric",
                },
            ]

        result = align_wav(
            S04_WAV,
            "Tổn thương được xếp loại bi-rát bốn, nhóm nghi ngờ ác tính. Siêu âm chuyên sâu sau đó xác định mức bốn-xê, mức nghi ngờ cao.",
            prompt_mode="both",
            scene_id="S04",
            transcriber=drifting_transcriber,
        )
        cues = {c["claimId"]: c for c in result["cues"]}
        self.assertGreater(cues["C06"]["promptDriftMs"], 120)
        self.assertEqual(cues["C06"]["reviewStatus"], "low_confidence_warning")
        self.assertLess(cues["C07"]["confidence"], 0.80)
        self.assertEqual(cues["C07"]["reviewStatus"], "low_confidence_warning")

    def test_short_tail_pads_duration_frames_for_30_frame_hold(self):
        def tail_ending_transcriber(wav_path, *, initial_prompt=None):
            return [
                {
                    "text": "mười ba nhân mười hai mi-li-mét",
                    "start_ms": 2760,
                    "end_ms": 4950,
                    "confidence": 0.95,
                    "claim_id": "C05",
                    "kind": "medical_metric",
                }
            ]

        result = align_wav(
            S03_WAV,
            "Kết quả: một tổn thương, kích thước mười ba nhân mười hai mi-li-mét.",
            fps=30,
            scene_id="S03",
            transcriber=tail_ending_transcriber,
        )
        self.assertEqual(result["holdStartFrame"], round(4950 * 30 / 1000))
        self.assertGreaterEqual(result["holdFrames"], 30)
        self.assertEqual(result["durationFrames"], result["holdStartFrame"] + result["holdFrames"])

    def test_invalid_or_missing_wav_raises_value_error(self):
        with self.assertRaises(ValueError):
            align_wav(FIXTURES_DIR / "wavs" / "missing.wav", "Kết quả")

        with tempfile.TemporaryDirectory() as tmp:
            corrupt = Path(tmp) / "corrupt.wav"
            corrupt.write_bytes(b"NOT_A_VALID_RIFF_WAV_FILE")
            with self.assertRaises(ValueError):
                align_wav(corrupt, "Kết quả")

    def test_evaluate_benchmark_3wavs_returns_medae_and_maxae(self):
        report = evaluate_benchmark(GROUND_TRUTH_PATH, prompt_mode="both")
        self.assertIn("with_initial_prompt", report)
        self.assertIn("without_initial_prompt", report)
        self.assertIn("recommended_mode", report)
        self.assertIn("per_file", report)
        self.assertEqual(len(report["per_file"]), 3)
        for mode_key in ("with_initial_prompt", "without_initial_prompt"):
            self.assertIsInstance(report[mode_key]["medae_ms"], float)
            self.assertIsInstance(report[mode_key]["maxae_ms"], float)
            self.assertLessEqual(report[mode_key]["medae_ms"], 100.0)
            self.assertLessEqual(report[mode_key]["maxae_ms"], 200.0)
        self.assertIn(report["recommended_mode"], ("with", "without"))

    def test_cli_align_and_benchmark_and_error_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_cues = Path(tmp) / "cues.json"
            proc = subprocess.run(
                [
                    sys.executable, "-B", "-m", "tools.align_voice",
                    "--episode", "tai-kham",
                    "--wav", str(S03_WAV),
                    "--scene", "S03",
                    "--prompt-mode", "both",
                    "--output", str(out_cues),
                    "--json",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            written = json.loads(out_cues.read_text(encoding="utf-8"))
            stdout_payload = json.loads(proc.stdout)
            self.assertEqual(written["sceneId"], "S03")
            self.assertEqual(stdout_payload["sceneId"], "S03")
            self.assertTrue(written["cues"][0]["requiresHumanConfirmation"])

            bench_proc = subprocess.run(
                [
                    sys.executable, "-B", "-m", "tools.align_voice",
                    "--episode", "tai-kham",
                    "--benchmark", str(GROUND_TRUTH_PATH),
                    "--prompt-mode", "both",
                    "--json",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(bench_proc.returncode, 0, bench_proc.stderr)
            bench_data = json.loads(bench_proc.stdout)
            self.assertEqual(len(bench_data["per_file"]), 3)

            bad_proc = subprocess.run(
                [
                    sys.executable, "-B", "-m", "tools.align_voice",
                    "--episode", "tai-kham",
                    "--wav", str(Path(tmp) / "nonexistent.wav"),
                    "--scene", "S03",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(bad_proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()

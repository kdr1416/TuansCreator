"""Tests for semi-manual press asset harvester (tools.harvest_press)."""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from tools.harvest_press import harvest_press, probe_playwright, strip_exif_and_save

ROOT = Path(__file__).resolve().parents[1]


def _make_jpeg_with_exif(path: Path) -> None:
    img = Image.new("RGB", (240, 160), color=(31, 138, 91))
    exif = Image.Exif()
    exif[271] = "FakeCameraMake"
    exif[272] = "PatientDeviceModel"
    exif[306] = "2026:11:20 12:00:00"
    exif[315] = "Nguyen Van A - Patient Record"
    img.save(path, format="JPEG", exif=exif.tobytes())


class HarvestPressTest(unittest.TestCase):
    def test_strip_exif_removes_all_metadata_and_renames_by_asset_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src_img = tmp_dir / "patient-nguyen-van-a.jpg"
            _make_jpeg_with_exif(src_img)

            # Confirm source actually has EXIF before stripping
            with Image.open(src_img) as check_src:
                self.assertGreater(len(check_src.getexif()), 0)

            html_file = tmp_dir / "article.html"
            html_file.write_text(
                """<!doctype html>
                <html>
                  <head><title>Phát hiện tổn thương tuyến vú nhờ tái khám</title></head>
                  <body>
                    <h1>Phát hiện tổn thương tuyến vú nhờ tái khám</h1>
                    <p>Bệnh nhân 39 tuổi siêu âm ghi nhận tổn thương 13 × 12 mm.</p>
                    <img src="patient-nguyen-van-a.jpg" alt="Báo cáo siêu âm" />
                  </body>
                </html>
                """,
                encoding="utf-8",
            )

            out_dir = tmp_dir / "press_out"
            with mock.patch(
                "tools.harvest_press.probe_playwright",
                return_value={"available": False, "status": "PLAYWRIGHT_UNAVAILABLE", "detail": "mocked"},
            ):
                report = harvest_press(
                    episode_id="tai-kham",
                    html_file=html_file,
                    id_prefix="A_PRESS",
                    output_dir=out_dir,
                )

            saved_img = out_dir / "images" / "A_PRESS_01.jpg"
            self.assertTrue(saved_img.is_file())
            with Image.open(saved_img) as check_out:
                self.assertEqual(len(check_out.getexif()), 0)
                self.assertEqual(check_out.size, (240, 160))

            # Original filename must NOT appear in assets-draft.csv or article-meta.json
            draft_text = (out_dir / "assets-draft.csv").read_text(encoding="utf-8")
            meta_text = (out_dir / "article-meta.json").read_text(encoding="utf-8")
            self.assertNotIn("patient-nguyen-van-a.jpg", draft_text)
            self.assertNotIn("patient-nguyen-van-a.jpg", meta_text)
            self.assertEqual(report["imagesHarvested"], 1)

    def test_original_filename_stored_only_in_restricted_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src_img = tmp_dir / "sensitive-record-999.jpg"
            _make_jpeg_with_exif(src_img)
            html_file = tmp_dir / "article.html"
            html_file.write_text(
                '<html><body><h1>Ca lâm sàng</h1><img src="sensitive-record-999.jpg" /></body></html>',
                encoding="utf-8",
            )
            out_dir = tmp_dir / "press_out"
            with mock.patch(
                "tools.harvest_press.probe_playwright",
                return_value={"available": False, "status": "PLAYWRIGHT_UNAVAILABLE", "detail": "mocked"},
            ):
                harvest_press(episode_id="tai-kham", html_file=html_file, id_prefix="A_PRESS", output_dir=out_dir)

            restricted = json.loads((out_dir / "restricted-origin-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(restricted["entries"]), 1)
            self.assertEqual(restricted["entries"][0]["asset_id"], "A_PRESS_01")
            self.assertEqual(restricted["entries"][0]["original_filename"], "sensitive-record-999.jpg")

    def test_default_rights_status_is_uncleared_and_privacy_pending(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src_img = tmp_dir / "scan.jpg"
            _make_jpeg_with_exif(src_img)
            html_file = tmp_dir / "article.html"
            html_file.write_text(
                '<html><body><h1>Bài viết</h1><img src="scan.jpg" /></body></html>',
                encoding="utf-8",
            )
            out_dir = tmp_dir / "press_out"
            with mock.patch(
                "tools.harvest_press.probe_playwright",
                return_value={"available": False, "status": "PLAYWRIGHT_UNAVAILABLE", "detail": "mocked"},
            ):
                harvest_press(episode_id="tai-kham", html_file=html_file, id_prefix="A_PRESS", output_dir=out_dir)

            with (out_dir / "assets-draft.csv").open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["asset_id"], "A_PRESS_01")
            self.assertEqual(rows[0]["rights_status"], "uncleared")
            self.assertEqual(rows[0]["privacy_status"], "pending")

    def test_playwright_probe_graceful_fallback_when_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            html_file = tmp_dir / "article.html"
            html_file.write_text(
                "<html><head><title>Tiêu đề bài báo</title></head><body><h1>Tiêu đề bài báo</h1><p>Đoạn trích.</p></body></html>",
                encoding="utf-8",
            )
            out_dir = tmp_dir / "press_out"
            with mock.patch(
                "tools.harvest_press.probe_playwright",
                return_value={"available": False, "status": "PLAYWRIGHT_UNAVAILABLE", "detail": "Not installed"},
            ):
                report = harvest_press(episode_id="tai-kham", html_file=html_file, output_dir=out_dir)

            self.assertEqual(report["playwright"]["status"], "PLAYWRIGHT_UNAVAILABLE")
            self.assertTrue((out_dir / "article-meta.json").is_file())
            meta = json.loads((out_dir / "article-meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["headline"], "Tiêu đề bài báo")

    def test_does_not_overwrite_official_assets_csv(self) -> None:
        official_assets = ROOT / "episodes" / "tai-kham" / "source" / "assets.csv"
        before_hash = hashlib.sha256(official_assets.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            html_file = tmp_dir / "article.html"
            html_file.write_text("<html><body><h1>Test</h1></body></html>", encoding="utf-8")
            with mock.patch(
                "tools.harvest_press.probe_playwright",
                return_value={"available": False, "status": "PLAYWRIGHT_UNAVAILABLE", "detail": "mocked"},
            ):
                harvest_press(episode_id="tai-kham", html_file=html_file, output_dir=tmp_dir / "out")
        after_hash = hashlib.sha256(official_assets.read_bytes()).hexdigest()
        self.assertEqual(before_hash, after_hash)

    def test_live_probe_playwright_returns_structured_status(self) -> None:
        result = probe_playwright()
        self.assertIn(result["status"], ("AVAILABLE", "PLAYWRIGHT_UNAVAILABLE"))
        self.assertIsInstance(result["available"], bool)


if __name__ == "__main__":
    unittest.main()

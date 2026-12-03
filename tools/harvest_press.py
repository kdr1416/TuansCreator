"""Semi-manual press asset harvester with EXIF stripping, asset_id naming, and Playwright probe.

Usage:
    python -B -m tools.harvest_press --episode tai-kham --html-file <saved.html> [--id-prefix A_PRESS]
    python -B -m tools.harvest_press --episode tai-kham --url <https://...> [--id-prefix A_PRESS]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def probe_playwright() -> dict[str, Any]:
    """Probe real Playwright availability without assuming installation."""
    if importlib.util.find_spec("playwright") is None:
        return {
            "available": False,
            "status": "PLAYWRIGHT_UNAVAILABLE",
            "detail": "Playwright Python package is not installed in this environment.",
        }
    try:
        from playwright.sync_api import sync_playwright  # type: ignore

        with sync_playwright() as p:
            browser = p.chromium.launch()
            version = browser.version
            browser.close()
        return {
            "available": True,
            "status": "AVAILABLE",
            "detail": f"Chromium {version}",
        }
    except Exception as exc:
        return {
            "available": False,
            "status": "PLAYWRIGHT_UNAVAILABLE",
            "detail": str(exc),
        }


class _ArticleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.h1 = ""
        self.paragraphs: list[str] = []
        self.images: list[dict[str, str]] = []
        self._in_tag: str | None = None
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t in ("title", "h1", "p"):
            self._in_tag = t
            self._buf = []
        elif t == "img":
            src = attr_map.get("src", "").strip()
            if src:
                self.images.append({"src": src, "alt": attr_map.get("alt", "").strip()})

    def handle_data(self, data: str) -> None:
        if self._in_tag:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == self._in_tag:
            text = " ".join("".join(self._buf).split())
            if text:
                if t == "title" and not self.title:
                    self.title = text
                elif t == "h1" and not self.h1:
                    self.h1 = text
                elif t == "p":
                    self.paragraphs.append(text)
            self._in_tag = None
            self._buf = []


def strip_exif_and_save(src_path: Path, dst_path: Path) -> dict[str, Any]:
    """Re-encode image pixels without EXIF, GPS, XMP, IPTC, or ICC metadata."""
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src_path) as img:
        mode = img.mode
        if dst_path.suffix.lower() in (".jpg", ".jpeg") and mode not in ("RGB", "L"):
            img = img.convert("RGB")
        clean = Image.frombytes(img.mode, img.size, img.tobytes())
        fmt = "JPEG" if dst_path.suffix.lower() in (".jpg", ".jpeg") else "PNG"
        clean.save(dst_path, format=fmt)
        width, height = clean.size

    digest = hashlib.sha256(dst_path.read_bytes()).hexdigest()
    return {
        "width": width,
        "height": height,
        "sha256": digest,
        "exifStripped": True,
    }


def _resolve_image_source(src: str, base_dir: Path | None, base_url: str | None, tmp_dir: Path, idx: int) -> tuple[Path | None, str, str]:
    parsed = urllib.parse.urlparse(src)
    if parsed.scheme in ("http", "https"):
        original_name = Path(parsed.path).name or f"remote_{idx}.jpg"
        ext = Path(original_name).suffix.lower() or ".jpg"
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            ext = ".jpg"
        dl_path = tmp_dir / f"raw_{idx}{ext}"
        urllib.request.urlretrieve(src, dl_path)
        return dl_path, original_name, src
    if base_url:
        full_url = urllib.parse.urljoin(base_url, src)
        original_name = Path(urllib.parse.urlparse(full_url).path).name or f"remote_{idx}.jpg"
        ext = Path(original_name).suffix.lower() or ".jpg"
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            ext = ".jpg"
        dl_path = tmp_dir / f"raw_{idx}{ext}"
        urllib.request.urlretrieve(full_url, dl_path)
        return dl_path, original_name, full_url
    if base_dir is not None:
        local = (base_dir / src).resolve()
        if local.is_file():
            return local, local.name, src
    return None, Path(src).name, src


def harvest_press(
    *,
    episode_id: str,
    url: str | None = None,
    html_file: Path | None = None,
    id_prefix: str = "A_PRESS",
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Semi-manually harvest article metadata & EXIF-stripped images named by asset_id."""
    if not url and not html_file:
        raise ValueError("Provide either --url or --html-file")

    out_root = Path(output_dir) if output_dir else (ROOT / "episodes" / episode_id / "source" / "press")
    images_dir = out_root / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    pw_status = probe_playwright()

    base_dir: Path | None = None
    if html_file is not None:
        html_path = Path(html_file).resolve()
        html_text = html_path.read_text(encoding="utf-8-sig")
        base_dir = html_path.parent
        outlet = html_path.stem
    else:
        assert url is not None
        req = urllib.request.Request(url, headers={"User-Agent": "VideoCreatorAI-Harvester/0.1"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html_text = resp.read().decode("utf-8", errors="replace")
        outlet = urllib.parse.urlparse(url).netloc

    parser = _ArticleParser()
    parser.feed(html_text)

    headline = parser.h1 or parser.title or "Bài viết nguồn"
    excerpt = parser.paragraphs[0] if parser.paragraphs else ""

    restricted_entries: list[dict[str, Any]] = []
    draft_rows: list[dict[str, str]] = []

    raw_tmp = out_root / ".raw_tmp"
    raw_tmp.mkdir(parents=True, exist_ok=True)

    count = 0
    try:
        for idx, img_info in enumerate(parser.images, start=1):
            local_raw, original_filename, full_origin = _resolve_image_source(
                img_info["src"], base_dir, url, raw_tmp, idx
            )
            if local_raw is None or not local_raw.is_file():
                continue
            count += 1
            asset_id = f"{id_prefix}_{count:02d}"
            ext = local_raw.suffix.lower()
            if ext not in (".jpg", ".jpeg", ".png"):
                ext = ".png"
            dst_path = images_dir / f"{asset_id}{ext}"
            meta = strip_exif_and_save(local_raw, dst_path)

            restricted_entries.append({
                "asset_id": asset_id,
                "original_filename": original_filename,
                "origin_url_or_path": full_origin,
                "sanitized_file": f"images/{dst_path.name}",
                "sha256": meta["sha256"],
            })
            draft_rows.append({
                "asset_id": asset_id,
                "parent_asset_id": "",
                "asset": f"Ảnh tư liệu báo chí ({meta['width']} × {meta['height']} px)",
                "scene_ids": "",
                "role": "Bằng chứng báo chí (chờ chọn)",
                "owner": "Chưa xác nhận",
                "license": "Chưa xác nhận",
                "rights_status": "uncleared",
                "privacy_status": "pending",
                "fallback_id": "F01",
                "note": f"EXIF stripped; sha256={meta['sha256'][:12]}",
                "source_url": outlet,
                "rights_evidence": "",
                "use_scope": "reference_only",
            })
    finally:
        for leftover in raw_tmp.glob("*"):
            leftover.unlink(missing_ok=True)
        raw_tmp.rmdir()

    article_meta = {
        "episodeId": episode_id,
        "outlet": outlet,
        "headline": headline,
        "excerpt": excerpt,
        "paragraphsCount": len(parser.paragraphs),
        "playwright": pw_status,
        "assetIds": [row["asset_id"] for row in draft_rows],
    }
    (out_root / "article-meta.json").write_text(
        json.dumps(article_meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    restricted_manifest = {
        "warning": "RESTRICTED LOCAL MANIFEST — Do not embed original filenames or URLs in build/ or public logs.",
        "episodeId": episode_id,
        "sourceUrl": url or "",
        "entries": restricted_entries,
    }
    (out_root / "restricted-origin-manifest.json").write_text(
        json.dumps(restricted_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    fieldnames = [
        "asset_id", "parent_asset_id", "asset", "scene_ids", "role", "owner",
        "license", "rights_status", "privacy_status", "fallback_id", "note",
        "source_url", "rights_evidence", "use_scope",
    ]
    with (out_root / "assets-draft.csv").open("w", encoding="utf-8-sig", newline="") as handle:  # BOM: Excel shows Vietnamese correctly
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(draft_rows)

    return {
        "episodeId": episode_id,
        "outputDir": str(out_root),
        "playwright": pw_status,
        "imagesHarvested": count,
        "articleMetaPath": str(out_root / "article-meta.json"),
        "restrictedManifestPath": str(out_root / "restricted-origin-manifest.json"),
        "assetsDraftPath": str(out_root / "assets-draft.csv"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -B -m tools.harvest_press",
        description="Semi-manual press asset harvester with EXIF stripping and asset_id naming.",
    )
    parser.add_argument("--episode", required=True, help="Episode ID (e.g. tai-kham)")
    parser.add_argument("--url", help="Article URL to harvest")
    parser.add_argument("--html-file", help="Locally saved HTML file of the article")
    parser.add_argument("--id-prefix", default="A_PRESS", help="Prefix for generated asset_id names")
    parser.add_argument("--output-dir", help="Optional custom output directory")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    try:
        result = harvest_press(
            episode_id=args.episode,
            url=args.url,
            html_file=Path(args.html_file) if args.html_file else None,
            id_prefix=args.id_prefix,
            output_dir=Path(args.output_dir) if args.output_dir else None,
        )
    except Exception as exc:
        print(f"harvest_press error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

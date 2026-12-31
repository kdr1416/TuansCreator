"""Static scene linter (tools.lint_scene) for programmatic video HTML/JS scenes.

Enforces the 3-tier lint policy (Tier 1 Mandatory -> blocker, Tier 2 Default -> warning
or blocker with --strict, Tier 3 Free per Scene -> unrestricted) across the 7 scene rules,
strictly bounded to scene-owned files inside `scene_dir`.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from videocreator_harness import settings
from videocreator_harness.profile import load_profile_rules, load_style_rules, merge_levels, read_profile, read_style


ROOT = Path(__file__).resolve().parents[1]

SKIPPED_DIRS = {
    "node_modules",
    "vendor",
    "dist",
    ".git",
    "__pycache__",
}

SKIPPED_EXTERNAL_FILES = {
    "gsap.min.js",
    "paper-full.min.js",
    "pixi.min.js",
    "three.min.js",
    "p5.min.js",
    "edopi-motion-kit.js",
    "edopi-tokens.css",
    "paper-adapter.js",
    "pixi-adapter.js",
    "three-adapter.js",
    "p5-adapter.js",
}

SCAN_EXTENSIONS = {".html", ".js", ".css"}


def _strip_comments(source: str, ext: str) -> str:
    """Remove HTML, JS, and CSS comments so comment text doesn't trigger false positives."""
    text = source
    if ext == ".html":
        text = re.sub(r"<!--[\s\S]*?-->", "", text)
    # Remove block comments /* ... */
    text = re.sub(r"/\*[\s\S]*?\*/", "", text)
    # Remove single-line // comments (avoiding URLs like https:// or http://)
    text = re.sub(r"(?<!:)//[^\r\n]*", "", text)
    return text


def _discover_scene_files(scene_dir: Path) -> list[Path]:
    """Return sorted scene-owned files inside scene_dir, skipping vendor/external trees."""
    scene_dir = scene_dir.resolve()
    found: list[Path] = []
    for root, dirs, files in os.walk(scene_dir):
        dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS)
        for fname in sorted(files):
            if fname in SKIPPED_EXTERNAL_FILES:
                continue
            fpath = Path(root) / fname
            if fname == "cues.json" or fpath.suffix.lower() in SCAN_EXTENSIONS:
                found.append(fpath)
    return found


def _load_claims(claims_path: Path | None) -> dict[str, dict[str, str]]:
    if not claims_path or not claims_path.is_file():
        return {}
    with claims_path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        return {row["claim_id"].strip(): row for row in reader if row.get("claim_id")}


def _load_assets(assets_path: Path | None) -> dict[str, dict[str, str]]:
    if not assets_path or not assets_path.is_file():
        return {}
    with assets_path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        return {row["asset_id"].strip(): row for row in reader if row.get("asset_id")}


def _load_scenes(scenes_path: Path | None) -> dict[str, dict[str, Any]]:
    if not scenes_path or not scenes_path.is_file():
        return {}
    data = json.loads(scenes_path.read_text(encoding="utf-8"))
    scenes = data.get("scenes", []) if isinstance(data, dict) else []
    return {s["id"]: s for s in scenes if isinstance(s, dict) and s.get("id")}


def _load_overrides(episode_path: Path | None, scene_id: str | None) -> set[str]:
    """Return set of rule codes covered by valid entries in episode.json -> overrides."""
    if not episode_path or not episode_path.is_file():
        return set()
    try:
        data = json.loads(episode_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()

    overrides = data.get("overrides", []) if isinstance(data, dict) else []
    overridden_rules: set[str] = set()
    for entry in overrides:
        if not isinstance(entry, dict):
            continue
        rule = str(entry.get("rule") or "").strip()
        reason = str(entry.get("reason") or "").strip()
        approved_by = str(entry.get("approved_by") or "").strip()
        if not (rule and reason and approved_by):
            continue
        entry_scene = entry.get("scene") or entry.get("scene_id") or entry.get("scope")
        if entry_scene and scene_id and str(entry_scene).strip() not in ("*", "all", scene_id):
            continue
        overridden_rules.add(rule)
    return overridden_rules


def _extract_balanced_blocks(text: str, marker: str, open_ch: str = "{", close_ch: str = "}") -> list[str]:
    """Find occurrences of `marker` and extract the balanced `{...}` or `[...]` block following it."""
    results: list[str] = []
    pos = 0
    step = max(1, len(marker))
    while pos < len(text):
        idx = text.find(marker, pos) if marker else pos
        if idx == -1:
            break
        start = text.find(open_ch, idx + len(marker))
        if start == -1:
            break
        depth = 0
        in_str: str | None = None
        escape = False
        end = -1
        for i in range(start, len(text)):
            ch = text[i]
            if escape:
                escape = False
                continue
            if ch == "\\":
                escape = True
                continue
            if in_str:
                if ch == in_str:
                    in_str = None
                continue
            if ch in ('"', "'", "`"):
                in_str = ch
                continue
            if ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if end != -1:
            results.append(text[start : end + 1])
            pos = max(pos + 1, end + 1)
        else:
            pos = max(pos + 1, idx + step)
    return results


def _extract_prop_str(obj_text: str, prop_name: str) -> str | None:
    """Extract a string literal value for `prop_name: "..."` or `'...'` from a JS object snippet."""
    pattern = re.compile(
        rf"""(?:["']?{re.escape(prop_name)}["']?)\s*:\s*(?:"([^"]*)"|'([^']*)'|`([^`]*)`)"""
    )
    match = pattern.search(obj_text)
    if not match:
        return None
    for group in match.groups():
        if group is not None:
            return group
    return ""


def _normalize_metric_str(val: str) -> str:
    s = val.lower().strip()
    s = s.replace("×", "x").replace("*", "x")
    s = re.sub(r"\s+", " ", s)
    return s


def _metric_contradicts_claim(
    displayed: str,
    claim_row: dict[str, str],
    scene_row: dict[str, Any] | None,
) -> tuple[bool, str]:
    """Check whether displayed metric value+unit contradicts the claim's allowed value."""
    disp = displayed.strip()
    if not disp:
        return False, ""

    claim_text = claim_row.get("claim", "")
    scene_on_screen = (scene_row or {}).get("on_screen", "")
    allowed_corpus = f"{claim_text} | {scene_on_screen}"

    norm_disp = _normalize_metric_str(disp)
    norm_corpus = _normalize_metric_str(allowed_corpus)

    # Extract numbers from displayed metric and allowed claim text
    disp_numbers = re.findall(r"\d+(?:[.,]\d+)?", norm_disp)
    corpus_numbers = re.findall(r"\d+(?:[.,]\d+)?", norm_corpus)

    # Map Vietnamese number words in corpus to digits for validation
    vn_num_map = {
        "một": "1",
        "hai": "2",
        "ba": "3",
        "bốn": "4",
        "năm": "5",
        "sáu": "6",
        "bảy": "7",
        "tám": "8",
        "chín": "9",
        "mười lăm": "15",
        "mười ba": "13",
        "mười hai": "12",
        "ba mươi chín": "39",
        "mười": "10",
    }
    for word, digit in vn_num_map.items():
        if re.search(rf"\b{re.escape(word)}\b", norm_corpus) and digit not in corpus_numbers:
            corpus_numbers.append(digit)

    # Check if every numeric token in displayed value exists in the claim's allowed numbers
    if disp_numbers:
        missing_nums = [n for n in disp_numbers if n not in corpus_numbers]
        if missing_nums:
            return (
                True,
                f"Metric value '{disp}' contradicts claim '{claim_row.get('claim_id')}': '{claim_text}'",
            )

    # Also check compact normalized substring if corpus contains explicit dimensions/classifications
    compact_disp = norm_disp.replace(" ", "")
    compact_corpus = norm_corpus.replace(" ", "")
    if "x" in compact_disp and any(ch.isdigit() for ch in compact_disp):
        if compact_disp not in compact_corpus:
            return (
                True,
                f"Metric dimension '{disp}' does not match claim '{claim_row.get('claim_id')}': '{claim_text}'",
            )

    return False, ""


def _validate_claim_reference(
    claim_id: str | None,
    *,
    context_label: str,
    file_rel: str,
    claims_by_id: dict[str, dict[str, str]],
    scenes_by_id: dict[str, dict[str, Any]],
    scene_id: str | None,
    blockers: list[dict[str, str]],
) -> dict[str, str] | None:
    if not claim_id or not claim_id.strip():
        blockers.append(
            {
                "code": "CLAIM_ID_TRACE",
                "file": file_rel,
                "detail": f"{context_label} is missing a non-empty claimId.",
            }
        )
        return None

    cid = claim_id.strip()
    if cid not in claims_by_id:
        blockers.append(
            {
                "code": "CLAIM_ID_TRACE",
                "file": file_rel,
                "detail": f"{context_label} references unknown claimId '{cid}' not found in claims.csv.",
            }
        )
        return None

    claim_row = claims_by_id[cid]
    if scene_id:
        claim_scenes = (claim_row.get("scene_ids") or "").split()
        scene_claims = (scenes_by_id.get(scene_id) or {}).get("claim_ids") or []
        if claim_scenes and scene_id not in claim_scenes and cid not in scene_claims:
            blockers.append(
                {
                    "code": "CLAIM_ID_TRACE",
                    "file": file_rel,
                    "detail": (
                        f"{context_label} references claimId '{cid}' which is linked to "
                        f"{claim_scenes}, not scene '{scene_id}'."
                    ),
                }
            )
    return claim_row


def lint_scene(
    scene_dir: Path,
    *,
    claims_path: Path | None = None,
    assets_path: Path | None = None,
    scenes_path: Path | None = None,
    episode_path: Path | None = None,
    episode_id: str = "tai-kham",
    scene_id: str | None = None,
    strict: bool = False,
    runtime: bool = False,
) -> dict[str, Any]:
    """Run static scene lint across scene-owned files in `scene_dir`."""
    scene_dir = Path(scene_dir)
    ep_root = ROOT / "episodes" / episode_id

    resolved_claims_path = Path(claims_path) if claims_path else ep_root / "source" / "claims.csv"
    resolved_assets_path = Path(assets_path) if assets_path else ep_root / "source" / "assets.csv"
    resolved_scenes_path = Path(scenes_path) if scenes_path else ep_root / "source" / "scenes.json"
    resolved_episode_path = Path(episode_path) if episode_path else ep_root / "episode.json"
    # Profile (explainer | footage-edit) decides which non-hard rules apply (core/profiles/<p>/rules.json).
    profile, profile_error = read_profile(resolved_episode_path)
    profile_rules, rules_error = load_profile_rules(ROOT, profile)
    disabled_rules = set(profile_rules.get("lint_scene", {}).get("disabled", []))
    style, style_error = read_style(resolved_episode_path)
    style = None if style_error else style
    style_rules = load_style_rules(ROOT, style, profile)[0] if style else {}
    rules_file, numbers = f"core/profiles/{profile}/rules.json", None
    if not rules_error:
        try:
            numbers = settings.load(ROOT, profile, style)
        except ValueError as error:
            rules_error, rules_file = str(error), str(error).split(": ")[0]
    numbers = numbers or settings.load()

    claims_by_id = _load_claims(resolved_claims_path)
    assets_by_id = _load_assets(resolved_assets_path)
    scenes_by_id = _load_scenes(resolved_scenes_path)

    discovered_files = _discover_scene_files(scene_dir)
    scanned_files = [
        fpath.relative_to(scene_dir.resolve()).as_posix() for fpath in discovered_files
    ]

    blockers: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    if profile_error:
        blockers.append({"code": "INVALID_PROFILE", "file": "episode.json", "detail": profile_error})
    if rules_error:
        blockers.append({"code": "PROFILE_RULES_INVALID", "file": rules_file, "detail": rules_error})

    # Load cues.json if present
    cues_path = scene_dir / "cues.json"
    cues_data: dict[str, Any] | None = None
    valid_voice_cue_ids: set[str] = set()
    if cues_path.is_file():
        try:
            cues_data = json.loads(cues_path.read_text(encoding="utf-8"))
            if isinstance(cues_data, dict):
                if not scene_id and cues_data.get("sceneId"):
                    scene_id = str(cues_data["sceneId"])
                for cue_item in cues_data.get("cues", []):
                    if isinstance(cue_item, dict) and cue_item.get("voiceCueId"):
                        valid_voice_cue_ids.add(str(cue_item["voiceCueId"]))
        except (OSError, json.JSONDecodeError) as exc:
            blockers.append(
                {
                    "code": "CUES_INVALID",
                    "file": "cues.json",
                    "detail": f"Invalid cues.json: {exc}",
                }
            )

    overridden_rules = _load_overrides(resolved_episode_path, scene_id)
    scene_row = scenes_by_id.get(scene_id) if scene_id else None

    # Read scene code files (.html, .js, .css)
    code_by_file: dict[str, str] = {}
    raw_by_file: dict[str, str] = {}
    for fpath in discovered_files:
        rel = fpath.relative_to(scene_dir.resolve()).as_posix()
        if fpath.name == "cues.json":
            continue
        raw = fpath.read_text(encoding="utf-8")
        raw_by_file[rel] = raw
        code_by_file[rel] = _strip_comments(raw, fpath.suffix.lower())

    combined_code = "\n".join(code_by_file.values())
    primary_file = "index.html" if "index.html" in code_by_file else (next(iter(code_by_file.keys()), "scene"))

    # -------------------------------------------------------------------------
    # Rule 1: KIT_IMPORT_REQUIRED (Mandatory / Blocker)
    # -------------------------------------------------------------------------
    has_tokens_css = "edopi-tokens.css" in combined_code
    has_motion_kit_js = "edopi-motion-kit.js" in combined_code
    has_create_scene = "EDOPI.createScene(" in combined_code
    if not (has_tokens_css and has_motion_kit_js and has_create_scene):
        missing_parts: list[str] = []
        if not has_tokens_css:
            missing_parts.append("edopi-tokens.css")
        if not has_motion_kit_js:
            missing_parts.append("edopi-motion-kit.js")
        if not has_create_scene:
            missing_parts.append("EDOPI.createScene(")
        blockers.append(
            {
                "code": "KIT_IMPORT_REQUIRED",
                "file": primary_file,
                "detail": f"Scene must include edopi-tokens.css, edopi-motion-kit.js, and call EDOPI.createScene( (missing: {', '.join(missing_parts)}).",
            }
        )

    # -------------------------------------------------------------------------
    # Rule 2: CLAIM_ID_TRACE (Mandatory / Blocker)
    # -------------------------------------------------------------------------
    for rel, code in code_by_file.items():
        # 2a. clinicalMetric(...) calls
        for block in _extract_balanced_blocks(code, "clinicalMetric("):
            cid = _extract_prop_str(block, "claimId")
            claim_row = _validate_claim_reference(
                cid,
                context_label="clinicalMetric",
                file_rel=rel,
                claims_by_id=claims_by_id,
                scenes_by_id=scenes_by_id,
                scene_id=scene_id,
                blockers=blockers,
            )
            val = _extract_prop_str(block, "value") or ""
            unit = _extract_prop_str(block, "unit") or ""
            displayed = f"{val} {unit}".strip() if unit else val.strip()
            if claim_row and displayed:
                contradicts, reason = _metric_contradicts_claim(displayed, claim_row, scene_row)
                if contradicts:
                    blockers.append(
                        {
                            "code": "CLAIM_ID_TRACE",
                            "file": rel,
                            "detail": reason,
                        }
                    )
            vcid = _extract_prop_str(block, "voiceCueId")
            if vcid and cues_data is not None and vcid not in valid_voice_cue_ids:
                blockers.append(
                    {
                        "code": "CLAIM_ID_TRACE",
                        "file": rel,
                        "detail": f"clinicalMetric references voiceCueId '{vcid}' not found in cues.json.",
                    }
                )

        # 2b. Static .edopi-clinical-metric HTML elements
        for tag_match in re.finditer(r"<[a-zA-Z0-9:-]+[^>]*class=[\"'][^\"']*\bedopi-clinical-metric\b[^\"']*[\"'][^>]*>", code):
            tag_str = tag_match.group(0)
            cid_match = re.search(r"data-claim-id=[\"']([^\"']*)[\"']", tag_str)
            cid = cid_match.group(1) if cid_match else None
            claim_row = _validate_claim_reference(
                cid,
                context_label=".edopi-clinical-metric element",
                file_rel=rel,
                claims_by_id=claims_by_id,
                scenes_by_id=scenes_by_id,
                scene_id=scene_id,
                blockers=blockers,
            )
            val_match = re.search(r"data-metric-value=[\"']([^\"']*)[\"']", tag_str)
            if claim_row and val_match and val_match.group(1).strip():
                contradicts, reason = _metric_contradicts_claim(val_match.group(1), claim_row, scene_row)
                if contradicts:
                    blockers.append(
                        {
                            "code": "CLAIM_ID_TRACE",
                            "file": rel,
                            "detail": reason,
                        }
                    )

        # 2c. pressCard(...) calls
        for block in _extract_balanced_blocks(code, "pressCard("):
            cid = _extract_prop_str(block, "claimId")
            _validate_claim_reference(
                cid,
                context_label="pressCard",
                file_rel=rel,
                claims_by_id=claims_by_id,
                scenes_by_id=scenes_by_id,
                scene_id=scene_id,
                blockers=blockers,
            )
            aid = _extract_prop_str(block, "assetId")
            if aid and aid.strip() and aid.strip() not in assets_by_id:
                blockers.append(
                    {
                        "code": "CLAIM_ID_TRACE",
                        "file": rel,
                        "detail": f"pressCard references unknown assetId '{aid}' not found in assets.csv.",
                    }
                )
            vcid = _extract_prop_str(block, "voiceCueId")
            if vcid and cues_data is not None and vcid not in valid_voice_cue_ids:
                blockers.append(
                    {
                        "code": "CLAIM_ID_TRACE",
                        "file": rel,
                        "detail": f"pressCard references voiceCueId '{vcid}' not found in cues.json.",
                    }
                )

        # 2d. captionBar(...) segments
        for block in _extract_balanced_blocks(code, "captionBar("):
            seg_arrays = _extract_balanced_blocks(block, "segments", "[", "]")
            for seg_arr in seg_arrays:
                # Extract individual `{...}` segment objects inside `segments: [...]`
                pos = 0
                while True:
                    brace_idx = seg_arr.find("{", pos)
                    if brace_idx == -1:
                        break
                    seg_objs = _extract_balanced_blocks(seg_arr[brace_idx:], "", "{", "}")
                    if not seg_objs:
                        break
                    seg_obj = seg_objs[0]
                    cid = _extract_prop_str(seg_obj, "claimId")
                    _validate_claim_reference(
                        cid,
                        context_label="captionBar segment",
                        file_rel=rel,
                        claims_by_id=claims_by_id,
                        scenes_by_id=scenes_by_id,
                        scene_id=scene_id,
                        blockers=blockers,
                    )
                    vcid = _extract_prop_str(seg_obj, "voiceCueId")
                    if not vcid or not vcid.strip():
                        blockers.append(
                            {
                                "code": "CLAIM_ID_TRACE",
                                "file": rel,
                                "detail": "captionBar segment is missing a non-empty voiceCueId.",
                            }
                        )
                    elif cues_data is not None and vcid.strip() not in valid_voice_cue_ids:
                        blockers.append(
                            {
                                "code": "CLAIM_ID_TRACE",
                                "file": rel,
                                "detail": f"captionBar segment references voiceCueId '{vcid}' not found in cues.json.",
                            }
                        )
                    pos = brace_idx + len(seg_obj)

        # 2e. evidenceMedia(...) calls
        for block in _extract_balanced_blocks(code, "evidenceMedia("):
            aid = _extract_prop_str(block, "assetId")
            if not aid or not aid.strip():
                blockers.append(
                    {
                        "code": "CLAIM_ID_TRACE",
                        "file": rel,
                        "detail": "evidenceMedia is missing a non-empty assetId.",
                    }
                )
            elif aid.strip() not in assets_by_id:
                blockers.append(
                    {
                        "code": "CLAIM_ID_TRACE",
                        "file": rel,
                        "detail": f"evidenceMedia references unknown assetId '{aid}' not found in assets.csv.",
                    }
                )
            vcid = _extract_prop_str(block, "voiceCueId")
            if vcid and cues_data is not None and vcid not in valid_voice_cue_ids:
                blockers.append(
                    {
                        "code": "CLAIM_ID_TRACE",
                        "file": rel,
                        "detail": f"evidenceMedia references voiceCueId '{vcid}' not found in cues.json.",
                    }
                )

        # 2f. schematicStage(...) voiceCueId / claimId
        for block in _extract_balanced_blocks(code, "schematicStage("):
            cid = _extract_prop_str(block, "claimId")
            if cid and cid.strip():
                _validate_claim_reference(
                    cid,
                    context_label="schematicStage",
                    file_rel=rel,
                    claims_by_id=claims_by_id,
                    scenes_by_id=scenes_by_id,
                    scene_id=scene_id,
                    blockers=blockers,
                )
            vcid = _extract_prop_str(block, "voiceCueId")
            if vcid and cues_data is not None and vcid not in valid_voice_cue_ids:
                blockers.append(
                    {
                        "code": "CLAIM_ID_TRACE",
                        "file": rel,
                        "detail": f"schematicStage references voiceCueId '{vcid}' not found in cues.json.",
                    }
                )

        # 2g. ctx.cueProgress("...") calls
        for cue_match in re.finditer(r"""\bcueProgress\s*\(\s*(?:"([^"]+)"|'([^']+)')""", code):
            vcid = cue_match.group(1) or cue_match.group(2)
            if vcid and cues_data is not None and vcid not in valid_voice_cue_ids:
                blockers.append(
                    {
                        "code": "CLAIM_ID_TRACE",
                        "file": rel,
                        "detail": f"ctx.cueProgress('{vcid}') references voiceCueId not found in cues.json.",
                    }
                )

    for rel, code in code_by_file.items():
        # 2h. evidenceVideo(...) calls (2026-11-22): asset must exist; rights not cleared -> trial-only warning
        for block in _extract_balanced_blocks(code, "evidenceVideo("):
            aid = _extract_prop_str(block, "assetId")
            if not aid or not aid.strip():
                blockers.append({"code": "CLAIM_ID_TRACE", "file": rel, "detail": "evidenceVideo is missing a non-empty assetId."})
                continue
            row = assets_by_id.get(aid.strip())
            if row is None:
                blockers.append({"code": "CLAIM_ID_TRACE", "file": rel, "detail": f"evidenceVideo references unknown assetId '{aid}' not found in assets.csv."})
                continue
            if scene_id and row.get("scene_ids") and scene_id not in str(row.get("scene_ids", "")).split():
                blockers.append({"code": "CLAIM_ID_TRACE", "file": rel, "detail": f"evidenceVideo asset '{aid}' is not registered for scene {scene_id}."})
            if row.get("rights_status") != "cleared":
                warnings.append({"code": "ASSET_RIGHTS_PENDING", "file": rel, "detail": f"evidenceVideo asset '{aid}' rights_status={row.get('rights_status')}: trial/preview only."})
            vcid = _extract_prop_str(block, "voiceCueId")
            if vcid and cues_data is not None and vcid not in valid_voice_cue_ids:
                blockers.append({"code": "CLAIM_ID_TRACE", "file": rel, "detail": f"evidenceVideo references voiceCueId '{vcid}' not found in cues.json."})

    # -------------------------------------------------------------------------
    # Rule 3: NO_COUNT_UP_OR_RAW_COUNTER (Mandatory / Blocker)
    # -------------------------------------------------------------------------
    count_up_patterns = [
        (re.compile(r"\bcountUp\s*:\s*true\b"), "countUp: true is prohibited for medical metrics"),
        (re.compile(r"\bfunction\s+counter\s*\("), "counter( function definition is prohibited"),
        (re.compile(r"\bcounter\s*\("), "counter( invocation is prohibited"),
    ]
    for rel, code in code_by_file.items():
        for pattern, msg in count_up_patterns:
            if pattern.search(code):
                blockers.append(
                    {
                        "code": "NO_COUNT_UP_OR_RAW_COUNTER",
                        "file": rel,
                        "detail": msg,
                    }
                )

    # Rule 3b: frame-driven numeric text (clarified 2026-11-21 by Owner).
    # One fixed number shown in a frame is fine. Blocked: on-screen text whose numeric
    # value is computed from frame/progress/a counter, so it runs through several
    # values across frames (0->8, 1/8->8/8, 0->13).
    text_sink_re = re.compile(
        r"(?:\.(?:textContent|innerText|innerHTML)\s*=\s*(?P<rhs>[^;]+);)"
        r"|(?:\b(?:fillText|strokeText|p\.text|scope\.PointText)\s*\((?P<args>[^;]*)\))"
    )
    dynamic_num_re = re.compile(
        r"\$\{[^}]*\b(?:frame|progress|count\w*|\w*Count|p[A-Z]\w*|t)\b[^}]*\}"
        r"|\b(?:Math\.(?:round|floor|ceil)|toFixed)\s*\([^)]*\b(?:frame|progress|count\w*|\w*Count|p[A-Z]\w*)\b"
        r"|\bString\s*\(\s*(?:frame|\w*[cC]ount\w*|p[A-Z]\w*)\b"
    )
    for rel, code in code_by_file.items():
        if rel == "cues.js":
            continue
        for m in text_sink_re.finditer(code):
            expr = m.group("rhs") or m.group("args") or ""
            if dynamic_num_re.search(expr):
                blockers.append(
                    {
                        "code": "NO_COUNT_UP_OR_RAW_COUNTER",
                        "file": rel,
                        "detail": (
                            "On-screen text is computed from frame/progress/counter and can run "
                            f"through several numeric values across frames: {expr.strip()[:90]}"
                        ),
                    }
                )

    # -------------------------------------------------------------------------
    # Rule 4: DETERMINISTIC_ADAPTER_ONLY (Mandatory / Blocker)
    # -------------------------------------------------------------------------
    nondeterministic_patterns = [
        (re.compile(r"\brequestAnimationFrame\s*\("), "Direct requestAnimationFrame( call is prohibited"),
        (re.compile(r"\bsetInterval\s*\("), "Direct setInterval( call is prohibited"),
        (re.compile(r"\bsetTimeout\s*\("), "Direct setTimeout( call is prohibited"),
        (re.compile(r"\bMath\.random\s*\("), "Unseeded Math.random( call is prohibited"),
        (re.compile(r"\bnew\s+THREE\.WebGLRenderer\b"), "Direct new THREE.WebGLRenderer outside ctx.useThree is prohibited"),
        (re.compile(r"\bnew\s+PIXI\.Application\b"), "Direct new PIXI.Application outside ctx.usePixi is prohibited"),
        (re.compile(r"\bpaper\.setup\s*\("), "Direct paper.setup( outside ctx.usePaper is prohibited"),
        (re.compile(r"\bnew\s+p5\s*\("), "Direct new p5( outside ctx.useP5 is prohibited"),
        (re.compile(r"\.play\s*\(\s*\)"), "Video .play() is prohibited; use evidenceVideo.atFrame (frame-locked)"),
        (re.compile(r"<video\b[^>]*\bautoplay\b", re.IGNORECASE), "<video autoplay> is prohibited; use evidenceVideo (frame-locked)"),
    ]
    for rel, code in code_by_file.items():
        for pattern, msg in nondeterministic_patterns:
            if pattern.search(code):
                blockers.append(
                    {
                        "code": "DETERMINISTIC_ADAPTER_ONLY",
                        "file": rel,
                        "detail": msg,
                    }
                )

    # -------------------------------------------------------------------------
    # Rule 5: SCHEMATIC_BADGE_AND_SOURCE (Mandatory / Blocker)
    # 2026-11-22 (D-2026-11-22-02): the on-screen ILLUSTRATION label is no longer required;
    # drawings must still live inside EDOPI.blocks.schematicStage, and crop-scale limits stay.
    # -------------------------------------------------------------------------
    has_svg_or_canvas = bool(re.search(r"<(?:svg|canvas)\b", combined_code, re.IGNORECASE))
    if has_svg_or_canvas:
        uses_schematic_stage = "EDOPI.blocks.schematicStage" in combined_code or "blocks.schematicStage(" in combined_code
        has_visible_badge = "ILLUSTRATION / SCHEMATIC" in combined_code
        if not has_visible_badge and not uses_schematic_stage:
            blockers.append(
                {
                    "code": "SCHEMATIC_BADGE_AND_SOURCE",
                    "file": primary_file,
                    "detail": (
                        "Scene contains <svg or <canvas medical illustration outside "
                        "EDOPI.blocks.schematicStage."
                    ),
                }
            )

    # Check evidenceMedia small crop (naturalCropSize width <= 120) scale constraint
    for rel, code in code_by_file.items():
        for block in _extract_balanced_blocks(code, "evidenceMedia("):
            crop_match = re.search(
                r"naturalCropSize\s*:\s*\[\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\]",
                block,
            )
            if crop_match:
                crop_w = float(crop_match.group(1))
                if crop_w <= 120:
                    max_scale_match = re.search(r"maxScale\s*:\s*(\d+(?:\.\d+)?)", block)
                    max_scale = float(max_scale_match.group(1)) if max_scale_match else 1.5
                    if max_scale > 1.5:
                        blockers.append(
                            {
                                "code": "SCHEMATIC_BADGE_AND_SOURCE",
                                "file": rel,
                                "detail": (
                                    f"evidenceMedia with small crop (width {crop_w:g}px <= 120px) "
                                    f"sets maxScale={max_scale:g} (> 1.5)."
                                ),
                            }
                        )

    # -------------------------------------------------------------------------
    # Rule 6: HOLD_DURATION_CHECK (Mandatory / Blocker, overridable in overrides)
    # -------------------------------------------------------------------------
    if "HOLD_DURATION_CHECK" not in overridden_rules and isinstance(cues_data, dict):
        fps = int(cues_data.get("fps") or 30)
        min_hold = round(numbers["explainer"]["hold_sec"] * fps)  # Owner 2026-11-22: end hold 0.8–1.2s, as short as possible (D-2026-11-22-01)
        duration_frames = cues_data.get("durationFrames")
        hold_frames = cues_data.get("holdFrames")
        hold_start_frame = cues_data.get("holdStartFrame")

        computed_hold: int | None = None
        if hold_frames is not None:
            computed_hold = int(hold_frames)
        elif duration_frames is not None and hold_start_frame is not None:
            computed_hold = int(duration_frames) - int(hold_start_frame)
        elif duration_frames is not None:
            cues_list = [c for c in cues_data.get("cues", []) if isinstance(c, dict)]
            if cues_list:
                last_end = max(int(c.get("endFrame") or 0) for c in cues_list)
                computed_hold = int(duration_frames) - last_end

        if computed_hold is not None and computed_hold < min_hold:
            blockers.append(
                {
                    "code": "HOLD_DURATION_CHECK",
                    "file": "cues.json",
                    "detail": (
                        f"End-of-scene reading hold is {computed_hold} frames "
                        f"(< required {min_hold} frames at {fps}fps)."
                    ),
                }
            )

    # -------------------------------------------------------------------------
    # Rule 7: MULTI_LAYER_CHOREOGRAPHY (Default / Warning, or cleared by overrides)
    # -------------------------------------------------------------------------
    if "MULTI_LAYER_CHOREOGRAPHY" not in overridden_rules:
        mechanism_patterns: dict[str, re.Pattern[str]] = {
            "camera.panTo": re.compile(r"\bcamera\.panTo\s*\("),
            "stagger": re.compile(r"\b(?:EDOPI\.math\.stagger|ctx\.math\.stagger|ctx\.stagger)\s*\("),
            "drawStroke": re.compile(r"\bdrawStroke\s*\("),
            "radarPulse": re.compile(r"\bradarPulse\s*\("),
            "pressCard": re.compile(r"\bpressCard\s*\("),
            "evidenceMedia": re.compile(r"\bevidenceMedia\s*\("),
            "evidenceVideo": re.compile(r"\bevidenceVideo\s*\("),
            "clinicalMetric": re.compile(r"\bclinicalMetric\s*\(|\bedopi-clinical-metric\b"),
            "schematicStage": re.compile(r"\bschematicStage\s*\("),
            "usePaper": re.compile(r"\busePaper\s*\("),
            "usePixi": re.compile(r"\busePixi\s*\("),
            "useThree": re.compile(r"\buseThree\s*\("),
            "useP5": re.compile(r"\buseP5\s*\("),
        }
        detected_mechanisms = [
            name for name, pat in mechanism_patterns.items() if pat.search(combined_code)
        ]
        if len(detected_mechanisms) < 2:
            finding = {
                "code": "MULTI_LAYER_CHOREOGRAPHY",
                "file": primary_file,
                "detail": (
                    f"Scene coordinates {len(detected_mechanisms)} motion/visual mechanism(s) "
                    f"({', '.join(detected_mechanisms) or 'none'}); at least 2 distinct mechanisms are recommended."
                ),
            }
            if strict:
                blockers.append(finding)
            else:
                warnings.append(finding)

    # -------------------------------------------------------------------------
    # Rule 8: CUE_SINGLE_SOURCE (Mandatory / Blocker)
    # cues.json is the only editable timing source; cues.js is generated by
    # tools/build_cues.py. Inline cue maps that disagree with cues.json, a stale
    # cues.js, or a caption shown before its voice cue starts are blocked.
    # -------------------------------------------------------------------------
    if "CUE_SINGLE_SOURCE" not in overridden_rules and isinstance(cues_data, dict):
        cue_frames = {
            str(c["voiceCueId"]): (int(c.get("startFrame") or 0), int(c.get("endFrame") or 0))
            for c in cues_data.get("cues", [])
            if isinstance(c, dict) and c.get("voiceCueId")
        }
        inline_cue_re = re.compile(
            r"\b([A-Za-z0-9_]+)\s*:\s*\{\s*startFrame\s*:\s*(\d+)\s*,\s*endFrame\s*:\s*(\d+)\s*\}"
        )
        for rel, code in code_by_file.items():
            if rel == "cues.js":
                continue
            for m in inline_cue_re.finditer(code):
                cid, a, b = m.group(1), int(m.group(2)), int(m.group(3))
                if cid in cue_frames and cue_frames[cid] != (a, b):
                    blockers.append(
                        {
                            "code": "CUE_SINGLE_SOURCE",
                            "file": rel,
                            "detail": (
                                f"Inline cue {cid} {a}-{b} differs from cues.json "
                                f"{cue_frames[cid][0]}-{cue_frames[cid][1]}; load timing from cues.js."
                            ),
                        }
                    )
            for block in _extract_balanced_blocks(code, "captionBar("):
                for seg in re.finditer(
                    r"voiceCueId\s*:\s*[\"']([^\"']+)[\"'][^{}]*?startFrame\s*:\s*(\d+)", block
                ):
                    vcid, seg_start = seg.group(1), int(seg.group(2))
                    if vcid in cue_frames and seg_start < cue_frames[vcid][0]:
                        blockers.append(
                            {
                                "code": "CUE_SINGLE_SOURCE",
                                "file": rel,
                                "detail": (
                                    f"Caption for {vcid} starts at frame {seg_start}, before its voice cue "
                                    f"({cue_frames[vcid][0]})."
                                ),
                            }
                        )
        cues_js_path = scene_dir / "cues.js"
        if cues_js_path.is_file():
            from tools.build_cues import canonical_json, extract_embedded_json

            embedded = extract_embedded_json(cues_js_path.read_text(encoding="utf-8"))
            if embedded is None or canonical_json(embedded) != canonical_json(cues_data):
                blockers.append(
                    {
                        "code": "CUE_SINGLE_SOURCE",
                        "file": "cues.js",
                        "detail": "cues.js is stale or hand-edited; regenerate with python -B -m tools.build_cues.",
                    }
                )

    # -------------------------------------------------------------------------
    # Rule 9: CAPTION_MIN_DURATION (Default / Warning)
    # Each voice cue's caption span (until the next cue starts) >= 1.8s.
    # -------------------------------------------------------------------------
    if "CAPTION_MIN_DURATION" not in overridden_rules and isinstance(cues_data, dict):
        fps9 = int(cues_data.get("fps") or 30)
        min_caption = round(1.8 * fps9)
        total = int(cues_data.get("durationFrames") or 0)
        starts = sorted(
            int(c.get("startFrame") or 0) for c in cues_data.get("cues", []) if isinstance(c, dict)
        )
        for c in cues_data.get("cues", []):
            if not isinstance(c, dict):
                continue
            st = int(c.get("startFrame") or 0)
            later = [x for x in starts if x > st]
            end = (later[0] - 1) if later else (total - 1 if total else int(c.get("endFrame") or st))
            span = end - st + 1
            if span < min_caption:
                finding = {
                    "code": "CAPTION_MIN_DURATION",
                    "file": "cues.json",
                    "detail": (
                        f"Caption span for {c.get('voiceCueId')} is {span} frames "
                        f"(< {min_caption} = 1.8s at {fps9}fps)."
                    ),
                }
                (blockers if strict else warnings).append(finding)

    # Runtime (Chromium): MOTION_PAST_HOLD, FOOTAGE_TOO_SHORT — see tools/scene_runtime.py
    if runtime and isinstance(cues_data, dict) and (scene_dir / "index.html").is_file()             and cues_data.get("holdStartFrame") is not None and cues_data.get("durationFrames"):
        from tools.scene_runtime import check_scene

        rb, rw = check_scene(scene_dir, int(cues_data["holdStartFrame"]), int(cues_data["durationFrames"]))
        blockers += [b for b in rb if b["code"] not in overridden_rules]
        warnings += rw

    # Drop findings of rules this profile switches off (hard rules can never be listed).
    if disabled_rules:
        blockers = [b for b in blockers if b.get("code") not in disabled_rules]
        warnings = [w for w in warnings if w.get("code") not in disabled_rules]
    levels = merge_levels(profile_rules, style_rules)
    if levels:
        found = [(levels.get(i["code"], level), i) for level, items in (("block", blockers), ("warn", warnings)) for i in items]
        blockers = [i for level, i in found if level == "block"]
        warnings = [i for level, i in found if level == "warn"]

    if blockers:
        status = "blocked"
    elif warnings:
        status = "pass_with_warnings"
    else:
        status = "pass"

    return {
        "sceneDir": str(scene_dir),
        "sceneId": scene_id,
        "profile": profile,
        "disabledRules": sorted(disabled_rules),
        "status": status,
        "scannedFiles": scanned_files,
        "blockers": blockers,
        "warnings": warnings,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -B -m tools.lint_scene",
        description="Static scene linter for programmatic video scenes.",
    )
    parser.add_argument("--episode", default="tai-kham", help="Episode ID (default: tai-kham)")
    parser.add_argument("--scene", default=None, help="Scene ID (e.g. S03)")
    parser.add_argument("--scene-dir", required=True, type=Path, help="Path to scene directory")
    parser.add_argument("--claims", default=None, type=Path, help="Optional path to claims.csv")
    parser.add_argument("--assets", default=None, type=Path, help="Optional path to assets.csv")
    parser.add_argument("--scenes", default=None, type=Path, help="Optional path to scenes.json")
    parser.add_argument("--episode-json", default=None, type=Path, help="Optional path to episode.json")
    parser.add_argument("--strict", action="store_true", help="Promote Tier 2 warnings to blockers")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--no-runtime", action="store_true",
                        help="Skip Chromium checks (MOTION_PAST_HOLD, FOOTAGE_TOO_SHORT)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows cp1252 console cannot print Vietnamese

    result = lint_scene(
        args.scene_dir,
        claims_path=args.claims,
        assets_path=args.assets,
        scenes_path=args.scenes,
        episode_path=args.episode_json,
        episode_id=args.episode,
        scene_id=args.scene,
        strict=args.strict,
        runtime=not args.no_runtime,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Scene Lint [{result['status'].upper()}]: {result['sceneDir']} (scene={result['sceneId']})")
        for b in result["blockers"]:
            print(f"  [BLOCKER] {b['code']} ({b['file']}): {b['detail']}")
        for w in result["warnings"]:
            print(f"  [WARNING] {w['code']} ({w['file']}): {w['detail']}")

    return 2 if result["status"] == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())

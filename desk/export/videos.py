"""The videos on this computer, and everything a person needs before signing off a draft."""

from __future__ import annotations

import csv
import functools
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from desk.common.store import StoreError
from desk.export import flicker
from harness.context import approved_gate, sections
from tools import machine

DRAFT, FINAL, SCENES = "output/draft-g4.mp4", "output/final.mp4", "review/kit-v01-trials"
FLICKER_MAX = 3  # flashes per second, WCAG 2.3.1; not a setting
STEPS = {"": "Đang viết kịch bản", "G1": "Đang làm hình mẫu"}


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def folder(root: Path, episode_id: str) -> Path:
    here = Path(root) / "episodes" / episode_id
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", episode_id) or not (here / "episode.json").is_file():
        raise StoreError("Không thấy video này trên máy.")
    return here


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def backup_place(root: Path, episode_id: str) -> Path | None:
    own = machine.load(Path(root))
    user = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", str(own["user"])).strip(" .")
    return Path(own["backup_dir"]) / user / episode_id if own["backup_dir"] and user else None


def _same_file(one: Path, other: Path) -> bool:
    a, b = one.stat(), other.stat()
    return a.st_size == b.st_size and abs(a.st_mtime - b.st_mtime) < 2.1  # network drives keep times to 2 s


def _sources(here: Path) -> list[Path]:
    """What the draft was made from: the edit, or the scenes with their voice."""
    if (here / "edit.json").is_file():
        return [here / "edit.json"]
    files = [here / "voice/segments/timeline.json", here / "voice/voice-track.wav",
             *(f for scene in _scene_dirs(here).values() for f in scene.rglob("*"))]
    return [f for f in files if f.is_file()]


def _scene_dirs(here: Path) -> dict[str, Path]:
    """Scene id -> folder, from the last render's log, else from the usual folder."""
    log = _json(here / "output/render-draft.render-log.json").get("scenes") or {}
    listed = {sid: here.parents[1] / str(scene.get("dir")) for sid, scene in log.items()}
    if listed and all(path.is_dir() for path in listed.values()):
        return listed
    return {path.parent.name.split("-")[0]: path.parent for path in sorted((here / SCENES).glob("S*/index.html"))}


def _stale(here: Path) -> bool:
    parts = [here / DRAFT]
    if not (here / "edit.json").is_file():  # an explainer gets its sound later: the picture is as old as its render
        parts.append(here / "output/render-draft.mp4")
    made = min(f.stat().st_mtime for f in parts if f.is_file())
    return any(f.stat().st_mtime > made for f in _sources(here))


def _step(here: Path) -> str:
    draft, final = here / DRAFT, here / FINAL
    if final.is_file() and not (draft.is_file() and draft.stat().st_mtime > final.stat().st_mtime):
        return "Đã xuất"
    if draft.is_file() and not _stale(here):
        return "Chờ bạn xem bản nháp"
    path = here / "decisions.md"
    log = sections(path.read_text(encoding="utf-8-sig")) if path.is_file() else []
    gate = "G3" if draft.is_file() else next((g for g in (approved_gate(h) for h, _, _ in reversed(log)) if g), "")
    return STEPS.get(gate, "Đang dựng")


def list_videos(root: Path) -> list[dict]:
    """Every video, the one touched last first."""
    found = []
    for record in Path(root).glob("episodes/*/episode.json"):
        here = record.parent
        final, place = here / FINAL, backup_place(root, here.name)
        kept = place / FINAL if place else None
        touched = max((f.stat().st_mtime for f in (record, here / "edit.json", here / "decisions.md", here / DRAFT, final) if f.is_file()))
        found.append((touched, {
            "id": here.name, "title": str(_json(record).get("topic") or here.name.replace("-", " ")), "step": _step(here),
            "draft": (here / DRAFT).is_file(), "final": final.is_file(),
            "backed_up": bool(final.is_file() and kept and kept.is_file() and _same_file(final, kept))}))
    return [video for _, video in sorted(found, key=lambda item: -item[0])]


def _claims(here: Path) -> dict[str, dict]:
    path = here / "source/claims.csv"
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return {(row.get("claim_id") or "").strip(): row for row in csv.DictReader(stream)}


def _spoken(here: Path) -> list[tuple[str, list[str], str]]:
    """(sentence, claim ids, why it needs no source) for the whole video."""
    if (here / "edit.json").is_file():
        return [(str(s.get("text") or ""), s.get("claimIds") or [], str(s.get("noClaimReason") or "").strip())
                for s in _json(here / "edit.json").get("segments", [])]
    script = _json(here / "source/scenes.json") or _json(here / "review/scenes.json")
    return [(str(s.get("voice_text") or ""), s.get("claim_ids") or [], str(s.get("no_claim_reason") or "").strip())
            for s in script.get("scenes", [])]


def _picture(draft: Path) -> list[str]:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,duration",
                          "-of", "json", str(draft)], capture_output=True)
    streams = {s.get("codec_type"): s for s in json.loads(out.stdout or b"{}").get("streams", [])}
    picture, sound = streams.get("video"), streams.get("audio")
    if not picture:
        return ["Bản nháp không mở được. Nhờ trợ lý dựng lại."]
    found = []
    if (picture["width"], picture["height"], picture["r_frame_rate"]) != (1080, 1920, "30/1"):
        found.append("Bản nháp không đúng khung 1080×1920, 30 hình/giây. Nhờ trợ lý dựng lại.")
    if not sound:
        found.append("Bản nháp chưa có tiếng. Nhờ trợ lý dựng lại.")
    elif abs(float(picture.get("duration", 0)) - float(sound.get("duration", 0))) >= 0.1:
        found.append("Hình và tiếng của bản nháp dài lệch nhau. Nhờ trợ lý dựng lại.")
    return found


def _lint(root: Path, here: Path) -> list[str]:
    """Blocking rule codes. A separate process: the checkers read the settings once, when they start."""
    def run(*args: str) -> list[str]:
        out = subprocess.run([sys.executable, "-B", "-m", *args, "--episode", here.name, "--json"], cwd=root, capture_output=True)
        try:
            return [item["code"] for item in json.loads(out.stdout)["blockers"]]
        except (ValueError, KeyError):
            return ["CHECK_FAILED"]
    if (here / "edit.json").is_file():
        return run("tools.lint_edit", "--edit", str(here / "edit.json"), "--episode-json", str(here / "episode.json"))
    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(run, "tools.lint_scene", "--scene-dir", str(path), "--scene", sid, "--no-runtime")
                for sid, path in _scene_dirs(here).items()]
        return [code for job in jobs for code in job.result()] if jobs else ["CHECK_FAILED"]


@functools.lru_cache(maxsize=16)
def _flashes(draft: Path, sha: str) -> tuple[int, float]:  # sha: a rebuilt draft is measured again
    return flicker.worst_second(draft)


def review(root: Path, episode_id: str) -> dict:
    """The draft to watch, its sentences with their sources, and what still stops an export."""
    here = folder(root, episode_id)
    draft, claims = here / DRAFT, _claims(here)
    sentences, unsourced, bare = [], [], []
    for said, ids, reason in _spoken(here):
        for claim_id in ids:
            row = claims.get(str(claim_id)) or {}
            source = (row.get("source_url") or "").strip()
            sentences.append({"said": said, "claim": row.get("claim") or "", "source_url": source,
                              "source_locator": row.get("source_locator") or ""})
            if not source:
                bare.append(said)
        if not ids:
            unsourced.append({"said": said, "reason": reason})
    problems = [f"Câu “{said}” chưa có nguồn." for said in dict.fromkeys(bare)]
    if not any(row["said"].strip() for row in sentences + unsourced):  # nothing on screen to check against a source
        problems.append("Không thấy lời của video. Nhờ trợ lý ghi lại đủ lời rồi xem lại.")
    if not draft.is_file():
        return {"draft": None, "sha": "", "sentences": sentences, "unsourced": unsourced, "problems": ["Chưa có bản nháp.", *problems]}
    sha = digest(draft)
    if _stale(here):
        problems.insert(0, "Video đã được sửa sau khi dựng bản nháp này. Nhờ trợ lý dựng lại bản nháp.")
    codes = _lint(Path(root), here)
    if "CLAIM_ID_TRACE" in codes and not bare:
        problems.append("Có nội dung y khoa chưa có nguồn. Nhờ trợ lý bổ sung.")
    if other := [code for code in codes if code != "CLAIM_ID_TRACE"]:
        problems.append(f"Máy kiểm thấy {len(other)} lỗi phải sửa. Nói với trợ lý: “kiểm tra lại và sửa các lỗi chặn”.")
    picture = _picture(draft)
    problems += picture
    if not picture:
        flashes, at = _flashes(draft, sha)
        if flashes > FLICKER_MAX:
            problems.append(f"Hình nháy {flashes} lần trong một giây, quanh giây {at:.0f}. Quá {FLICKER_MAX} lần có thể gây co giật ở người nhạy cảm. Nhờ trợ lý giảm nháy.")
    return {"draft": DRAFT, "sha": sha, "sentences": sentences, "unsourced": unsourced, "problems": problems}

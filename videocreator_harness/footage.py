"""official-timing for the footage-edit profile.

Timing comes from the source audio, so the approved artefacts are the word-level
transcript (faster-whisper) and the cut list (edit.json), not a voice master.
Registration records (harness/episodes/<id>.json):

    "edit_decision":       {"path": "episodes/<id>/edit.json", "revision": "...", "sha256": "...",
                            "status": "approved", "scope": null, "evidence": "..."}
    "transcript_decision": {"path": "episodes/<id>/source/transcript.json", "sha256": "...",
                            "status": "approved", "evidence": "..."}
"""

import json
from pathlib import Path

from .episode import Diagnostic, evidence_exists, file_fingerprint, local_path, read_object


def _approved(root, decision, path, *, revision=None):
    """True when the decision approves exactly these bytes (and revision, if given)."""
    try:
        same = local_path(root, decision.get("path")) == local_path(root, path)
        digest = file_fingerprint(local_path(root, path))
    except (OSError, ValueError, RuntimeError):
        return False
    return (same and decision.get("status") == "approved" and digest == decision.get("sha256")
            and evidence_exists(root, decision.get("evidence"))
            and (revision is None or decision.get("revision") == revision))


def footage_timing_checks(episode, scope, warnings, blockers, evidence):
    root, source = episode.root, episode.registration
    try:
        registration = read_object(local_path(root, source))
    except (OSError, ValueError, RuntimeError):
        registration = {}
    edit_path = f"episodes/{episode.id}/edit.json"
    edit_decision = registration.get("edit_decision") or {}
    transcript_decision = registration.get("transcript_decision") or {}
    if not isinstance(edit_decision, dict) or not isinstance(transcript_decision, dict):
        blockers.append(Diagnostic("invalid_source", source, "Expected edit_decision and transcript_decision objects."))
        return
    try:
        edit = json.loads(local_path(root, edit_path).read_text(encoding="utf-8-sig"))
        transcript_path = (Path(edit_path).parent / edit["transcript"]).as_posix()
        local_path(root, transcript_path)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        blockers.append(Diagnostic("edit_missing", edit_path, "Create edit.json with a 'transcript' path (see lint_edit)."))
        return

    if edit_decision.get("scope") != scope:
        blockers.append(Diagnostic("edit_scope_mismatch", source, "The cut-list approval has a different scope."))
    if _approved(root, edit_decision, edit_path, revision=edit.get("revision")):
        evidence.append(edit_decision.get("evidence"))
    else:
        blockers.append(Diagnostic("edit_approval_stale", edit_path,
                                   "Approve the current edit.json (revision, sha256, evidence)."))
    if _approved(root, transcript_decision, transcript_path):
        evidence.append(transcript_decision.get("evidence"))
    else:
        code = "transcript_missing" if not local_path(root, transcript_path).is_file() else "transcript_stale"
        blockers.append(Diagnostic(code, transcript_path, "Approve the reviewed transcript this edit uses."))

    clips = sorted({seg.get("clip") for seg in edit.get("segments", []) if isinstance(seg, dict) and seg.get("clip")})
    for clip in clips:
        row = episode.assets.get(clip)
        if row is None or row.get("privacy_status") != "cleared" or not (row.get("rights_evidence") or "").strip():
            warnings.append(Diagnostic("consent_evidence_missing", episode.sources.get("assets", source),
                                       f"{clip}: record consent of people on camera (privacy_status=cleared + rights_evidence)."))

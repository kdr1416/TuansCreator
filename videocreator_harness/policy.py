"""Evaluate a requested workflow action without performing it."""

from dataclasses import dataclass
from pathlib import Path

from .episode import (
    ADVISORY_EVIDENCE_CODES, Diagnostic, Episode, evidence_exists,
    file_fingerprint, fingerprint_fields, local_path,
)
from .footage import footage_timing_checks


ACTIONS = (
    "inspect", "preview", "prototype", "official-timing", "qa-artifact", "final-render", "remotion-trial",
)
REVIEW_ACTIONS = {"preview", "prototype", "qa-artifact", "remotion-trial"}


@dataclass(frozen=True)
class CheckResult:
    eligibility: str
    warnings: tuple[Diagnostic, ...]
    blockers: tuple[Diagnostic, ...]
    evidence: tuple[str, ...]


def _digest_matches(root, path, expected):
    if not isinstance(expected, str) or not path:
        return False
    try:
        return file_fingerprint(local_path(root, path)) == expected
    except (OSError, ValueError, RuntimeError):
        return False


def _timing_checks(episode, scope, warnings, blockers, evidence):
    if episode.profile == "footage-edit":  # timing from source audio: transcript + edit.json
        footage_timing_checks(episode, scope, warnings, blockers, evidence)
        return
    source = episode.sources.get("scenes", episode.registration)
    script = episode.script_decision
    revision = episode.data.get("script_revision")
    script_path = episode.data.get("script_source")
    script_matches = False
    if isinstance(script_path, str):
        try:
            active_path = Path(source).parent / script_path
            script_matches = local_path(episode.root, active_path.as_posix()) == local_path(
                episode.root, script.get("path")
            )
        except (OSError, ValueError, RuntimeError):
            pass
    voice_lines = {"scenes": [[identity, row.get("voice_text")] for identity, row in episode.scenes.items()]}
    if (not script_matches or script.get("revision") != revision
            or script.get("scene_voice_sha256") != fingerprint_fields(voice_lines)
            or not _digest_matches(episode.root, script.get("path"), script.get("sha256"))
            or not evidence_exists(episode.root, script.get("evidence"))):
        blockers.append(Diagnostic("script_approval_stale", source, "Confirm the current script and scene narration."))
    else:
        evidence.append(script.get("evidence") or episode.registration)

    master = episode.data.get("voice_master")
    decision = episode.voice_decision
    if not isinstance(master, str) or not master:
        blockers.append(Diagnostic("voice_master_missing", source, "Select and approve the master WAV for this script."))
        return
    if decision.get("scope") != scope:
        blockers.append(Diagnostic("voice_scope_mismatch", episode.registration, "The master approval has a different scope."))
    try:
        active_path = local_path(episode.root, (Path(source).parent / master).as_posix())
        approved_path = local_path(episode.root, decision.get("path"))
        matches = active_path == approved_path
        archived = active_path.is_relative_to(episode.root / "review" / "archive")
    except (OSError, ValueError, RuntimeError):
        matches, archived = False, False
    if (archived or not matches or Path(master).suffix.lower() != ".wav" or decision.get("status") != "approved"
            or decision.get("revision") != revision
            or not evidence_exists(episode.root, decision.get("evidence"))
            or not _digest_matches(episode.root, decision.get("path"), decision.get("sha256"))):
        blockers.append(Diagnostic("voice_master_stale", source, "The selected WAV does not match an active approval."))
    else:
        evidence.append(decision.get("evidence") or episode.registration)


def _asset_checks(episode, action, scene, asset_ids, warnings, blockers, evidence):
    source = episode.sources.get("assets", episode.registration)
    selected = set()
    for identity in asset_ids:
        while identity and identity not in selected:
            selected.add(identity)
            row = episode.assets.get(identity)
            if row is None:
                blockers.append(Diagnostic("unknown_asset", source, f"Unknown asset: {identity}."))
                break
            if (row["rights_status"] != "cleared" or row["privacy_status"] not in ("cleared", "not_applicable")
                    or action not in row["use_scope"].split() or not row["rights_evidence"].strip()):
                fallback = row.get("fallback_id")
                detail = f"{identity} lacks documented rights or privacy clearance for {action}."
                if fallback:
                    detail += f" Review fallback {fallback} separately."
                blockers.append(Diagnostic("asset_use_blocked", source, detail))
            elif scene and scene not in row["scene_ids"].split():
                blockers.append(Diagnostic("asset_scope_mismatch", source, f"{identity} is not registered for {scene}."))
            elif identity in asset_ids and any(asset["fallback_id"] == identity for asset in episode.assets.values()):
                warnings.append(Diagnostic("fallback_in_use", source, f"Selected fallback {identity}."))
            evidence.append(f"{source}#{identity}")
            identity = row["parent_asset_id"]


def _review_checks(episode, action, scope, asset_ids, warnings, blockers, evidence):
    records = [row for row in episode.authorizations if row.get("action") == action and row.get("scope") == scope]
    if len(records) > 1:
        blockers.append(Diagnostic("authorization_conflict", episode.registration, "More than one matching authorization."))
    elif not scope or not records or records[0].get("status") != "approved":
        blockers.append(Diagnostic("authorization_missing", episode.registration, "Approve this action and exact scope."))
    else:
        authorization = records[0]
        scene = authorization.get("scene")
        if (authorization.get("revision") != episode.data.get("script_revision")
                or authorization.get("reviewer_role") != "owner" or not authorization.get("date")
                or not evidence_exists(episode.root, authorization.get("evidence"))
                or not isinstance(scene, str) or scene not in episode.scenes
                or authorization.get("scene_sha256") != fingerprint_fields(episode.scenes[scene])):
            blockers.append(Diagnostic("authorization_unverified", episode.registration, "Check owner evidence, revision and scene scope."))
            return None
        if action == "qa-artifact" and not (authorization.get("purpose") and authorization.get("audience")):
            blockers.append(Diagnostic("qa_scope_missing", episode.registration, "Record the review purpose and audience."))
        evidence.append(authorization.get("evidence") or episode.registration)
        if action in ("preview", "prototype"):
            if authorization.get("placeholders") is True and asset_ids:
                blockers.append(Diagnostic("placeholder_only_scope", episode.registration, "This authorization is for neutral placeholders only."))
            elif authorization.get("placeholders") is True:
                warnings.append(Diagnostic("placeholder_in_use", episode.registration, "Use neutral placeholders only."))
            elif not asset_ids:
                warnings.append(Diagnostic("media_unspecified", episode.registration, "No media was selected for this check."))
        return scene
    return None


def evaluate(episode: Episode, action: str, scope: str | None,
             *, asset_ids: tuple[str, ...] = ()) -> CheckResult:
    warnings, blockers, evidence = [], [], [episode.registration]
    if action not in ACTIONS:
        blockers.append(Diagnostic("unknown_action", episode.registration, action))
    evidence.extend(episode.sources.values())
    for item in episode.diagnostics:
        if item.code in ADVISORY_EVIDENCE_CODES or (action == "inspect" and episode.data):
            warnings.append(item)
        else:
            blockers.append(item)
    for rule in episode.rules:
        if rule.status == "candidate":
            warnings.append(Diagnostic(f"candidate_rule_{rule.finding}", rule.path, "Rule is a candidate."))
        elif action in rule.actions and rule.finding != "match":
            blockers.append(Diagnostic(f"approved_rule_{rule.finding}", rule.path, "Check the approved rule or renew approval."))
    scene = None
    if action in REVIEW_ACTIONS:
        scene = _review_checks(episode, action, scope, asset_ids, warnings, blockers, evidence)
    if action in REVIEW_ACTIONS or action == "final-render":
        _asset_checks(episode, action, scene, asset_ids, warnings, blockers, evidence)
    if action == "remotion-trial" and not episode.qualifying_engine_failure:
        blockers.append(Diagnostic("engine_trial_needed", episode.registration, "A documented HyperFrames checklist failure is required."))
    if action in ("official-timing", "final-render"):
        _timing_checks(episode, scope, warnings, blockers, evidence)
    if action == "final-render":
        for key in ("distribution_platform", "audience"):
            if not episode.data.get(key):
                blockers.append(Diagnostic(f"{key}_missing", episode.sources.get("scenes", episode.registration), f"Set {key}."))
        for key in ("technical_qa", "medical_review", "legal_review", "owner_confirmation"):
            blockers.append(Diagnostic(f"{key}_unverified", episode.registration, "Final evidence is not evaluated by M1."))
        blockers.append(Diagnostic("final_execution_unavailable", episode.registration, "Tasks 3–5 are deferred."))
    eligibility = "blocked" if blockers else "eligible_with_warnings" if warnings else "eligible"
    return CheckResult(eligibility, tuple(warnings), tuple(blockers), tuple(dict.fromkeys(evidence)))

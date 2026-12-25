"""Load episode records and report invalid or stale evidence."""

import csv
import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from .profile import DEFAULT_PROFILE, read_profile


@dataclass(frozen=True)
class Diagnostic:
    code: str
    source: str
    detail: str


@dataclass(frozen=True)
class Rule:
    path: str
    status: str
    finding: str
    fingerprint: str | None = None
    expected: str | None = None
    actions: tuple[str, ...] = ()


@dataclass
class Episode:
    root: Path
    id: str
    registration: str
    profile: str = DEFAULT_PROFILE
    sources: dict = field(default_factory=dict)
    data: dict = field(default_factory=dict)
    scenes: dict = field(default_factory=dict)
    claims: dict = field(default_factory=dict)
    assets: dict = field(default_factory=dict)
    history: tuple = ()
    trials: dict = field(default_factory=dict)
    trial_evidence: dict = field(default_factory=dict)
    technical_spike: dict = field(default_factory=dict)
    qualifying_engine_failure: bool = False
    rules: tuple[Rule, ...] = ()
    component_root: str | None = None
    edit: dict = field(default_factory=dict)  # footage-edit: edit.json, {} before the paper edit
    script_decision: dict = field(default_factory=dict)
    voice_decision: dict = field(default_factory=dict)
    authorizations: tuple = ()
    diagnostics: tuple[Diagnostic, ...] = ()


def local_path(root: Path, value: str) -> Path:
    if not isinstance(value, str) or not value:
        raise ValueError("expected a project-relative path")
    path = Path(value)
    if path.is_absolute() or path.drive or ".." in path.parts:
        raise ValueError("expected a project-relative path")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("path resolves outside the workspace")
    return resolved


def file_fingerprint(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint_fields(values: Mapping[str, object]) -> str:
    payload = json.dumps(dict(values), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def read_object(path: Path) -> dict:
    def unique_object(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError(f"duplicate JSON key: {key}")
            value[key] = item
        return value

    with path.open(encoding="utf-8-sig") as stream:
        value = json.load(stream, object_pairs_hook=unique_object)
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def read_csv(path: Path, required: set[str]) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        if not required.issubset(headers) or len(headers) != len(set(headers)):
            raise ValueError("missing or duplicate CSV columns")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("CSV row has the wrong number of columns")
    return rows


def index_rows(rows, key, source, errors):
    indexed = {}
    if not isinstance(rows, list):
        errors.append(Diagnostic("invalid_source", source, "Expected a list of rows."))
        return indexed
    for row_number, row in enumerate(rows, 1):
        identity = row.get(key) if isinstance(row, dict) else None
        if not isinstance(identity, str) or not identity.strip():
            errors.append(Diagnostic("invalid_id", source, f"Row {row_number} needs {key}."))
        elif identity in indexed:
            errors.append(Diagnostic("duplicate_id", source, f"Duplicate {key}: {identity}."))
        else:
            indexed[identity] = row
    return indexed


def read_edit(path):
    """edit.json, or {} when it is missing or unreadable (footage_timing_checks reports that)."""
    try:
        return read_object(path)
    except (OSError, ValueError):
        return {}


def edit_ids(edit):
    """Ids of segments and overlays: footage-edit claims and assets point at these instead of scenes."""
    rows = [row for key in ("segments", "overlays") if isinstance(edit.get(key), list) for row in edit[key]]
    return {row["id"] for row in rows if isinstance(row, dict) and isinstance(row.get("id"), str)}


def check_references(episode, errors):
    known = episode.scenes.keys() | edit_ids(episode.edit)
    for name in ("claims", "assets"):
        index = getattr(episode, name)
        key = f"{name[:-1]}_ids"
        for scene_id, scene in episode.scenes.items():
            references = scene.get(key)
            if not isinstance(references, list) or any(not isinstance(x, str) for x in references):
                errors.append(Diagnostic("invalid_reference", episode.sources["scenes"], f"{scene_id}: {key}."))
                continue
            for identity in references:
                if identity not in index:
                    errors.append(Diagnostic("unknown_reference", episode.sources["scenes"], f"{scene_id} → {identity}."))
                elif scene_id not in index[identity]["scene_ids"].split():
                    errors.append(Diagnostic("conflicting_reference", episode.sources[name], f"{identity} does not include {scene_id}."))
        for identity, row in index.items():
            for scene_id in row["scene_ids"].split():
                if scene_id not in known:
                    errors.append(Diagnostic("unknown_reference", episode.sources[name], f"{identity} → {scene_id}."))
    for key in ("parent_asset_id", "fallback_id"):
        for identity, row in episode.assets.items():
            seen = {identity}
            target = row[key]
            while target:
                if target in seen:
                    errors.append(Diagnostic("cyclic_reference", episode.sources["assets"], f"{identity}: {key} → {target}."))
                    break
                if target not in episode.assets:
                    errors.append(Diagnostic("unknown_reference", episode.sources["assets"], f"{identity}: {key} → {target}."))
                    break
                seen.add(target)
                target = episode.assets[target][key]


def load_rules(root, configuration, source, errors):
    if not isinstance(configuration, dict):
        errors.append(Diagnostic("invalid_rules", source, "Expected a rules object."))
        return None, ()
    # registrations made before 25/12/2026 name rules/, which was a copy of brand/
    component_root = re.sub(r"^rules/", "brand/", str(configuration.get("component_root")))
    if component_root != "brand/components":
        errors.append(Diagnostic("invalid_rules", source, "Expected component_root brand/components."))
    entries = index_rows(configuration.get("files"), "path", source, errors)
    rules = []
    for path, entry in entries.items():
        path = re.sub(r"^rules/", "brand/", path)
        status = entry.get("status")
        if status not in ("approved", "candidate"):
            errors.append(Diagnostic("invalid_rule_status", source, f"{path}: {status}."))
            continue
        approved = status == "approved"
        expected = entry.get("sha256") if approved else None
        actions = entry.get("actions", []) if approved else []
        if approved and (not isinstance(actions, list) or not actions or
                         any(not isinstance(action, str) for action in actions)):
            errors.append(Diagnostic("invalid_rule_scope", source, path))
            actions = []
        try:
            if path not in ("brand/STYLE.md", "brand/tokens.json") and not path.startswith("brand/components/"):
                raise ValueError("path is outside the supported rules locations")
            target = local_path(root, path)
            if not target.is_file():
                rules.append(Rule(path, status, "missing", expected=expected, actions=tuple(actions)))
                continue
            if approved:
                actual = file_fingerprint(target)
                finding = "match" if actual == expected else "mismatch"
                rules.append(Rule(path, status, finding, actual, expected, tuple(actions)))
            else:
                rules.append(Rule(path, status, "unapproved"))
        except (OSError, ValueError, RuntimeError):
            rules.append(Rule(path, status, "unreadable", expected=expected, actions=tuple(actions)))
    return component_root, tuple(rules)


TRIAL_CRITERIA = {"vietnamese-font", "repeatable-seek", "four-beats", "fixed-measurement"}
ADVISORY_EVIDENCE_CODES = {"invalid_spike", "invalid_trial"}


def evidence_exists(root, source):
    try:
        return isinstance(source, str) and local_path(root, source.split("#", 1)[0]).is_file()
    except (OSError, ValueError, RuntimeError):
        return False


def complete_checklist(root, criteria):
    return isinstance(criteria, dict) and all(
        isinstance(criteria.get(key), dict)
        and criteria[key].get("result") in ("pass", "fail")
        and evidence_exists(root, criteria[key].get("evidence"))
        for key in TRIAL_CRITERIA
    )


def read_trial(episode, source, *, checklist):
    target = local_path(episode.root, source)
    if not target.exists():
        return {}
    record = read_object(target)
    outcome = record.get("result")
    if record.get("episode") != episode.id or outcome not in ("pass", "fail", "blocked"):
        raise ValueError("invalid trial identity or outcome")
    criteria = record.get("criteria")
    if checklist and outcome == "pass" and (
        not complete_checklist(episode.root, criteria)
        or any(criteria[key]["result"] != "pass" for key in TRIAL_CRITERIA)
        or not evidence_exists(episode.root, record.get("output"))
    ):
        raise ValueError("pass requires an output and passing evidence for all four criteria")
    if not checklist and outcome in ("pass", "fail") and not evidence_exists(episode.root, record.get("evidence")):
        raise ValueError("result requires a local evidence file")
    return record


def load_trials(episode, definitions, errors):
    for name, source in definitions.items():
        episode.trials[name] = "not_run"
        if source is None:
            continue
        try:
            record = read_trial(episode, source, checklist=name == "hyperframes-s03")
            if not record:
                continue
            outcome = record["result"]
            criteria = record.get("criteria", {})
            episode.trials[name] = outcome
            episode.trial_evidence[name] = source
            if (name == "hyperframes-s03" and outcome == "fail"
                    and record.get("engine") == "HyperFrames" and record.get("scene") == "S03"
                    and record.get("failure_kind") == "engine_checklist"
                    and complete_checklist(episode.root, criteria)):
                episode.qualifying_engine_failure = any(
                    criteria[key]["result"] == "fail" for key in TRIAL_CRITERIA
                )
        except (OSError, ValueError, RuntimeError) as error:
            episode.trials[name] = "unresolved"
            errors.append(Diagnostic("invalid_trial", str(source), str(error)))


def load_episode(root: Path, episode_id: str) -> Episode:
    root = root.resolve()
    source = f"harness/episodes/{episode_id}.json"
    episode = Episode(root, episode_id, source)
    errors = []
    label = source
    try:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", episode_id):
            raise ValueError("invalid episode ID")
        registration = read_object(local_path(root, source))
        if type(registration.get("version")) is not int or registration["version"] != 1:
            episode.diagnostics = (Diagnostic("unsupported_version", source, "Expected episode version 1."),)
            return episode
        if registration.get("episode_id") != episode_id:
            raise ValueError("episode ID does not match registration")
        profile_source = f"episodes/{episode_id}/episode.json"
        episode.profile, profile_error = read_profile(local_path(root, profile_source))
        if profile_error:
            errors.append(Diagnostic("invalid_profile", profile_source, profile_error))
        sources = registration["sources"]
        required = {"scenes", "claims", "assets"}
        if (not isinstance(sources, dict) or not required.issubset(sources)
                or any(not isinstance(sources[key], str) or not sources[key] for key in required)):
            raise ValueError("expected scenes, claims and assets source paths")
        episode.sources = {key: sources[key] for key in ("scenes", "claims", "assets")}
        label = episode.sources["scenes"]
        episode.data = read_object(local_path(root, episode.sources["scenes"]))
        episode.scenes = index_rows(episode.data.get("scenes"), "id", episode.sources["scenes"], errors)
        label = episode.sources["claims"]
        episode.claims = index_rows(read_csv(local_path(root, episode.sources["claims"]), {
            "claim_id", "scene_ids", "medical_status", "legal_status",
        }), "claim_id", episode.sources["claims"], errors)
        label = episode.sources["assets"]
        episode.assets = index_rows(read_csv(local_path(root, episode.sources["assets"]), {
            "asset_id", "scene_ids", "parent_asset_id", "fallback_id", "rights_status",
            "privacy_status", "use_scope", "rights_evidence",
        }), "asset_id", episode.sources["assets"], errors)
        label = source
        if episode.profile == "footage-edit":
            episode.edit = read_edit(local_path(root, f"episodes/{episode_id}/edit.json"))
        check_references(episode, errors)
        for name in ("script_decision", "voice_decision", "trials"):
            if not isinstance(registration.get(name, {}), dict):
                raise ValueError(f"expected {name} object")
        for name in ("history", "authorizations"):
            rows = registration.get(name, [])
            if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
                raise ValueError(f"expected {name} records")
            setattr(episode, name, tuple(rows))
        episode.script_decision = registration.get("script_decision", {})
        episode.voice_decision = registration.get("voice_decision", {})
        load_trials(episode, registration.get("trials", {}), errors)
        spike_path = registration.get("technical_spike")
        if spike_path:
            try:
                spike = read_trial(episode, spike_path, checklist=True)
                if spike and (spike.get("scope") != "technical-prototype" or spike.get("patient_media") is not False
                              or spike.get("engine") != "HyperFrames" or spike.get("scene") != "S03"
                              or spike.get("variant") != "s03-hyperframes-4s5" or spike.get("duration_seconds") != 4.5):
                    raise ValueError("record does not match the neutral 4.5-second S03 spike")
                episode.technical_spike = {"result": spike.get("result", "not_run"), "evidence": spike_path}
            except (OSError, ValueError, RuntimeError) as error:
                episode.technical_spike = {"result": "unresolved", "evidence": spike_path}
                errors.append(Diagnostic("invalid_spike", str(spike_path), str(error)))
        episode.component_root, episode.rules = load_rules(root, registration.get("rules"), source, errors)
    except (OSError, ValueError, KeyError, RuntimeError, csv.Error) as error:
        errors.append(Diagnostic("invalid_source", str(label), str(error)))
    episode.diagnostics = tuple(errors)
    return episode

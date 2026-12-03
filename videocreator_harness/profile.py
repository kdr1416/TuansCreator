"""Episode production profile: which rule set and workflow an episode follows.

Single source: ``episodes/<id>/episode.json`` -> ``"profile"``. A missing file or
field means ``explainer`` (the original article-to-video flow, e.g. tai-kham).
"""

import json
from pathlib import Path

PROFILES = ("explainer", "footage-edit")
DEFAULT_PROFILE = "explainer"


def read_profile(episode_json: Path) -> tuple[str, str | None]:
    """Return (profile, error). On any error the profile falls back to the default."""
    try:
        if not Path(episode_json).is_file():
            return DEFAULT_PROFILE, None
        data = json.loads(Path(episode_json).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        return DEFAULT_PROFILE, f"unreadable episode.json: {error}"
    if not isinstance(data, dict):
        return DEFAULT_PROFILE, "episode.json must be an object"
    value = data.get("profile", DEFAULT_PROFILE)
    if value not in PROFILES:
        return DEFAULT_PROFILE, f"unknown profile {value!r}; expected one of {', '.join(PROFILES)}"
    return value, None


# Rules a profile may never switch off: medical facts, rights and timing provenance.
HARD_LINT_RULES = frozenset({
    "CLAIM_ID_TRACE", "NO_COUNT_UP_OR_RAW_COUNTER", "ASSET_RIGHTS_PENDING",
    "CUE_SINGLE_SOURCE", "INVALID_PROFILE", "PROFILE_RULES_INVALID",
})


def load_profile_rules(root: Path, profile: str) -> tuple[dict, str | None]:
    """Read ``core/profiles/<profile>/rules.json``. Missing file -> empty config."""
    path = Path(root) / "core" / "profiles" / profile / "rules.json"
    if not path.is_file():
        return {}, None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        return {}, f"unreadable {path.name}: {error}"
    if not isinstance(data, dict):
        return {}, "rules.json must be an object"
    disabled = data.get("lint_scene", {}).get("disabled", [])
    if not isinstance(disabled, list) or any(not isinstance(code, str) for code in disabled):
        return {}, "lint_scene.disabled must be a list of rule codes"
    hard = sorted(HARD_LINT_RULES.intersection(disabled))
    if hard:
        return {}, f"profile cannot disable hard rules: {', '.join(hard)}"
    return data, None

"""Episode production profile: which rule set and workflow an episode follows.

Single source: ``episodes/<id>/episode.json`` -> ``"profile"``. A missing file or
field means ``explainer`` (the original article-to-video flow, e.g. tai-kham).
"""

import json
import re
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


# Effects a style may switch on beyond the profile (engines/remotion/src/layers/Punchy.tsx).
STYLE_EFFECTS = frozenset({"mono", "invert", "alert", "speedlines", "punchzoom", "shake", "mark", "sparkle", "burst", "spam", "drop", "reveal", "stamp", "snap", "highlight", "countup", "stone", "warp", "press", "swell", "review", "glitch", "shockwave", "warmglow", "sunrays", "heartbeat", "shine", "softring", "hearts", "stars", "chroma", "cinebars", "dolly", "ghost", "focuspull", "spotlight", "lightleak", "float", "fill-blur"})
STYLE_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def read_style(episode_json: Path) -> tuple[str | None, str | None]:
    """Return (style, error) from ``episode.json`` -> ``"style"`` (optional; None = profile default)."""
    try:
        data = json.loads(Path(episode_json).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None, None  # read_profile already reports an unreadable file
    value = data.get("style") if isinstance(data, dict) else None
    if value is None:
        return None, None
    if not isinstance(value, str) or not STYLE_NAME.fullmatch(value):
        return None, f"invalid style {value!r}"
    return value, None


def style_rules_path(root: Path, style: str, profile: str) -> Path:
    return Path(root) / "core" / "profiles" / profile / "styles" / f"{style}.json"


def load_style_rules(root: Path, style: str, profile: str) -> tuple[dict, str | None]:
    """Read ``core/profiles/<profile>/styles/<style>.json`` (style doc lives in brand/styles/).
    Only overrides thresholds; hard rules stay."""
    path = style_rules_path(root, style, profile)
    if not path.is_file():
        return {}, f"unknown style {style!r} (no {path.name})"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        return {}, f"unreadable {path.name}: {error}"
    if not isinstance(data, dict) or data.get("extends") != profile:
        return {}, f"style {style!r} does not extend profile {profile!r}"
    if not isinstance(data.get("lint_edit", {}), dict):
        return {}, "style lint_edit must be an object"
    effects = data.get("effects", [])
    if not isinstance(effects, list) or not set(effects) <= STYLE_EFFECTS:
        return {}, f"style effects must be a list of: {', '.join(sorted(STYLE_EFFECTS))}"
    opt_in = data.get("opt_in", [])
    if not isinstance(opt_in, list) or not set(opt_in) <= set(effects):
        return {}, "style opt_in must list enabled effects"
    return data, None

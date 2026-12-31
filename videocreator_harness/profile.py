"""Episode production profile: which rule set and workflow an episode follows.

Single source: ``episodes/<id>/episode.json`` -> ``"profile"``. A missing file or
field means ``explainer`` (the original article-to-video flow, e.g. tai-kham).
"""

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("explainer", "footage-edit")
DEFAULT_PROFILE = "explainer"


def data_root(root: Path) -> Path:
    """Where brand/settings.json and core/profiles are read from: VIDEO_SETTINGS_ROOT stands in for this repo only (tests)."""
    other = os.environ.get("VIDEO_SETTINGS_ROOT")
    return Path(other) if other and Path(root).resolve() == ROOT else Path(root)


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

# Taste and habit rules whose level (off / warn / block) people set in rules.json or the style file.
# An allow-list: the locks (claims, privacy, flicker) and build errors are not in it.
TASTE_LINT_RULES = frozenset("""
SFX_GAP SFX_KIND_MAX FX_IN_BROLL FX_ONCE FX_OVERLAP FX_OPT_IN FX_LENGTH FX_BROLL_GAP ZOOM_LIMIT WORD_BOUNDARY
MIN_SEGMENT CUT_TIGHT TRANSCRIPT_SPELLING CLAIM_PENDING TEXT_OVERLAY_LENGTH
TEXT_OVERLAY_DENSITY BROLL_STATIC BROLL_HOLD BROLL_CUT_GAP BROLL_GAP CAPTION_MIN_DURATION HOLD_DURATION_CHECK
SCHEMATIC_BADGE_AND_SOURCE MULTI_LAYER_CHOREOGRAPHY KIT_IMPORT_REQUIRED ACCENT_REPEATED
ACCENT_UNSPOKEN ACCENT_SHORT ACCENT_OVERLAP ACCENT_TAIL_ON_BROLL CAPTION_UNDER_ACCENT CAPTION_SHORT CAPTION_LINES
CAPTION_DROPPED CAPTION_ON_ACCENT CAPTION_ECHO TEXT_SPEECH_SYNC MOTION_REPEAT SOURCE_CUT VOICE_LEVEL INBOX_UNUSED
KEEP_ON_FOOTAGE
""".split())
EXPLAINER_LEVELS = frozenset({"HOLD_DURATION_CHECK", "CAPTION_MIN_DURATION", "MULTI_LAYER_CHOREOGRAPHY"})
LEVELS = ("off", "warn", "block")


def check_shape(data: dict) -> str | None:
    """What a kind's file holds outside "settings", by type; the message names the key."""
    number = lambda value: isinstance(value, (int, float)) and not isinstance(value, bool)
    for key in ("uses", "effects", "opt_in", "opt_in_an"):
        value = data.get(key) or [] if key == "uses" else data.get(key, [])  # uses: null is a file from before the mold
        if not (isinstance(value, list) and all(isinstance(name, str) for name in value)):
            return f"{key} must be a list of names"
    for key in ("lint_edit", "lint_scene", "levels"):
        if not isinstance(data.get(key, {}), dict):
            return f"{key} must be an object"
    for key, value in data.get("lint_edit", {}).items():
        if not (number(value) or isinstance(value, dict) and all(map(number, value.values()))):
            return f"lint_edit.{key} must be a number"
    disabled = data.get("lint_scene", {}).get("disabled", [])
    if not isinstance(disabled, list) or any(not isinstance(code, str) for code in disabled):
        return "lint_scene.disabled must be a list of rule codes"
    return None


def check_levels(data: dict, profile: str) -> str | None:
    levels = data.get("levels", {})
    if not isinstance(levels, dict):
        return "levels must be an object"
    locked = sorted(set(levels) - (EXPLAINER_LEVELS if profile == "explainer" else TASTE_LINT_RULES))
    if locked:
        return f"levels cannot change: {', '.join(locked)}"
    bad = sorted(code for code, level in levels.items() if level not in LEVELS)
    return f"levels must be one of {', '.join(LEVELS)}: {', '.join(bad)}" if bad else None


def merge_levels(rules: dict, style_rules: dict) -> dict[str, str]:
    return {**rules.get("levels", {}), **style_rules.get("levels", {})}


def load_profile_rules(root: Path, profile: str) -> tuple[dict, str | None]:
    """Read ``core/profiles/<profile>/rules.json``. Missing file -> empty config."""
    path = data_root(root) / "core" / "profiles" / profile / "rules.json"
    if not path.is_file():
        return {}, None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        return {}, f"unreadable {path.name}: {error}"
    if not isinstance(data, dict):
        return {}, "rules.json must be an object"
    if error := check_shape(data):
        return {}, error
    hard = sorted(HARD_LINT_RULES.intersection(data.get("lint_scene", {}).get("disabled", [])))
    if hard:
        return {}, f"profile cannot disable hard rules: {', '.join(hard)}"
    error = check_levels(data, profile)
    return ({}, error) if error else (data, None)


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
    return data_root(root) / "core" / "profiles" / profile / "styles" / f"{style}.json"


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
    if error := check_shape(data):
        return {}, f"style {error}"
    effects = data.get("effects", [])
    if not set(effects) <= STYLE_EFFECTS:
        return {}, f"style effects must be a list of: {', '.join(sorted(STYLE_EFFECTS))}"
    opt_in = data.get("opt_in", [])
    if not set(opt_in) <= set(effects):
        return {}, "style opt_in must list enabled effects"
    error = check_levels(data, profile)
    return ({}, error) if error else (data, None)

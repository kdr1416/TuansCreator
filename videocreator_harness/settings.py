"""Numbers people tune: brand/settings.json, then "settings" of the kind of video (core/profiles/<profile>/rules.json), then of its
style (styles/<style>.json); the later file wins and writes only what differs. .md files name them as {group.key}.

    python -B -m videocreator_harness.settings <file.md> [--profile explainer] [--style footage-edit-punchy]     print the file with its numbers

Other names: {lint.<key>} (rules.json of the kind, the style's file wins), {css.<token>} (brand/components/edopi-tokens.css)
and {fx.<place>} (the effects of explainer videos that are on, by the place they are used). A missing key, a wrong type or broken JSON stops with the key's name.
VIDEO_SETTINGS_ROOT=<folder laid out like the repo> stands in for these files (tests use the shipped numbers, not what the person tunes).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from videocreator_harness.profile import PROFILES, check_shape, data_root, load_profile_rules, load_style_rules, read_profile, read_style

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"\{([a-z_]+(?:\.[A-Za-z0-9_-]+)+)\}")
PROFILE = "footage-edit"
# number: num, [low, high]: pair, true/false: bool, text: str; "either": number or pair; "map"/"list": of texts
KEYS = {
    "caption": {"size": "num", "top": "num", "shadow": "bool", "phrase": "bool", "min_sec": "num", "max_chars": "num", "font": "str"},
    "accent": {"top": "num", "min_sec": "num", "size": "num", "icon_px": "num", "lower_third_sec": "num"},
    "broll": {"zoom_max": "num"},
    "effects": {"sec": "either-map", "mono_max_sec": "num", "speedlines_sec": "pair", "sound": "map"},
    "sfx": {"impact_db": "pair", "transition_db": "pair", "ui_db": "pair", "broll_volume": "num", "per_accent": "bool"},
    "master": {"lufs": "num", "peak_db": "num"},
    "drawing": {"style": "str", "step_sec": "num", "ai_images": "str"},
    "explainer": {"hold_sec": "num", "scene_sec": "pair", "lead_sec": "num", "red_every_sec": "pair", "ring_max": "num",
                  "pop_rate": "num", "kick_db": "num", "sfx_db": "num"},
    "work": {"hooks": "pair", "cta": "bool", "batch": "pair", "score_min": "num"},
    "words": {"fillers": "list", "spoken_forms": "map"},
}
SHARED_ONLY = {"words", "caption.font"}  # one value for every kind of video
SHARED = "brand/settings.json"
# the fifteen effects of explainer videos by the place they are used; "effects" in the profile's rules.json lists the ones that are on
EXPLAINER_EFFECTS = {"cut": ("punch", "whip", "flash"), "enter": ("iris", "push", "pop", "split", "fade"),
                     "accent": ("slam", "pop", "mask", "marker", "underline", "stack"), "point": ("circle", "arrow")}
SHOW = {True: "bật", False: "tắt", None: "—", "accent": "theo chữ nhấn đi kèm"}


def _is(value, kind: str) -> bool:
    if kind == "num":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "pair":
        return isinstance(value, list) and len(value) == 2 and all(_is(v, "num") for v in value) and value[0] <= value[1]
    if kind == "list":
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    if kind == "map":
        return isinstance(value, dict) and all(v is None or isinstance(v, str) for v in value.values())
    if kind == "either-map":
        return isinstance(value, dict) and all(_is(v, "num") or _is(v, "pair") for v in value.values())
    return isinstance(value, {"bool": bool, "str": str}[kind])


def read(path: Path) -> dict:
    """The settings in this file, every key checked."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read {path}: {error}") from error
    for group, keys in KEYS.items():
        values = data.get(group) if isinstance(data, dict) else None
        if not isinstance(values, dict):
            raise ValueError(f"{path}: {group} is missing")
        for key, kind in keys.items():
            if key not in values:
                raise ValueError(f"{path}: {group}.{key} is missing")
            if not _is(values[key], kind):
                raise ValueError(f"{path}: {group}.{key} has a wrong value: {values[key]!r}")
    return data


def _kind(profile: str | None, style: str | None) -> tuple[str | None, str | None]:
    """A style alone belongs to footage-edit; a profile's own name is not a style."""
    if style in PROFILES:
        return profile or style, None
    return profile or (PROFILE if style else None), style


def _paths(profile: str, style: str | None) -> list[str]:
    folder = f"core/profiles/{profile}"
    return [f"{folder}/rules.json"] + ([f"{folder}/styles/{style}.json"] if style else [])


def _record(root: Path, path: str) -> dict:
    """A kind's file; no rules.json is an empty one, any other fault names the file."""
    file = data_root(root) / path
    if not file.is_file() and file.name == "rules.json":
        return {}
    try:
        data = json.loads(file.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read {path}: {error}") from error
    if not isinstance(data, dict):
        raise ValueError(f"{path} must be an object")
    if error := check_shape(data):
        raise ValueError(f"{path}: {error}")
    return data


def _check_layer(path: str, layer, uses: list[str], shared: dict) -> None:
    if not isinstance(layer, dict):
        raise ValueError(f"{path}: settings must be an object")
    for group, values in layer.items():
        if not isinstance(values, dict):
            raise ValueError(f"{path}: {group} must be an object")
        if group not in KEYS or group not in uses or group in SHARED_ONLY:
            raise ValueError(f"{path}: {', '.join(f'{group}.{key}' for key in values) or group} cannot be set for this kind of video")
        for key, value in values.items():
            name, kind = f"{group}.{key}", KEYS[group].get(key)
            if not kind or name in SHARED_ONLY:
                raise ValueError(f"{path}: {name} cannot be set for this kind of video")
            if not _is(value, kind):
                raise ValueError(f"{path}: {name} has a wrong value: {value!r}")
            if unknown := set(value) - set(shared[group][key]) if kind.endswith("map") else None:
                raise ValueError(f"{path}: {name} has no {', '.join(sorted(unknown))}")


def layers(root: Path, profile: str | None, style: str | None) -> list[tuple[str, dict]]:
    """[(file, its numbers)] low to high; the shared file first and whole."""
    shared = read(data_root(root) / SHARED)
    found, uses = [(SHARED, shared)], None
    profile, style = _kind(profile, style)
    for path in _paths(profile, style) if profile else []:
        record = _record(root, path)
        uses = uses or record.get("uses") or list(KEYS)  # a style uses its profile's groups; files from before the mold: all
        layer = record.get("settings", {})
        _check_layer(path, layer, uses, shared)
        found.append((path, layer))
    return found


def merge(low: dict, high: dict) -> dict:
    """Both, key by key at every depth; the higher layer wins."""
    return {**low, **{key: merge(low[key], value) if isinstance(value, dict) else value for key, value in high.items()}}


def load(root: Path = ROOT, profile: str | None = None, style: str | None = None) -> dict:
    """The numbers of one kind of video; no profile and no style: the shared ones."""
    merged = {}
    for _, layer in layers(root, profile, style):
        merged = merge(merged, layer) if merged else layer
    return merged


def episode_kind(directory: Path) -> tuple[str, str | None]:
    """(profile, style) of an episode folder; no episode.json: the default profile."""
    file = Path(directory) / "episode.json"
    (profile, error), (style, style_error) = read_profile(file), read_style(file)
    if error or style_error:
        raise ValueError(f"{file}: {error or style_error}")
    return profile, style


def for_episode(directory: Path, root: Path = ROOT) -> dict:
    return load(root, *episode_kind(directory))


def kinds(root: Path = ROOT) -> list[dict]:
    """Every kind of video, read from the files: each profile, then its styles. A broken file is listed by its id; load() tells what is wrong."""
    found, seen = [], {"shared": SHARED}

    def add(path: str, profile: str, style: str | None, parent: dict) -> dict:
        kind = style or profile
        if kind in seen:
            raise ValueError(f"{seen[kind]} and {path} have the same name: {kind}")
        seen[kind] = path
        try:
            record = _record(root, path)
        except ValueError:
            record = {}
        source = parent if style else record
        found.append({"id": kind, "profile": profile, "style": style, "name": record.get("name") or kind, "about": record.get("about") or "",
                      "engine": source.get("engine"), "uses": source.get("uses") or list(KEYS), "files": _paths(profile, style)})
        return found[-1]

    for rules in sorted((data_root(root) / "core" / "profiles").glob("*/rules.json")):
        profile = rules.parent.name
        parent = add(_paths(profile, None)[0], profile, None, {})
        for file in sorted((rules.parent / "styles").glob("*.json")):
            add(_paths(profile, file.stem)[1], profile, file.stem, parent)
    return found


def lint_thresholds(root: Path = ROOT, style: str | None = None, profile: str = PROFILE) -> dict:
    """The lint thresholds of a profile; the style's own win."""
    _, style = _kind(profile, style)
    paths = _paths(profile, style)
    (rules, error), (style_rules, style_error) = load_profile_rules(root, profile), load_style_rules(root, style, profile) if style else ({}, None)
    if error or style_error:
        raise ValueError(f"{paths[0]}: {error}" if error else f"{paths[1]}: {style_error}")
    return merge(rules.get("lint_edit", {}), style_rules.get("lint_edit", {}))


def explainer_effects(root: Path = ROOT, on: bool = True) -> list[str]:
    """The effects of explainer videos that are on, or off; a file without the list has all of them on."""
    every = list(dict.fromkeys(name for names in EXPLAINER_EFFECTS.values() for name in names))
    enabled = _record(root, _paths("explainer", None)[0]).get("effects", every)
    return [name for name in every if (name in enabled) == on]


def resolve(name: str, root: Path = ROOT, style: str | None = None, profile: str | None = None):
    group, _, key = name.partition(".")
    if group == "css":
        css = (Path(root) / "brand" / "components" / "edopi-tokens.css").read_text(encoding="utf-8")
        if found := re.search(rf"^\s*--{re.escape(key)}:\s*([^;]+);", css, re.M):
            return found[1].strip()
        raise ValueError(f"unknown name {name}")
    if group == "fx" and key in EXPLAINER_EFFECTS:
        enabled = explainer_effects(root)
        return ", ".join(name for name in EXPLAINER_EFFECTS[key] if name in enabled) or "không dùng"
    value = {"lint": lint_thresholds(root, style, _kind(profile, style)[0] or PROFILE)} if group == "lint" else load(root, profile, style)
    for part in name.split("."):
        if not isinstance(value, dict) or part not in value:
            raise ValueError(f"unknown name {name}")
        value = value[part]
    return value


def show(value) -> str:
    """The way people read it: 0.8 → 0,8 · [4, 7] → 4–7 · true → bật."""
    if isinstance(value, bool) or value is None or value == "accent":
        return SHOW[value]
    if isinstance(value, (int, float)):
        return f"{value:g}".replace(".", ",").replace("-", "−")
    if isinstance(value, list):
        numbers = len(value) == 2 and not isinstance(value[0], str)
        return (" đến " if value[0] < 0 else "–").join(map(show, value)) if numbers else ", ".join(map(show, value))
    if isinstance(value, dict):
        return ", ".join(f"{k} {show(v)}" for k, v in value.items())
    return str(value)


def names(text: str) -> list[str]:
    return list(dict.fromkeys(NAME.findall(text)))


def fill(text: str, root: Path = ROOT, style: str | None = None, profile: str | None = None) -> str:
    return NAME.sub(lambda m: show(resolve(m[1], root, style, profile)), text)


def caption_style(edit: dict, numbers: dict | None = None) -> dict:
    """captionStyle of an edit.json; "settings" takes the look in ``numbers`` (default: the shared ones), an episode's own numbers stay."""
    style = edit.get("captionStyle") or {}
    if style == "settings":
        caption = (numbers or load())["caption"]
        return {key: caption[key] for key in ("size", "top", "shadow", "phrase")}
    if not isinstance(style, dict):
        raise ValueError(f'captionStyle must be an object or "settings", not {style!r}')
    return style


def caption_font(root: Path = ROOT) -> dict:
    """The caption font chosen in caption.font: its row in brand/fonts/fonts.json ("weight": variable fonts; "wide": letter
    width against Bebas)."""
    chosen = load(root)["caption"]["font"]
    path = Path(root) / "brand" / "fonts" / "fonts.json"
    fonts = {font["id"]: font for font in json.loads(path.read_text(encoding="utf-8"))}
    if chosen not in fonts:
        raise ValueError(f"caption.font: no font {chosen!r} in {path} ({', '.join(fonts)})")
    return fonts[chosen]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", type=Path)
    parser.add_argument("--profile", help="episode.json → profile")
    parser.add_argument("--style", help="episode.json → style")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(fill(args.file.read_text(encoding="utf-8"), style=args.style, profile=args.profile))
    except (OSError, ValueError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

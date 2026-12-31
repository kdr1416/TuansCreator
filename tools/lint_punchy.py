"""Lint for style effects (footage-edit-punchy, brand/rules/effects.md).

Called by lint_edit after the base overlay checks. Times are video seconds.
"""

from typing import Any, Callable

from videocreator_harness import settings

FX_TYPES = ("mono", "invert", "alert", "speedlines", "punchzoom", "shake", "glitch", "shockwave", "warmglow", "sunrays", "heartbeat", "shine", "softring", "hearts", "stars", "chroma", "cinebars", "dolly", "ghost", "focuspull", "spotlight", "lightleak")
CAMERA = ("punchzoom", "shake", "heartbeat", "dolly", "ghost", "focuspull", "spotlight")  # move the A-roll: one at a time (OVERLAY_RANGE keeps it inside its segment)
ONCE = ("mono", "invert", "spam")  # Owner 03/12/2026: mono/invert 0–1 per video; spam ≤ 1 per episode
MAX_LEN = {"spam": 1.5}  # mono: effects.mono_max_sec of the episode
FLASH_WINDOW = (-4 / 30, 8 / 30)  # cut flash covers ~4 frames before and 8 after the cut
FLICKER_MAX = 3  # anti-flash: ≤ 3 flickers in any 1s (flash + invert + red alert)
INVERT_BLINK = 0.2  # second invert blink starts 6 frames after the first
AMBIENT = ("warmglow", "sunrays", "heartbeat", "hearts", "lightleak")  # mood lights: one at a time
OFF_BROLL = ("burst", "spam", "stamp", "countup", "review")  # strong accents also stay off B-roll (Owner 03/12/2026)


def used_effect(ov: dict[str, Any]) -> list[str]:
    """Style effects an overlay asks for (names match profile.STYLE_EFFECTS)."""
    used = []
    if ov.get("type") == "fx":
        used.append(ov.get("fx"))
    if ov.get("mark") is not None:
        used.append("mark")
    if ov.get("motion") in ("sparkle", "burst", "spam", "drop", "reveal", "stamp", "snap", "highlight", "countup", "stone", "warp", "press", "swell"):
        used.append(ov["motion"])
    if ov.get("type") == "review":
        used.append("review")
    if ov.get("enter") == "float":
        used.append("float")
    if ov.get("fill") == "blur":
        used.append("fill-blur")
    return used


def check_style_effects(
    items: list[tuple[float, float, str, dict[str, Any]]],
    flash_cuts: list[float],
    effects: frozenset[str],
    block: Callable[[str, str], None],
    warn: Callable[[str, str], None],
    broll_gap: float = 1.5,
    locked: frozenset[str] = frozenset(),
    mono_max: float | None = None,
) -> None:
    """items: (start, end, where, overlay) for every overlay that passed the base checks.
    Owner 03/12/2026: frame effects and burst/spam stay off B-roll and keep ``broll_gap`` seconds from it.
    mono_max: the episode's longest black-and-white stretch (default: the shared one)."""
    longest = {**MAX_LEN, "mono": settings.load()["effects"]["mono_max_sec"] if mono_max is None else mono_max}
    brolls = [(a, b, w) for a, b, w, ov in items if ov.get("type") == "broll"]
    counts: dict[str, list[str]] = {}
    windows: list[tuple[float, float, str, str]] = []  # mono/invert/alert spans
    moves: list[tuple[float, float, str, str]] = []  # punchzoom/shake spans
    moods: list[tuple[float, float, str, str]] = []  # warmglow/sunrays/heartbeat/hearts spans
    flickers = [(t, f"flash cut at {t:.2f}s") for t in flash_cuts]
    for start, end, where, ov in items:
        for name in used_effect(ov):
            if name not in effects:
                block("STYLE_EFFECT", f"{where}: {name!r} is not enabled by the episode style.")
            elif name in locked:  # Owner 04/12/2026: opt-in effects need an approved override per episode
                block("FX_OPT_IN", f"{where}: {name!r} needs an episode.json override "
                                   f"(rule 'brand:styles/<style>:{name}', reason, approved_by).")
            counts.setdefault(name, []).append(where)
        if ov.get("type") == "fx" and ov.get("fx") not in FX_TYPES:
            block("EDIT_SCHEMA", f"{where}: fx must be one of {', '.join(FX_TYPES)}.")
        if ov.get("mark") is not None and (ov.get("type") != "text" or ov["mark"] not in ("x", "check", "warn", "implant")):
            block("EDIT_SCHEMA", f"{where}: 'mark' (x | check | warn | implant) only goes on a text accent.")
        name = ov.get("fx") if ov.get("type") == "fx" else ov.get("motion")
        if name in longest and end - start > longest[name] + 1e-6:
            warn("FX_LENGTH", f"{where}: {name} runs {end - start:.1f}s (> {longest[name]}s).")
        if ov.get("type") == "fx" or name in OFF_BROLL:
            for b0, b1, bw in brolls:
                if start < b1 - 1e-6 and b0 < end - 1e-6:
                    block("FX_IN_BROLL", f"{where}: {name} runs over B-roll {bw}; keep it on the footage only.")
                # punchzoom holds to the cut, so its end may meet the next B-roll (Owner G4 12/12/2026)
                elif min(abs(start - b1), abs(b0 - end) if name != "punchzoom" else broll_gap) < broll_gap - 1e-6:
                    warn("FX_BROLL_GAP", f"{where}: {name} within {broll_gap}s of B-roll {bw} (too busy).")
        if ov.get("type") == "fx" and name in CAMERA:
            moves.append((start, end, where, name))
        if ov.get("type") == "fx" and name in AMBIENT:
            moods.append((start, end, where, name))
        if ov.get("type") == "fx" and name in ("mono", "invert", "alert", "glitch"):
            windows.append((start, end, where, name))
            flickers.append((start, f"{where} {name}"))
            if name == "invert":
                flickers.append((start + INVERT_BLINK, f"{where} invert (2nd blink)"))
    for name in ONCE:
        if len(counts.get(name, [])) > 1:
            block("FX_ONCE", f"{name} used {len(counts[name])}× ({', '.join(counts[name])}); at most once per video.")
    for spans in (sorted(windows), sorted(moves), sorted(moods)):
        for (a0, a1, aw, an), (b0, b1, bw, bn) in zip(spans, spans[1:]):
            if b0 < a1 - 1e-6:
                block("FX_OVERLAP", f"{bw}: {bn} overlaps {aw} {an}.")
    for a0, a1, aw, an in windows:
        for cut in flash_cuts:
            if a0 < cut + FLASH_WINDOW[1] and cut + FLASH_WINDOW[0] < a1:
                block("FX_OVERLAP", f"{aw}: {an} overlaps the flash cut at {cut:.2f}s.")
    flickers.sort()
    for i, (t, label) in enumerate(flickers):
        inside = [x for x in flickers[i:] if x[0] < t + 1 - 1e-6]
        if len(inside) > FLICKER_MAX:
            block("FLICKER_RATE", f"{len(inside)} flickers within 1s from {label} (max {FLICKER_MAX}).")
            break

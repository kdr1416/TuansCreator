"""Lint text accents against the speech (footage-edit; Owner 06/12/2026).

Called by lint_edit after the base overlay checks. Times are seconds from the segment start.

- TEXT_SPEECH_SYNC: the accent (its *red* part at ``hotAt`` when set) shows up well before the speaker says it,
  or more than ``LATE_MAX`` after (accents trailing the voice read as out of sync).
- ACCENT_UNSPOKEN: no word of the accent is said around it; fine for a paraphrase, wrong when the accent sits on
  another segment than the words it echoes.
- CAPTION_ECHO: with ``captionStyle.yieldTo`` the caption is hidden under the accent; if the accent ends before the
  speaker has finished the red phrase, the caption pops back up on that very phrase.
- KEEP_ON_FOOTAGE / ACCENT_REPEATED: ``keepCaptions`` is for accents over B-roll, and the caption kept there must not
  read out the phrase the accent shows (Owner 24/12/2026).
- MOTION_REPEAT: two neighbouring punchy accents enter with the same motion (a ``pairWith`` pair is fine).

Accents that paraphrase the speech get only ACCENT_UNSPOKEN.
"""

from __future__ import annotations

import re
from typing import Any, Callable

PUNCHY_LINE = ("pop", "drop", "reveal", "stamp", "snap", "stone", "warp", "press", "swell")
SEARCH_PAD = 1.0  # look for the spoken phrase this far around the accent window
ECHO_TOL = 0.1
LATE_MAX = 0.25  # the red part may land at most this long after its first spoken word


def red_words(text: str, norm: Callable[[str], str]) -> list[str]:
    hot = re.findall(r"\*([^*]+)\*", text)
    return norm(" ".join(hot) if hot else text).split()


def spoken_at(red: list[str], words: list[tuple[str, float, float]], lo: float, hi: float) -> tuple[float, float | None] | None:
    """(start, end) of the red phrase spoken in [lo, hi]; end is None when only its first word matched."""
    if not red:
        return None
    near = [w for w in words if lo <= w[1] <= hi]
    n = len(red)
    for i in range(len(near) - n + 1):
        if [w[0] for w in near[i:i + n]] == red:
            return near[i][1], near[i + n - 1][2]
    first = next((w for w in near if w[0] == red[0]), None)
    return (first[1], None) if first else None


def check_accent_timing(
    accents: list[tuple[str, dict[str, Any], list[tuple[str, float, float]]]],
    norm: Callable[[str], str],
    lead_max: float,
    yield_captions: bool,
    warn: Callable[[str, str], None],
) -> None:
    """accents: (where, overlay, words) with words = (normalized word, start, end) relative to the segment start."""
    for where, ov, words in accents:
        start, end = float(ov["start"]), float(ov["end"])
        hit = spoken_at(red_words(str(ov.get("text", "")), norm), words, start - SEARCH_PAD, end + SEARCH_PAD)
        if hit is None:
            text = norm(str(ov.get("text", "")).replace("*", "")).split()
            lo, hi = start - SEARCH_PAD, end + SEARCH_PAD
            if text and not any(w[0] in text for w in words if lo <= w[1] <= hi):
                warn("ACCENT_UNSPOKEN", f"{where}: none of its words is said within {SEARCH_PAD:.0f}s; "
                                        "check it sits on the segment that says it.")
            continue
        said, done = hit
        shown = start + float(ov.get("hotAt") or 0)
        if ov.get("beats"):  # `say` accent (plan_edit): the first *red* run enters on its beat
            runs = [n % 2 == 1 for n, part in enumerate(str(ov.get("text", "")).split("*")) if part.split()]
            shown = start + float(ov["beats"][runs.index(True) if True in runs[:len(ov["beats"])] else 0])
        if said - shown > lead_max + 1e-6:
            fix = "hotAt" if ov.get("hotAt") is not None else "start"
            warn("TEXT_SPEECH_SYNC", f"{where}: red part shows at {shown:.2f}s, {said - shown:.1f}s before it is said "
                                     f"({said:.2f}s, > {lead_max}s); move {fix} to the spoken word.")
        elif shown - said > LATE_MAX + 1e-6:
            fix = "hotAt" if ov.get("hotAt") is not None else "start"
            warn("TEXT_SPEECH_SYNC", f"{where}: red part shows at {shown:.2f}s, {shown - said:.2f}s after it is said "
                                     f"({said:.2f}s, > {LATE_MAX}s); move {fix} to the spoken word.")
        if yield_captions and done is not None and end < done - ECHO_TOL:
            warn("CAPTION_ECHO", f"{where}: ends at {end:.2f}s while the phrase is still being said (until {done:.2f}s); "
                                 "the caption pops back on it. End the accent after the phrase.")


def check_kept_captions(edit: dict[str, Any], planned: dict[str, Any], fps: int, norm: Callable[[str], str],
                        warn: Callable[[str, str], None]) -> None:
    """planned: plan_edit.plan() of ``edit``; looks at the accents that keep the caption on screen."""
    starts, t = {}, 0.0
    for seg in edit["segments"]:
        starts[seg["id"]] = t
        t += float(seg["out"]) - float(seg["in"])
    timed = [(starts[ov["segment"]] + float(ov["start"]), starts[ov["segment"]] + float(ov["end"]), ov)
             for ov in planned["overlays"] if ov.get("segment") in starts and "start" in ov and "end" in ov]
    brolls = [(a, b) for a, b, ov in timed if ov.get("type") == "broll"]
    for a, b, ov in timed:
        if ov.get("type") != "text" or not ov.get("keepCaptions"):
            continue
        if not any(x < b and a < y for x, y in brolls):
            warn("KEEP_ON_FOOTAGE", f"overlay {ov['id']}: keepCaptions is only for accents over B-roll; "
                                    "on footage the caption hides under the accent.")
        phrase = " ".join(red_words(str(ov["text"]), norm))
        for cap in planned["captions"] or []:
            if (cap["startFrame"] / fps < b and a < (cap["endFrame"] + 1) / fps
                    and f" {phrase} " in f" {norm(cap['text'])} "):
                warn("ACCENT_REPEATED", f"overlay {ov['id']}: caption '{cap['text']}' repeats '{phrase}' while the accent "
                                        "shows it; leave those words out of the card.")


def check_motion_repeat(texts: list[tuple[float, str, dict[str, Any]]], warn: Callable[[str, str], None]) -> None:
    """texts: (video time, where, overlay) for every text accent of a punchy style."""
    last: tuple[str, dict[str, Any]] | None = None
    for _, where, ov in sorted(texts, key=lambda t: t[0]):
        motion = ov.get("motion") or "pop"
        if last is not None and motion in PUNCHY_LINE and motion == (last[1].get("motion") or "pop") \
                and ov.get("pairWith") != last[1].get("id"):
            warn("MOTION_REPEAT", f"{where}: enters with {motion!r} like the previous accent {last[0]}; "
                                  "vary the motion (or pairWith for a before/after pair).")
        last = (where, ov)

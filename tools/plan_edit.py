"""Caption and accent planner for footage-edit (bộ xếp; Owner 09/12/2026).

Used by build_edit (props) and lint_edit (blocking issues), so what lint checks is what renders.

Accents (text/icon overlays) may give ``say``: the words spoken for them in their segment ("con nói trời ơi mình
*sợ hết*"). The planner then sets ``start`` on the first said word and ``end`` at max(last word + ACCENT_TAIL_SEC,
first shown + accent.min_sec). Text follows the speech (Owner 09/12/2026): ``leadAt`` and ``beats`` (one per run of
plain / *red* words in ``text``) are the seconds after ``start`` when the lead and each run are said — the run's first
word found in the said words (the *starred* say word for a red run), else with the run before (lead: any of its words,
else at ``start``). A text accent then stays until just before the next caption or accent (no gap, no overlap), and may
run past its cut (it is a timeline layer; captions after the cut wait for it). A caption-anchored icon shows and leaves
with the card it sits on. SFX with ``on: <overlay id>`` land ``start`` seconds after that overlay's last beat
(``beat``: index) or its start (icons).

Captions with ``captionStyle.phrase`` (cards given by hand in ``captions``, "|" splits cards, "BN:" = patient):
- a card appears when its first word is spoken, never across a cut, never while a text accent is shown;
- a card whose words are all said while an accent is up is dropped (the accent shows it); one that starts under it
  shows when the accent leaves; one an accent would cut in two is an error (split it where the accent starts);
- a card stays >= caption.min_sec, up to the next card, the next accent or the cut. A shorter card merges with its
  neighbour (same speaker, no accent between, <= 2 lines measured in the caption font); what still falls short is an
  error unless it is a Q&A turn (the speaker changes next to it) or the segment's speech (first card to the cut) is
  too short to give every card caption.min_sec.
"""

from __future__ import annotations

import re
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from typing import Any

from videocreator_harness import settings

WORDS = settings.load()["words"]  # shared by every kind of video
CAPTION_FILLERS = set(WORDS["fillers"])
SPOKEN_FORMS = WORDS["spoken_forms"]  # colloquial spoken form -> written form a card may use
NEGATIONS = {"không", "chưa", "đừng", "chẳng", "chả"}  # dropping one inside a card may flip the meaning
# planner issues lint reports as warnings (the rest block)
WARNING_ISSUES = {"CAPTION_DROPPED", "ACCENT_OVERLAP", "ACCENT_TAIL_ON_BROLL", "CAPTION_ON_ACCENT"}
PATIENT = "BN:"  # card prefix: the patient speaks (drawn apart from the doctor, Episode.tsx)
PHRASE_TAIL_SEC = 0.4  # a card or accent stays this long after its last word
ACCENT_TAIL_SEC = 0.4
WORD_STEP_SEC = 0.1
MEANING_MOTION = ("stone", "warp", "press", "swell")  # accents that act out the word, timed word by word (Meaning.tsx)
OVERLAP_TOL_FRAMES = 2  # a word touching an accent edge by this much is not "under" it
CAPTION_FONT = settings.caption_font()
CAPTION_WIDTH = 936  # Episode.tsx caption bar: maxWidth 960 - 2 x 12 padding
CAPTION_LINE = 1.04  # Episode.tsx caption line height
CAPTION_SETTLE = 8   # Episode.tsx SETTLE: a card takes the place it will have this many frames after it starts
ACCENT_FONT = settings.ROOT / "brand" / "fonts" / "montserrat" / "Montserrat-wght.ttf"
_FONT: Any = None
_PUNCT = re.compile(r"[^\w]+", re.UNICODE)


def _norm(word: str) -> str:
    return _PUNCT.sub("", word).lower()


def split_words(words: list[dict]) -> list[dict]:
    """ASR tokens holding several words ("có dễ", "can thiệp") become one word each, time shared by length."""
    out = []
    for w in words:
        parts = w["word"].split()
        if len(parts) < 2:
            out.append(w)
            continue
        total, t = sum(map(len, parts)), w["start"]
        for part in parts:
            step = (w["end"] - w["start"]) * len(part) / total
            out.append({**w, "word": part, "start": round(t, 3), "end": round(t + step, 3)})
            t += step
    return out


def segment_words(clip_words: list[dict], t_in: float, t_end: float, tol: float = 0.04) -> list[dict]:
    return split_words([w for w in clip_words if w["start"] >= t_in - tol and w["end"] <= t_end + tol])


def split_cards(items: list[str]) -> tuple[list[str], list[bool]]:
    """Expand edit.json caption items: "a | b" is two cards, a "BN:" prefix marks every card of the item as patient."""
    cards, patient = [], []
    for item in items:
        is_patient = item.lstrip().startswith(PATIENT)
        body = item.lstrip()[len(PATIENT):] if is_patient else item
        for part in (x.strip() for x in body.split("|")):
            if part:
                cards.append(part)
                patient.append(is_patient)
    return cards, patient


def _skippable(words: list[dict], k: int) -> bool:
    w = _norm(words[k]["word"])
    return not w or w in CAPTION_FILLERS or (k > 0 and w == _norm(words[k - 1]["word"]))


def _canon(word: str) -> str:
    w = _norm(word)
    return SPOKEN_FORMS.get(w, w)


def _protected(word: str) -> bool:
    w = _canon(word)
    return w in NEGATIONS or any(ch.isdigit() for ch in w)


def _match_card(tokens: list[str], words: list[dict], s: int) -> tuple[list[int], int] | None:
    """Indices of ``tokens`` said in order from words[s] (words[s] is the first token) and the cost: spoken words
    dropped inside the card that are not fillers/stutters."""
    hit, k, cost = [s], s + 1, 0
    for token in tokens[1:]:
        while k < len(words) and _canon(words[k]["word"]) != token:
            cost += not _skippable(words, k)
            k += 1
        if k == len(words):
            return None
        hit.append(k)
        k += 1
    return hit, cost


def align_cards(cards: list[str], words: list[dict], seg_id: str,
                dropped: list[str] | None = None) -> list[tuple[str, list | None, dict, dict]]:
    """Match each card's words to the transcript in spoken order; return (text, spans, first word, last word) per card.
    Mức 1 (Owner 09/12/2026): spoken words a card leaves out (fillers, stutters, filler sentences, tag questions) are
    allowed. A card takes the match that drops the fewest words inside it (then the earliest); a negation or number
    dropped inside a card, or a number dropped anywhere, is listed in ``dropped`` for review. Spoken colloquial forms
    match their written form ("hông" = "không"); ``word=Shown`` still swaps the display."""
    out, i = [], 0

    def drop(k: int, inside: bool) -> None:
        w = words[k]["word"].strip()
        if dropped is not None and _protected(w) and (inside or _canon(w) not in NEGATIONS):
            dropped.append(f"{seg_id}: '{w}' at {words[k]['start']:.2f}s is not in the captions")

    for card in cards:
        plain = card.replace("*", "")
        tokens = [t for t in (_canon(t.split("=")[0]) for t in plain.split()) if t]
        if not tokens:
            raise ValueError(f"{seg_id}: empty caption card")
        best = None
        for s in range(i, len(words)):
            if _canon(words[s]["word"]) == tokens[0] and (got := _match_card(tokens, words, s)):
                if best is None or got[1] < best[1]:
                    best = got
                if got[1] == 0:
                    break
        if best is None:
            raise ValueError(f"{seg_id}: caption '{plain}' is not said in this order after "
                             f"'{words[i - 1]['word'].strip() if i else 'the cut'}'")
        hit = best[0]
        for k in range(i, hit[0]):
            drop(k, False)
        for k in set(range(hit[0], hit[-1] + 1)) - set(hit):
            drop(k, True)
        first, last, i = words[hit[0]], words[hit[-1]], hit[-1] + 1
        # word=Shown swaps the display; an empty alias hides an ASR split ("3=350 50=")
        card, plain = (" ".join(re.sub(r"\S+=(\S*)", r"\1", x).split()) for x in (card, plain))
        parts = [(t, n % 2 == 1) for n, t in enumerate(card.split("*")) if t]
        out.append((plain, [[t, hot] for t, hot in parts] if len(parts) > 1 or parts[0][1] else None, first, last))
    for k in range(i, len(words)):
        drop(k, False)
    return out


def find_said(say: str, words: list[dict]) -> tuple[dict, dict, dict | None] | None:
    """(first, last, first *hot* word) of ``say`` spoken in order in ``words`` (fillers/stutters may sit between).
    Words in (parentheses) only anchor the match ("(không) dễ chịu" = the "dễ chịu" said after "không")."""
    tokens: list[tuple[str, bool, bool]] = []  # (word, hot, context)
    inside = False
    for n, part in enumerate(say.split("*")):
        for raw in part.split():
            opens, closes = raw.startswith("("), raw.endswith(")")
            tokens.append((_norm(raw), n % 2 == 1, inside or opens))
            inside = (inside or opens) and not closes
    tokens = [t for t in tokens if t[0]]
    if not any(not t[2] for t in tokens):
        return None
    for s in range(len(words)):
        if _norm(words[s]["word"]) != tokens[0][0]:
            continue
        k, hit = s, []
        for tok, _, _ in tokens:
            while k < len(words) and _norm(words[k]["word"]) != tok and _skippable(words, k):
                k += 1
            if k == len(words) or _norm(words[k]["word"]) != tok:
                break
            hit.append(words[k])
            k += 1
        if len(hit) == len(tokens):
            said = [(w, hot) for w, (_, hot, ctx) in zip(hit, tokens) if not ctx]
            return said[0][0], said[-1][0], next((w for w, hot in said if hot), None)
    return None


def _runs(text: str) -> list[tuple[list[str], bool]]:
    """Runs of plain / *red* words in accent text, in order."""
    return [(part.split(), n % 2 == 1) for n, part in enumerate(str(text).split("*")) if part.split()]


def _said_at(targets: list[str], span: list[dict], k0: int) -> int | None:
    """Index in ``span`` (from k0) of the first word matching any of ``targets`` (normalised)."""
    want = {_norm(t) for t in targets} - {""}
    return next((k for k in range(k0, len(span)) if _norm(span[k]["word"]) in want), None)


def _word_beats(text: str, beats: list[float], span: list[dict]) -> list[float]:
    """Seconds after the accent start when each word of ``text`` is said (MEANING_MOTION). A run starts on its beat;
    a word that is not said (paraphrase) follows the one before by WORD_STEP_SEC, never past the next run."""
    base, out = span[0]["start"], []
    for n, (run, _) in enumerate(_runs(text)):
        t = beats[n]
        stop = beats[n + 1] if n + 1 < len(beats) else span[-1]["end"] - base
        k = next((i for i, w in enumerate(span) if w["start"] - base >= t - 1e-3), len(span))
        for i, word in enumerate(run):
            if i:
                j = _said_at([word], span, k)
                if j is not None and span[j]["start"] - base < stop:
                    t, k = max(t, span[j]["start"] - base), j
                else:
                    t = max(t, min(t + WORD_STEP_SEC, stop))
            k += 1
            out.append(round(t, 3))
    return out


def resolve_accents(edit: dict, seg_words: dict[str, list[dict]], fps: int, min_sec: float) -> tuple[list[dict], list[tuple[str, str]]]:
    """Overlays with ``say`` get start/end (+ leadAt/beats for text), seconds from the segment start; shown >= ``min_sec``."""
    issues: list[tuple[str, str]] = []
    segs = {s["id"]: s for s in edit.get("segments", []) if isinstance(s, dict)}
    seg_t, t = {}, 0.0
    for s in segs.values():
        seg_t[s["id"]] = t
        t += float(s["out"]) - float(s["in"])
    out = []
    by_id = {o.get("id"): o for o in edit.get("overlays", []) if isinstance(o, dict)}
    for ov in edit.get("overlays", []):
        if not isinstance(ov, dict) or not ov.get("say") or ov.get("segment") not in segs:
            out.append(ov)
            continue
        ov, seg = dict(ov), segs[ov["segment"]]
        t_in, length = float(seg["in"]), float(seg["out"]) - float(seg["in"])
        words = seg_words.get(seg["id"], [])
        said = find_said(str(ov["say"]), words)
        if said is None:
            issues.append(("SAY_NOT_SPOKEN", f"overlay {ov.get('id')}: say {ov['say']!r} is not spoken in {seg['id']}."))
            out.append(ov)
            continue
        first, last, hot = said
        span = words[next(k for k, w in enumerate(words) if w is first):next(k for k, w in enumerate(words) if w is last) + 1]
        start = first["start"]
        ov.pop("hotAt", None)
        shown = start
        if ov.get("type") == "text":
            beats, k, prev = [], 0, start
            for run, red in _runs(ov.get("text", "")):
                at = hot["start"] if red and hot is not None else None
                if at is None:
                    j = _said_at(run[:1], span, k)
                    at = span[j]["start"] if j is not None else prev
                    k = j + 1 if j is not None else k
                at = max(at, prev)
                beats.append(round(at - start, 3))
                prev = at
            lead_at = 0.0
            if ov.get("lead"):
                j = _said_at(str(ov["lead"]).split(), span, 0)
                lead_at = round(min(span[j]["start"] - start, beats[0] if beats else 0), 3) if j is not None else 0.0
            ov["beats"], ov["leadAt"] = beats, lead_at
            if ov.get("motion") in MEANING_MOTION:
                ov["wordAt"] = _word_beats(ov.get("text", ""), beats, span)
            shown = start + (beats[0] if beats else 0.0)  # the big line counts, not the lead (Owner G4 12/12/2026)
        end = max(last["end"] + ACCENT_TAIL_SEC, shown + min_sec) - t_in
        hold = ov.get("holdUntil")  # a B-roll id or a later segment id, even across the cut (Owner G4 12/12/2026)
        tgt = by_id.get(hold)
        if hold in segs:
            end = max(end, seg_t[hold] + float(segs[hold]["out"]) - float(segs[hold]["in"]) - seg_t[seg["id"]])
        elif hold and (tgt is None or not isinstance(tgt.get("end"), (int, float)) or tgt.get("segment") not in seg_t):
            issues.append(("HOLD_UNTIL", f"overlay {ov.get('id')}: holdUntil {hold!r} is not a timed overlay or segment."))
        elif tgt is not None:
            end = max(end, seg_t[tgt["segment"]] + float(tgt["end"]) - seg_t[seg["id"]])
        end = min(end, length if ov.get("type") != "text" else t - seg_t[seg["id"]])  # icons stay in their segment
        ov["start"], ov["end"] = round(start - t_in, 3), round(end, 3)
        out.append(ov)
    for ov in out:
        if isinstance(ov, dict) and ov.get("type") == "text" and isinstance(ov.get("start"), (int, float))                 and isinstance(ov.get("end"), (int, float)):
            shown = ov["start"] + (ov.get("beats") or [0])[0]
            if ov["end"] - shown < min_sec - 1e-6:
                issues.append(("ACCENT_SHORT", f"overlay {ov.get('id')}: {ov['end'] - shown:.2f}s on screen "
                                               f"(< {min_sec}s)."))
    return out, issues


def caption_lines(text: str, size: int, width: int = CAPTION_WIDTH) -> int:
    """Lines the caption bar wraps ``text`` into (the chosen caption font, Episode.tsx spacing); words-based fallback."""
    global _FONT
    if _FONT is None:
        try:
            from PIL import ImageFont
            _FONT = ImageFont.truetype(str(settings.ROOT / CAPTION_FONT["file"]), 100)
            if CAPTION_FONT.get("weight"):
                _FONT.set_variation_by_axes([CAPTION_FONT["weight"]])
        except (ImportError, OSError):
            _FONT = False
    def wide(t: str) -> float:
        if not _FONT:
            return len(t) * size * 0.5
        return (_FONT.getlength(t) / 100 + len(t) * 0.035 + t.count(" ") * 0.08) * size
    lines, cur = 1, ""
    for word in text.split():
        trial = f"{cur} {word}" if cur else word
        if cur and wide(trial) > width:
            lines, cur = lines + 1, word
        else:
            cur = trial
    return lines


@lru_cache(maxsize=1)
def _accent_font() -> Any:
    try:
        from PIL import ImageFont
        font = ImageFont.truetype(str(ACCENT_FONT), 100)
        font.set_variation_by_axes([900])
        return font
    except (ImportError, OSError):
        return None


def accent_box(ov: dict, top: float) -> tuple[float, float]:
    """(top, bottom) px of a text accent (``top``: where one without its own sits), sized as Punchy.tsx does (fitSize, PunchyLine, CheckList).
    shortcut: other motions (highlight, stack, meaning) are measured as a plain line; give them their own if lint errs."""
    font, size0 = _accent_font(), float(ov.get("size") or 92)
    top = float(ov["top"] if ov.get("top") is not None else top)

    def wrap(rows: list[list[str]], size: float, badge: float, limit: int, scale: float, track: float) -> int:
        lines = 0
        for n, row in enumerate(rows):
            x, lines = 0.0, lines + 1
            wide = [((font.getlength(w) / 100 if font else len(w) * 0.72) * scale - len(w) * track) * size for w in row]
            for w in wide + ([badge * size] if badge and n == len(rows) - 1 else []):
                if x and x + size * 0.28 + w > limit:
                    x, lines = w, lines + 1
                else:
                    x += (size * 0.28 if x else 0) + w
        return lines

    def fit(text: str, max_lines: int, badge: float) -> tuple[float, int]:
        rows, size = [row.replace("*", "").upper().split() for row in text.split("\n")], size0
        while wrap(rows, size, badge, 920, 1.04, 0) > max_lines and size > size0 * 0.6:
            size *= 0.95
        return size, wrap(rows, size, badge, 940, 1, 0.015)  # fitSize keeps a margin; the browser wraps at the real width

    text = str(ov.get("text", ""))
    if ov.get("mark") == "implant":
        return top, top + 464  # ImplantList: the drawing is taller than its rows
    if ov.get("list"):
        rows = [row for row in text.split("\n") if row.strip()]
        return top, top + sum(fit(row, 1, 1.2)[0] * 1.05 for row in rows) + (len(rows) - 1) * size0 * 0.2
    badge = 1.15 if ov.get("mark") else 0
    size, lines = fit(text, 1 if ov.get("lead") or ov.get("oneLine") else 2, badge)
    height = size * (lines - 1 + max(1, badge)) + 6 * (lines - 1)
    return top, top + height + (size0 * 0.6 if ov.get("lead") else 0)


def _merge(a: tuple, b: tuple) -> tuple:
    i, text, spans, first, _, who, c0 = a
    _, text2, spans2, _, last, _, _ = b
    if spans or spans2:
        spans = (spans or [[text, False]]) + [[" ", False]] + (spans2 or [[text2, False]])
    return i, f"{text} {text2}", spans, first, last, who, c0


def plan_captions(
    seg: dict, cards: list[tuple[str, list | None, dict, dict]], patient: list[bool],
    start: int, end: int, at, fps: int, accents: list[tuple[int, int, str]], prev_end: int | None, size: int, min_sec: float,
) -> tuple[list[dict], list[tuple[str, str]]]:
    """Frames of the phrase cards of one segment [start, end) on the timeline. accents: (first, last frame, id).
    A card said wholly under an accent is dropped; one that starts under it shows when the accent leaves; one that
    an accent would cut in two is an error. Short neighbours (same speaker, no accent between, still <= 2 lines)
    are merged ("|" is where a card may break)."""
    issues: list[tuple[str, str]] = []
    min_frames = int(round(min_sec * fps))
    tol = OVERLAP_TOL_FRAMES
    kept = []
    for i, (text, spans, first, last) in enumerate(cards):
        w0, w1 = at(first["start"]), at(last["end"])
        if any(a[0] - tol <= w0 and w1 <= a[1] + tol for a in accents):
            continue  # the accent shows it (Owner 09/12/2026)
        cut = [a for a in accents if w0 < a[0] - tol and a[0] + tol < w1]
        if cut:
            issues.append(("CAPTION_UNDER_ACCENT", f"{seg['id']}: {cut[0][2]} comes in while card '{text}' is said; "
                                                   "split the card where the accent starts."))
            continue
        c0 = max([start, w0] + [a[1] + 1 for a in accents if a[0] <= w0 <= a[1]])
        kept.append((i, text, spans, first, last, patient[i], c0))

    def slot(n: int) -> int:  # frames card n may stay: up to the next card, the next accent or the cut
        c0 = kept[n][6]
        stop = [end] + [a[0] for a in accents if a[0] > c0]
        if n + 1 < len(kept):
            stop.append(kept[n + 1][6])
        return min(stop) - c0

    def can_merge(n: int) -> bool:
        a, b = kept[n], kept[n + 1]
        return (a[5] == b[5] and not any(a[6] < x[0] <= b[6] for x in accents)
                and caption_lines(f"{a[1]} {b[1]}", size) <= 2)

    n = 0
    while n < len(kept):
        if slot(n) < min_frames and n + 1 < len(kept) and can_merge(n):
            kept[n:n + 2] = [_merge(kept[n], kept[n + 1])]
        elif slot(n) < min_frames and n > 0 and n + 1 == len(kept) and can_merge(n - 1):
            kept[n - 1:n + 1] = [_merge(kept[n - 1], kept[n])]
            n -= 1
        else:
            n += 1

    out: list[dict] = []
    for n, (i, text, spans, first, last, who, c0) in enumerate(kept):
        c_start = c0 if prev_end is None else max(c0, prev_end + 1)
        limit = end - 1
        if n + 1 < len(kept):
            limit = min(limit, kept[n + 1][6] - 1)
        limit = min([limit] + [a[0] - 1 for a in accents if a[0] > c_start])
        c_end = min(max(at(last["end"] + PHRASE_TAIL_SEC), c_start + min_frames - 1), limit)
        shown = (c_end + 1 - c_start) / fps
        if shown < min_sec - 1e-6:
            qa = (n > 0 and kept[n - 1][5] != who) or (n + 1 < len(kept) and kept[n + 1][5] != who)
            cramped = kept and (end - kept[0][6]) / fps < min_sec * len(kept)  # E08: the speech is too short
            if not qa and not cramped:
                issues.append(("CAPTION_SHORT", f"{seg['id']}: card '{text}' shows {shown:.2f}s (< {min_sec}s) "
                                                "and cannot merge (speaker, accent or > 2 lines); re-cut the cards."))
        if caption_lines(text, size) > 2:
            issues.append(("CAPTION_LINES", f"{seg['id']}: card '{text}' wraps to {caption_lines(text, size)} lines (> 2)."))
        caption = {"text": text, "startFrame": c_start, "endFrame": max(c_start, c_end), "voiceCueId": f"{seg['id']}_C{i + 1}"}
        if who:
            caption["speaker"] = "patient"
        if spans:
            caption["spans"] = spans
        out.append(caption)
        prev_end = caption["endFrame"]
    return out, issues


def plan(edit: dict, transcript: dict, fps: int, numbers: dict | None = None) -> dict[str, Any]:
    """Whole edit: {"overlays": resolved overlays, "captions": phrase captions (or None), "issues": [(code, detail)]}.
    numbers: the episode's own (settings.for_episode); default: the shared ones."""
    numbers = numbers or settings.load()
    accent_min = numbers["accent"]["min_sec"]
    frame = lambda seconds: int(round(seconds * fps))  # noqa: E731
    seg_words, starts, t_out = {}, {}, 0.0
    for seg in edit["segments"]:
        t_in, t_end = float(seg["in"]), float(seg["out"])
        seg_words[seg["id"]] = segment_words(transcript["clips"][seg["clip"]]["words"], t_in, t_end)
        starts[seg["id"]] = t_out
        t_out += t_end - t_in
    overlays, issues = resolve_accents(edit, seg_words, fps, accent_min)
    hold_to_cut(edit, overlays)
    held = hold_on_broll(overlays, starts, fps, accent_min)
    result: dict[str, Any] = {"overlays": overlays, "captions": None, "issues": issues, "segWords": seg_words}
    cap = settings.caption_style(edit, numbers)
    if not cap.get("phrase"):
        return result
    windows = []
    for ov in overlays:
        if (isinstance(ov, dict) and ov.get("type") == "text" and ov.get("segment") in starts
                and not ov.get("keepCaptions")):  # keepCaptions: the card stays below it (B-roll, Owner G4 12/12/2026)
            a = frame(starts[ov["segment"]] + float(ov["start"]))
            windows.append((a, frame(starts[ov["segment"]] + float(ov["end"])) - 1, str(ov.get("id"))))
    captions: list[dict] = []
    for seg in edit["segments"]:
        t_in, seg_t = float(seg["in"]), starts[seg["id"]]
        start, end = frame(seg_t), frame(seg_t + float(seg["out"]) - t_in)
        if "captions" not in seg and seg_words[seg["id"]]:  # build_edit then draws the transcript, which does not hide under an accent
            issues += [("CAPTION_MISSING", f"{seg['id']}: accent {w[2]} would cover the automatic captions. Write the cards in "
                                           "`captions`, or [] for none.") for w in windows if w[0] < end and w[1] >= start]
        if not seg.get("captions"):
            continue
        texts, patient = split_cards(seg["captions"])
        try:
            dropped: list[str] = []
            cards = align_cards(texts, seg_words[seg["id"]], seg["id"], dropped)
            issues += [("CAPTION_DROPPED", d) for d in dropped]
        except ValueError as error:
            issues.append(("CAPTION_MISMATCH", str(error)))
            continue
        at = lambda t, seg_t=seg_t, t_in=t_in: frame(seg_t + t - t_in)  # noqa: E731
        near = [w for w in windows if w[0] <= end and w[1] >= start]
        got, more = plan_captions(seg, cards, patient, start, end, at, fps, near,
                                  captions[-1]["endFrame"] if captions else None, int(cap.get("size", 72)), numbers["caption"]["min_sec"])
        captions += got
        issues += more
    result["captions"] = captions
    fit_to_captions(overlays, captions, starts, fps)
    issues += text_overlaps({**edit, "captionStyle": cap}, overlays, captions, starts, fps, numbers["accent"]["top"])
    for ov, a, b in held:
        for seg in edit["segments"]:
            said = [w["word"].strip() for w in seg_words[seg["id"]]
                    if a <= frame(starts[seg["id"]] + w["start"] - float(seg["in"])) < b] if seg.get("captions") else []
            if said and not ov.get("keepCaptions"):
                issues.append(("ACCENT_TAIL_ON_BROLL", f"overlay {ov.get('id')}: only its tail runs into the B-roll, so it is held "
                                                       f"{(b - a) / fps:.1f}s more and hides the caption '{' '.join(said)}' ({seg['id']}); "
                                                       "start the B-roll after the accent."))
    return result


def text_overlaps(edit: dict, overlays: list, captions: list[dict], starts: dict[str, float],
                  fps: int, top: float) -> list[tuple[str, str]]:
    """Text drawn on text: two accents, or a caption at its footage height (Episode.tsx Captions) on a keepCaptions accent.
    An accent's last OVERLAP_TOL_FRAMES do not count: it is fading out."""
    frame = lambda seconds: int(round(seconds * fps))  # noqa: E731
    issues, cap = [], edit["captionStyle"]
    timed = [(frame(starts[ov["segment"]] + ov["start"]), frame(starts[ov["segment"]] + ov["end"]), ov) for ov in overlays
             if isinstance(ov, dict) and ov.get("segment") in starts
             and isinstance(ov.get("start"), (int, float)) and isinstance(ov.get("end"), (int, float))]
    texts = [(a, b, ov, *accent_box(ov, top)) for a, b, ov in timed if ov.get("type") == "text"]
    for (a0, a1, a, at, ab), (b0, b1, b, bt, bb) in combinations(sorted(texts, key=lambda t: t[:2]), 2):
        if b0 < a1 - OVERLAP_TOL_FRAMES and a0 < b1 and bt < ab and at < bb:
            issues.append(("ACCENT_OVERLAP", f"overlay {b.get('id')}: comes in {(min(a1, b1) - b0) / fps:.2f}s before {a.get('id')} leaves, "
                                             "in the same place; end that one earlier (holdUntil?) or move one ('top')."))
    if not cap.get("top") or cap.get("yieldTo") or cap.get("dodge") or edit.get("aroll") == "audio":
        return issues  # the caption hides, or always sits in the bottom zone
    full = [(a, b) for a, b, ov in timed if not ov.get("box") and (
        ov.get("type") == "broll" or ov.get("type") == "anim" and ov.get("scene") in ("breast", "implant"))]
    tops = {s["id"]: s.get("captionTop") for s in edit["segments"]}
    size = int(cap.get("size", 72))
    for c in captions:
        bottom = int(tops[c["voiceCueId"].rsplit("_C", 1)[0]] or cap["top"])
        top = bottom - caption_lines(c["text"], size) * size * CAPTION_LINE
        settled = min(c["startFrame"] + CAPTION_SETTLE, c["endFrame"])
        for a0, a1, ov, at, ab in texts:
            if ov.get("keepCaptions") and at < bottom and top < ab and any(
                    not any(x <= max(f, settled) < y for x, y in full)
                    for f in range(max(a0, c["startFrame"]), min(a1 - OVERLAP_TOL_FRAMES, c["endFrame"] + 1))):
                issues.append(("CAPTION_ON_ACCENT", f"overlay {ov.get('id')}: caption '{c['text']}' is at its footage height (y {top:.0f}–{bottom}) "
                                                    f"while the accent is still up (y {at:.0f}–{ab:.0f}); end the accent earlier or set "
                                                    "the segment's 'captionTop'."))
    return issues


def hold_to_cut(edit: dict, overlays: list) -> None:
    """punchzoom holds the close-up to the end of its segment; the next shot comes back at 1× (Owner G4 12/12/2026)."""
    length = {s["id"]: round(float(s["out"]) - float(s["in"]), 3) for s in edit["segments"]}
    for ov in overlays:
        if isinstance(ov, dict) and ov.get("type") == "fx" and ov.get("fx") == "punchzoom" and ov.get("segment") in length:
            ov["end"] = length[ov["segment"]]


def hold_on_broll(overlays: list, starts: dict[str, float], fps: int, min_sec: float) -> list[tuple[dict, int, int]]:
    """A text accent that shows over B-roll stays there >= ``min_sec``, unless the next accent comes first
    (Owner G4 12/12/2026: no flash of text as the B-roll cuts in). Returns (accent, old end, new end) in frames where
    only the accent's tail (ACCENT_TAIL_SEC) ran into the B-roll."""
    frame = lambda seconds: int(round(seconds * fps))  # noqa: E731
    timed = [ov for ov in overlays if isinstance(ov, dict) and ov.get("segment") in starts
             and isinstance(ov.get("start"), (int, float)) and isinstance(ov.get("end"), (int, float))]
    span = lambda ov: (frame(starts[ov["segment"]] + ov["start"]), frame(starts[ov["segment"]] + ov["end"]))  # noqa: E731
    takes: list[list] = []  # one clip running on across segments is one B-roll, not a new cut
    for ov in sorted((ov for ov in timed if ov.get("type") == "broll"), key=span):
        (b0, b1), clip = span(ov), ov.get("assetId")
        origin = b0 - frame(float(ov.get("sourceIn") or 0))
        if takes and takes[-1][2] == clip and abs(takes[-1][3] - origin) <= 1 and b0 <= takes[-1][1] + 1:
            takes[-1][1] = max(takes[-1][1], b1)
        else:
            takes.append([b0, b1, clip, origin])
    brolls = [(b0, b1) for b0, b1, *_ in takes]
    texts = [ov for ov in timed if ov.get("type") == "text"]
    accent_starts = [span(ov)[0] for ov in texts]
    need = frame(min_sec)
    held = []
    for ov in texts:
        a0, a1 = span(ov)
        for b0, b1 in brolls:
            if not (b0 < a1 and a0 < b1):
                continue
            want = min(max(a0, b0) + need, b1)
            nxt = min((a for a in accent_starts if a0 < a < want), default=want)
            if min(want, nxt) > a1:
                if a0 < b0 and a1 - b0 <= frame(ACCENT_TAIL_SEC):
                    held.append((ov, a1, min(want, nxt)))
                a1 = min(want, nxt)
                ov["end"] = round(a1 / fps - starts[ov["segment"]], 3)
    return held


def fit_to_captions(overlays: list, captions: list[dict], starts: dict[str, float], fps: int) -> None:
    """Text accents stay until the frame before the next caption (or accent); caption-anchored icons take the frames of
    the card they sit on (in place, seconds from the segment start)."""
    frame = lambda seconds: int(round(seconds * fps))  # noqa: E731
    texts = [ov for ov in overlays if isinstance(ov, dict) and ov.get("type") == "text" and ov.get("segment") in starts
             and not ov.get("keepCaptions")
             and isinstance(ov.get("start"), (int, float)) and isinstance(ov.get("end"), (int, float))]
    accent_starts = [frame(starts[ov["segment"]] + ov["start"]) for ov in texts]
    for ov in texts:
        seg_t = starts[ov["segment"]]
        a1 = frame(seg_t + ov["end"])  # exclusive
        a0 = frame(seg_t + ov["start"])
        cut = min((a for a in accent_starts if a0 < a < a1), default=None)
        if cut is not None:  # never on screen with the next accent, even across a cut
            ov["end"] = round(cut / fps - seg_t, 3)
            continue
        nxt = min((c["startFrame"] for c in captions if c["startFrame"] >= a1), default=None)
        if nxt is None:  # nothing to give way to: keep the planned end
            continue
        nxt = min([nxt] + [a for a in accent_starts if a >= a1])
        seg_end = min((frame(t) for t in starts.values() if t > seg_t and frame(t) >= a1), default=None)
        if seg_end is not None:  # stay on the shot it ends on, never run over the cut (Owner 10/12/2026)
            nxt = min(nxt, seg_end)
        if nxt > a1:
            ov["end"] = round(nxt / fps - seg_t, 3)
    for ov in overlays:
        if not (isinstance(ov, dict) and ov.get("type") == "icon" and ov.get("anchor") == "caption"
                and ov.get("segment") in starts and isinstance(ov.get("start"), (int, float))):
            continue
        seg_t = starts[ov["segment"]]
        f0 = frame(seg_t + ov["start"])
        card = next((c for c in captions if c["startFrame"] - OVERLAP_TOL_FRAMES <= f0 <= c["endFrame"]), None)
        if card is not None:
            ov["start"], ov["end"] = round(card["startFrame"] / fps - seg_t, 3), round((card["endFrame"] + 1) / fps - seg_t, 3)


def resolve_sfx(edit: dict, overlays: list, fps: int) -> list:
    """SFX with ``on``: segment and start from that overlay (last beat for text, start for others) + ``start``."""
    by_id = {ov.get("id"): ov for ov in overlays if isinstance(ov, dict)}
    out = []
    for cue in edit.get("sfx", []):
        if isinstance(cue, dict) and cue.get("on") in by_id:
            ov, cue = by_id[cue["on"]], dict(cue)
            beats = ov.get("beats") or [0.0]
            k = cue.get("beat", -1)
            at = float(ov["start"]) + (float(beats[k]) if isinstance(k, int) and -len(beats) <= k < len(beats) else 0.0)
            cue["segment"], cue["start"] = ov["segment"], round(at + float(cue.get("start", 0.0)), 3)
        out.append(cue)
    return out

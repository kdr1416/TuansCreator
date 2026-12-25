"""Reveal an approved drawing step by step without redrawing it (footage-edit style, Owner 03/12/2026).

Input: ``<dir>/steps.json`` = {"H1": [["<start of a statement inside ready(() => {...})>", k], ...]}.
From that statement on, new children of ``svg.stage`` belong to step k (before the first marker: step 0).
Static SVG (no ready block): a marker is the start of a line opening a direct child of ``svg.stage``.
Step k shows every child with step <= k; the last step must equal the approved ``<name>.png`` pixel for pixel.

    python -B -m tools.illustration_steps --dir episodes/<id>/review/illustrations [--only H1 H2] [--no-render]

Writes ``<name>-steps.html`` and ``<name>-s<k>.png`` (1080x1920). Add each PNG to assets.csv with
``parent_asset_id`` = <name>, then use one contiguous B-roll per step (build dissolves them).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
LIB = """<script>
let __cur = 0;
const __s = (k) => { for (const c of document.querySelector("svg.stage").children) if (!c.dataset.step) c.dataset.step = __cur; __cur = k; };
const __done = () => { __s(0); const K = +location.hash.slice(1);
  for (const c of document.querySelector("svg.stage").children) if (+c.dataset.step > K) c.style.visibility = "hidden"; };
</script>"""


STATIC = """<script>addEventListener("DOMContentLoaded", () => { let cur = 0; const K = +location.hash.slice(1);
  for (const c of document.querySelector("svg.stage").children) { if (c.dataset.step) cur = +c.dataset.step; else c.dataset.step = cur;
    if (+c.dataset.step > K) c.style.visibility = "hidden"; } });</script>"""


def static_html(src: str, markers: list[tuple[str, int]], name: str = "") -> str:
    """Static SVG: put data-step on each marker line's element; later children carry it."""
    lines = src.split("\n")
    for needle, k in markers:
        hits = [i for i, ln in enumerate(lines) if ln.strip().startswith(needle)]
        if len(hits) != 1 or not re.match(r"\s*<\w+", lines[hits[0]]):
            raise ValueError(f"{name}: {needle!r} matches {len(hits)} element lines (need 1)")
        lines[hits[0]] = re.sub(r"^(\s*<\w+)", lambda m: f'{m.group(1)} data-step="{k}"', lines[hits[0]], count=1)
    return "\n".join(lines).replace("</head>", STATIC + "</head>", 1)


def step_html(src: str, markers: list[tuple[str, int]], name: str = "") -> str:
    """Tag each marker statement with its step and hide later steps after drawing (layout stays intact)."""
    if "ready(() => {" not in src:
        return static_html(src, markers, name)
    if src.count("ready(() => {") != 1:
        raise ValueError(f"{name}: expected one 'ready(() => {{' block")
    head, body = src.split("ready(() => {", 1)
    lines = body.split("\n")
    for needle, k in markers:
        hits = [i for i, ln in enumerate(lines) if ln.strip().startswith(needle)]
        if len(hits) != 1:
            raise ValueError(f"{name}: {needle!r} matches {len(hits)} lines (need 1)")
        lines[hits[0]] = re.sub(r"^(\s*)", lambda m: f"{m.group(1)}__s({k}); ", lines[hits[0]], count=1)
    body = "\n".join(lines)
    end = body.rindex("});")
    return head.replace("</head>", LIB + "</head>", 1) + "ready(() => {" + body[:end] + "  __done();\n" + body[end:]


def render(html: Path, step: int, out: Path, chrome: str) -> None:
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                    "--force-device-scale-factor=1", "--window-size=1080,1920", "--virtual-time-budget=2000",
                    f"--screenshot={out.resolve()}", f"{html.resolve().as_uri()}#{step}"], capture_output=True, check=False)
    if not out.exists():
        raise RuntimeError(f"Chrome did not write {out}")


def same_image(a: Path, b: Path) -> bool:
    from PIL import Image, ImageChops
    return ImageChops.difference(Image.open(a).convert("RGB"), Image.open(b).convert("RGB")).getbbox() is None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--chrome", default=CHROME)
    args = ap.parse_args(argv)
    spec = json.loads((args.dir / "steps.json").read_text(encoding="utf-8"))
    bad = 0
    for name, markers in spec.items():
        if args.only and name not in args.only:
            continue
        html = args.dir / f"{name}-steps.html"
        html.write_text(step_html((args.dir / f"{name}.html").read_text(encoding="utf-8"),
                                  [(n, int(k)) for n, k in markers], name), encoding="utf-8")
        if args.no_render:
            continue
        last = max((int(k) for _, k in markers), default=0)
        for k in range(last + 1):
            (args.dir / f"{name}-s{k}.png").unlink(missing_ok=True)
            render(html, k, args.dir / f"{name}-s{k}.png", args.chrome)
        ok = same_image(args.dir / f"{name}-s{last}.png", args.dir / f"{name}.png")
        bad += not ok
        print(f"{name}: {last + 1} steps, last step {'= approved' if ok else 'DIFFERS from'} {name}.png")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

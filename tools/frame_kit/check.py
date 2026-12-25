"""Find text that overlaps, leaves the frame or outgrows its label in 1080x1920 HTML frames.

    python -B -m tools.frame_kit.check --dir episodes/<id>/review/g2 [--only V1 V2] [--shoot]

Measures the drawn text (line boxes, SVG text with its pill), not the CSS. Review notes (.tag, .pid) are ignored.
Prints TEXT_OVERLAP, TEXT_OUT, LABEL_OVERFLOW; warnings only: a person still judges the picture.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

MEASURE = """() => {
  const seen = (el) => { let o = 1; for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
    const s = getComputedStyle(n); if (s.display === "none" || s.visibility === "hidden") return false; o *= +s.opacity; } return o > .05; };
  const box = (r) => [r.left, r.top, r.right, r.bottom], out = [];
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const blocks = new Map();
  while (walk.nextNode()) {
    const node = walk.currentNode, el = node.parentElement, text = node.data.trim();
    if (!text || el.closest(".tag,.pid,script,style,defs") || !seen(el)) continue;
    const svg = el.closest("svg text"), owner = svg || el.closest("div,p,h1,h2,h3,li,td,main,section,body");
    if (!blocks.has(owner)) blocks.set(owner, { text: "", lines: [], pill: null });
    const b = blocks.get(owner);
    b.text += (b.text ? " " : "") + text;
    if (svg) {
      if (b.lines.length) continue;
      const r = svg.getBoundingClientRect(), p = svg.previousElementSibling;
      b.lines.push(box(r));
      if (p && p.tagName === "rect") { const q = p.getBoundingClientRect(), x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2;
        // a taller rect is the card behind, not a label
        if (q.height <= 2.5 * r.height && x > q.left && x < q.right && y > q.top && y < q.bottom) b.pill = box(q); }
    } else { const range = document.createRange(); range.selectNodeContents(node); for (const r of range.getClientRects()) b.lines.push(box(r)); }
  }
  return [...blocks.values()];
}"""
WIDTH, HEIGHT = 1080, 1920


def _inset(box: list[float]) -> tuple[float, float, float, float]:
    """A line box is taller than its letters."""
    pad = (box[3] - box[1]) * 0.12
    return box[0], box[1] + pad, box[2], box[3] - pad


def judge(blocks: list[dict], touch: float = 4) -> list[tuple[str, str]]:
    found = []
    for b in blocks:
        for line in b["lines"]:
            if line[0] < 0 or line[2] > WIDTH or _inset(line)[1] < 0 or _inset(line)[3] > HEIGHT:
                found.append(("TEXT_OUT", f"'{b['text'][:40]}' spans x {line[0]:.0f}..{line[2]:.0f}, y {line[1]:.0f}..{line[3]:.0f}"))
                break
        if b["pill"] and (b["lines"][0][0] < b["pill"][0] or b["lines"][0][2] > b["pill"][2]):
            found.append(("LABEL_OVERFLOW", f"'{b['text'][:40]}' is {b['lines'][0][2] - b['lines'][0][0]:.0f} px in a "
                                            f"{b['pill'][2] - b['pill'][0]:.0f} px label"))
    for i, a in enumerate(blocks):
        for b in blocks[i + 1:]:
            if a["text"] == b["text"]:  # stacked copies of one word (outline, face, shine)
                continue
            for p in [a["pill"]] if a["pill"] else map(_inset, a["lines"]):
                hit = next((q for q in ([b["pill"]] if b["pill"] else map(_inset, b["lines"]))
                            if min(p[2], q[2]) - max(p[0], q[0]) > touch and min(p[3], q[3]) - max(p[1], q[1]) > touch), None)
                if hit:
                    found.append(("TEXT_OVERLAP", f"'{a['text'][:40]}' and '{b['text'][:40]}' near y {max(p[1], hit[1]):.0f}"))
                    break
    return found


def check_pages(pages: list[Path], shoot: bool = False) -> list[str]:
    from playwright.sync_api import sync_playwright

    lines = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        for path in pages:
            page.goto(path.resolve().as_uri())
            page.evaluate("document.fonts.ready")
            if shoot:
                page.screenshot(path=str(path.with_suffix(".png")))
            lines += [f"{path.stem}: {code} {detail}" for code, detail in judge(page.evaluate(MEASURE))]
        browser.close()
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--shoot", action="store_true", help="Also write <name>.png")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    pages = [f for f in sorted(a.dir.glob("*.html")) if not a.only or f.stem in a.only]
    if not pages:
        print(f"no HTML frame in {a.dir}")
        return 2
    lines = check_pages(pages, a.shoot)
    print("\n".join(lines) or "text ok", f"({len(pages)} frames)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

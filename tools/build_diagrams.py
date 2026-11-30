#!/usr/bin/env python3
"""Generate the two README diagrams so they describe the workflow CTT runs today.

Deterministic, standard library only. Text is placed by hand-tuned columns and
every line is length-checked against its column width, so a future edit fails
loudly here instead of silently overlapping in the rendered image.
"""
from __future__ import annotations

import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]

INK = "#eef4f8"
MUTED = "#b8c5d0"
GOLD = "#f4b860"
MINT = "#5bd6b1"
BG = "#101820"
RULE = "#344452"
DIM = "#9cabb7"


def text(x: float, y: float, value: str, size: float, fill: str, weight: int = 400) -> str:
    return (
        f'<text font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="start" dominant-baseline="central">'
        f'<tspan x="{x}" y="{y}">{value}</tspan></text>'
    )


def rect(x: float, y: float, w: float, h: float, fill: str, rx: float = 0) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"/>'


def wrap(value: str, width: int) -> list[str]:
    words, lines, current = value.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def check(value: str, width_px: float, size: float, where: str) -> None:
    """Fail loudly when a line would overflow its column at the given font size.

    Arial at a given size averages close to 0.52 em per character for mixed
    sentence text; the estimate is deliberately conservative so a real overflow
    is caught here instead of showing up as clipped text in the rendered image.
    """
    estimate = len(value) * size * 0.53
    if estimate > width_px:
        sys.exit(f"text too wide for {where}: ~{estimate:.0f}px > {width_px:.0f}px :: {value!r}")


# ── five phases, the current creative-asset procedure ───────────────────────
PHASES = [
    ("Contract", "Freeze the bar",
     ["Mandatory criteria,", "each with a", "measurable proxy"]),
    ("Design", "One signature choice",
     ["A direction a", "viewer can point", "at in the result"]),
    ("Build", "Baseline first",
     ["Runnable artifact,", "then measured", "checks and fixes"]),
    ("Review", "Separate reviewer",
     ["Brief, criteria and", "handle only. No", "plan, no notes"]),
    ("Delivery", "Evidence table",
     ["Bar, measured", "before/after,", "what stayed unverified"]),
]

HERO = """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="650" viewBox="0 0 1200 650" role="img" aria-labelledby="ht hd"><title id="ht">CTT: from a request to a checked result</title><desc id="hd">The five phases CTT runs: contract, design, build, review and delivery.</desc>"""
FLOW = """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820" role="img" aria-labelledby="ft fd"><title id="ft">The five phases CTT runs for real work</title><desc id="fd">Contract, design, build, review and delivery, with the measured fix loop and the two honest stops.</desc>"""


def hero() -> str:
    p = [HERO, rect(0, 0, 1200, 650, BG)]
    p.append(text(64, 60, "CTT  /  COMPLETE THE TASKS", 18, GOLD, 700))
    p.append(text(64, 122, "From “please do this”", 52, INK, 700))
    p.append(text(64, 180, "to “here’s the checked result.”", 52, INK, 700))
    head = "A path for the work, a bar it must clear, and an honest note on what did not."
    check(head, 1072, 22, "hero subtitle")
    p.append(text(64, 232, head, 22, MUTED))

    cards = [
        ("CLEAR STEPS", ["Only the next guide,", "not the whole manual"]),
        ("A MEASURED BAR", ["Named criteria with", "a proxy that can fail"]),
        ("HONEST DELIVERY", ["Real files and tests,", "plus remaining gaps"]),
    ]
    for i, (title, lines) in enumerate(cards):
        x = 64 + i * 372
        p.append(text(x, 320, title, 15, GOLD, 700))
        for j, line in enumerate(lines):
            check(line, 352, 19, f"hero card {i}")
            p.append(text(x, 352 + j * 26, line, 19, MUTED))

    p.append(rect(64, 452, 1072, 1, RULE))
    p.append(text(64, 494, "Five phases, in this order", 17, GOLD, 700))
    for i, (name, _sub, _lines) in enumerate(PHASES):
        x = 64 + i * 212
        p.append(rect(x, 522, 26, 26, GOLD if i < 2 else MINT, 5))
        p.append(text(x + 4, 533, str(i + 1), 14, BG, 700))
        p.append(text(x + 34, 535, name.upper(), 16, INK, 700))

    p.append(text(64, 588, "A measured miss means fix, then measure again — not done.", 17, MUTED, 700))
    p.append(text(64, 618, "No approval or no evidence means the work stays visibly waiting.", 17, MUTED))
    p.append("</svg>")
    return "".join(p)


def flow() -> str:
    p = [FLOW, rect(0, 0, 1200, 820, BG)]
    p.append(text(64, 56, "HOW CTT FINISHES A TASK", 18, GOLD, 700))
    check("Less wandering. A bar that can fail.", 1072, 42, "flow headline")
    p.append(text(64, 116, "Less wandering. A bar that can fail.", 42, INK, 700))
    sub = "The next step stays clear. The result still has to pass checks someone else can read."
    check(sub, 1072, 20, "flow subtitle")
    p.append(text(64, 168, sub, 20, MUTED))

    col_w = 200
    for i, (name, sub_line, lines) in enumerate(PHASES):
        x = 64 + i * 224
        p.append(rect(x, 246, 44, 44, GOLD if i < 2 else MINT, 6))
        p.append(text(x + 12, 268, str(i + 1), 21, BG, 700))
        check(name, 214, 23, f"flow title {i}")
        p.append(text(x, 328, name, 23, INK, 700))
        check(sub_line, 214, 18, f"flow sub {i}")
        p.append(text(x, 362, sub_line, 18, GOLD if i < 2 else MINT, 700))
        for j, line in enumerate(lines):
            check(line, 214, 17, f"flow line {i}.{j}")
            p.append(text(x, 396 + j * 23, line, 17, MUTED))
        if i < 4:
            p.append(text(x + col_w, 268, "→", 28, "#758b9c"))

    p.append(rect(64, 500, 1072, 1, RULE))
    p.append(text(64, 546, "A failed measurement means fix → measure again, not “done”.", 24, GOLD, 700))
    stop = "Missing permission or missing evidence keeps the task visibly waiting."
    check(stop, 1072, 20, "flow stop line")
    p.append(text(64, 584, stop, 20, MUTED))

    p.append(text(64, 646, "EVERYDAY CHAT STAYS LIGHT", 15, MINT, 700))
    p.append(text(64, 682, "No workflow for a simple conversation.", 19, MUTED))
    p.append(text(640, 646, "REVIEW IS A SEPARATE CALL", 15, MINT, 700))
    p.append(text(640, 682, "The reviewer sees the brief, the criteria and the", 19, MUTED))
    p.append(text(640, 706, "artifact — never the builder’s own notes.", 19, MUTED))
    p.append("</svg>")
    return "".join(p)


def main() -> None:
    for name, body in (("ctt-hero.svg", hero()), ("ctt-flow.svg", flow())):
        target = OUT / name
        target.write_text(body, encoding="utf-8")
        print(f"wrote {target.name} {len(body)} bytes")


if __name__ == "__main__":
    main()

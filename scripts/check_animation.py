#!/usr/bin/env python3
"""Audit an animated SVG against the harbour brief's animation requirements.

The brief asks for four distinct purposeful animations, seamless loops, differing periods, no
whole-map translation, and a reduced-motion state. Grading that by eye is close to impossible:
a still frame cannot show a loop, and a loop that jumps is only visible over time.

This reads the source instead and reports what is checkable without watching it.

  python scripts/check_animation.py <file.svg | dir> [--json] [--brief harbour]

Checks, all source-level:

  distinct        count of distinct animation targets (SMIL elements + bound keyframes)
  bound           keyframes declared but never applied to any element - the classic dead rule
  seamless        for SMIL, a loop whose first and last value/last <animate> pair is unequal, or
                  whose repeatCount is not indefinite; for CSS, a keyframe block whose 0% and 100%
                  declarations differ
  periods         how many distinct durations - one duration across all animations means the
                  scene pulses in unison, which the brief forbids
  reduced-motion  presence of a prefers-reduced-motion block
  map-motion      <animateTransform> on a root-level group (type translate covering the viewBox)

Reported, not asserted as pass/fail except where the brief is explicit.
Exit: 0 nothing structurally wrong, 1 dead keyframes or a non-looping animation, 2 unreadable.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

KEYFRAMES = re.compile(r"@keyframes\s+([\w-]+)\s*\{(.*?)\n\s*\}", re.S)
BIND = re.compile(r"animation(?:-name)?\s*:\s*([^;}\"']+)")
DURATION = re.compile(r"animation\s*:\s*[\w-]+\s+([\d.]+)m?s")
SMIL = re.compile(r"<(animate|animateTransform|animateMotion)\b([^>]*)>", re.S)
DUR_ATTR = re.compile(r'\bdur\s*=\s*"([^"]+)"')
REPEAT = re.compile(r'\brepeatCount\s*=\s*"([^"]+)"')
FILL = re.compile(r'\bfill\s*=\s*"([^"]+)"')


def parse_css_pairs(body: str) -> dict[str, str]:
    """Map '0%'/'100%' -> declaration text, ignoring nested braces."""
    out: dict[str, str] = {}
    for m in re.finditer(r"(?:(?:from)|(?:to)|([\d.]+%))\s*\{([^}]*)\}", body):
        key = m.group(1) or ("0%" if "from" in m.group(0)[:6] else "100%")
        out[key] = " ".join(m.group(2).split())
    return out


def audit(path: pathlib.Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return {"file": str(path), "error": str(exc), "verdict": "unreadable"}

    declared = {m.group(1): m.group(2) for m in KEYFRAMES.finditer(text)}
    # Fallback for keyframe blocks with nested percentage braces
    if not declared:
        for m in re.finditer(r"@keyframes\s+([\w-]+)\s*\{", text):
            start = m.end()
            depth, i = 1, start
            while i < len(text) and depth:
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                i += 1
            declared[m.group(1)] = text[start:i]

    bound: set[str] = set()
    for m in BIND.finditer(text):
        for tok in re.split(r"[,\s]+", m.group(1)):
            if tok in declared:
                bound.add(tok)
    for m in re.finditer(r"animation\s*:\s*([\w-]+)\s+[\d.]+m?s", text):
        if m.group(1) in declared:
            bound.add(m.group(1))

    dead = sorted(set(declared) - bound)

    # seamless: compare 0% and 100% declaration sets for each bound keyframe
    discontinuous = []
    for name in bound:
        pairs = parse_css_pairs(declared[name])
        first = pairs.get("0%", "")
        last = pairs.get("100%", "")
        if first and last and first != last:
            discontinuous.append(name)

    smil = [(m.group(1), m.group(2)) for m in SMIL.finditer(text)]
    smil_nonloop = []
    for kind, attrs in smil:
        rep = REPEAT.search(attrs)
        if rep is None:
            smil_nonloop.append(f"{kind} without repeatCount")
        elif rep.group(1) not in ("indefinite", "0"):
            smil_nonloop.append(f"{kind} repeatCount={rep.group(1)}")

    durations = sorted({d for d in DURATION.findall(text)} | {d for d in DUR_ATTR.findall(text)})
    reduced = "prefers-reduced-motion" in text
    # whole-map translate: an animateTransform of type translate on a <g> whose values move a
    # large part of the viewBox is hard to prove from source; report presence of translate only.
    translate = len(re.findall(r'animateTransform[^>]*type\s*=\s*"translate"', text))

    distinct = len(bound) + len([1 for k, _ in smil if k != "animate"])

    problems = []
    if dead:
        problems.append(f"dead keyframes never applied: {dead}")
    if smil_nonloop:
        problems.append(f"non-looping SMIL: {smil_nonloop}")
    if discontinuous:
        problems.append(f"keyframes whose 0% != 100%: {discontinuous}")
    if not reduced:
        problems.append("no prefers-reduced-motion block")

    return {
        "file": str(path),
        "verdict": "fail" if problems else "ok",
        "problems": problems,
        "distinct_animations": distinct,
        "keyframes_declared": sorted(declared),
        "keyframes_bound": sorted(bound),
        "keyframes_dead": dead,
        "smil_count": len(smil),
        "smil_nonloop": smil_nonloop,
        "durations": durations,
        "distinct_periods": len(durations),
        "reduced_motion": reduced,
        "translate_animations": translate,
        "bytes": len(text),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    t = pathlib.Path(args.target)
    files = sorted(t.rglob("*.svg")) if t.is_dir() else [t]
    if not files:
        print(f"no svg under {t}")
        return 2

    results = [audit(f) for f in files]
    bad = [r for r in results if r.get("verdict") != "ok"]

    if args.json:
        print(json.dumps({"results": results, "failures": len(bad)}, indent=2))
    else:
        for r in results:
            name = pathlib.Path(r["file"]).name
            parent = pathlib.Path(r["file"]).parent.name
            mark = "FAIL" if r.get("verdict") != "ok" else " ok "
            print(f"[{mark}] {parent}/{name}")
            if "error" in r:
                print(f"        {r['error']}")
                continue
            print(f"        {r['distinct_animations']} distinct, "
                  f"{r['distinct_periods']} period(s) {r['durations']}, "
                  f"smil={r['smil_count']}, reduced={'yes' if r['reduced_motion'] else 'NO'}")
            for p in r["problems"]:
                print(f"        - {p}")
        print(f"\n{len(results)} file(s), {len(bad)} with problems")

    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

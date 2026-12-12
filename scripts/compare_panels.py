#!/usr/bin/env python3
"""Compare two arms' panel ballots, and decide condition 1 honestly.

Condition 1 as written is "the CTT artifacts are markedly better than the other two sessions'". That
is a claim about a difference, so it needs a decision rule fixed before the numbers are in, or the
threshold gets chosen after seeing them.

The rule, fixed here:

    on a topic, CTT leads the best comparator by at least 1.0 on the mean of the three dimensions,
    and leads it on requirements specifically, and does not lose on either of the other two.

Three conditions, and each one is there because a weaker rule would pass on something that is not
"markedly better":

  - the mean gap, so a win on one dimension and a loss on another is not a win;
  - requirements explicitly, because that is what the brief asked for and a pretty picture that misses
    the request is not better work;
  - no losing dimension, because 5/5/2 against 4/4/4 is not a win no matter what the mean says.

Usage:
    python scripts/compare_panels.py ctt.json other1.json other2.json --label ctt
"""
import argparse
import json
import pathlib
import statistics as st
import sys

DIMS = ("requirements", "craft", "inspection")
LEAD_REQUIRED = 1.0


def load(path: str) -> dict:
    """Scores per dimension plus the instrument that produced them. Both are needed: a comparison
    between two different reviewer models is a comparison between two rulers, not two artifacts."""
    doc = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    ballots = doc.get("ballots") or []
    if not ballots:
        raise SystemExit(f"{path}: no ballots")
    scores = {d: [b[d] for b in ballots if d in b] for d in DIMS}
    return {
        "scores": scores,
        "model": doc.get("model", "?"),
        "n": len(ballots),
        "image": doc.get("image", "?"),
        "failures": len(doc.get("failures") or []),
    }


def summarize(arm: dict) -> dict:
    return {d: st.mean(arm["scores"][d]) for d in DIMS}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", help="ballot JSONs; the first is the arm under test")
    ap.add_argument("--label", default="arm under test")
    args = ap.parse_args(argv[1:])

    if len(args.files) < 2:
        print("need the arm under test and at least one comparator", file=sys.stderr)
        return 2

    arms = [load(f) for f in args.files]
    names = [args.label] + [pathlib.Path(f).stem for f in args.files[1:]]
    summary = [summarize(a) for a in arms]

    print(f"{'arm':28s} {'req':>6} {'craft':>6} {'insp':>6} {'mean':>6}  n  model")
    for name, s, a in zip(names, summary, arms):
        mean = st.mean(s[d] for d in DIMS)
        print(f"{name[:28]:28s} {s['requirements']:6.2f} {s['craft']:6.2f} "
              f"{s['inspection']:6.2f} {mean:6.2f}  {a["n"]}  {a["model"][:30]}")

    # Every ballot set must come from the same instrument, or the comparison is between rulers.
    models = {a["model"] for a in arms}
    if len(models) > 1:
        print(f"\nDIFFERENT INSTRUMENTS: {models} - these numbers are not comparable", file=sys.stderr)
        return 2

    ctt = summary[0]
    best = max(summary[1:], key=lambda s: st.mean(s[d] for d in DIMS))
    gap = {d: ctt[d] - best[d] for d in DIMS}
    mean_gap = st.mean(gap.values())

    print(f"\nvs best comparator:")
    for d in DIMS:
        sign = "+" if gap[d] >= 0 else ""
        print(f"  {d:13s} {sign}{gap[d]:+.2f}")
    print(f"  {'mean':13s} {mean_gap:+.2f}")

    checks = {
        f"mean leads by >= {LEAD_REQUIRED}": mean_gap >= LEAD_REQUIRED,
        "requirements leads": gap["requirements"] > 0,
        "no dimension loses": min(gap.values()) >= 0,
    }
    print()
    for k, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {k}")

    established = all(checks.values())
    print(f"\nCONDITION 1 {'ESTABLISHED' if established else 'NOT ESTABLISHED'} for {args.label}")
    if not established:
        failing = [k for k, ok in checks.items() if not ok]
        print("  failing: " + "; ".join(failing))
    return 0 if established else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

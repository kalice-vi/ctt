#!/usr/bin/env python3
"""Check a run's receipt against the three-tier architecture it claims to have executed.

Condition 2 of the bench goal is "the run executed the whole three-tier architecture, including a
reviewer input pass and a reviewer output pass". That is a claim about what happened inside a session
I cannot read from the receipt alone, so it is checked from three independent witnesses:

  1. the receipt's step record - which rows the run ticked, in order;
  2. the mission file - the criteria the run pre-registered before building;
  3. the transcript - whether sub-agent spawns actually appear, because input review and output review
     are sub-agent work and a run that never spawned anything did not run them.

A run that ticks all ten rows without spawning a single sub-agent has skipped both review tiers, and
that is the failure this exists to catch - the tick marks would otherwise look perfect.

Usage:
    python scripts/check_architecture.py --round 534 --topic harbour
"""
import argparse
import json
import pathlib
import re
import sys

SCRATCH = pathlib.Path.home() / "AppData/Local/hermes/cache/scratch" / (
    "ctt-svg-village-20261128/animated-svg")
AGENT_HOME = pathlib.Path.home() / "AppData/Local/hermes"

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

LADDER = ["design-plan", "research-calibration", "review-input", "build-write", "build-verify",
          "review-visual", "review-output", "delivery-emit", "level-up", "workflow-audit"]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--topic", required=True)
    args = ap.parse_args(argv[1:])

    run = SCRATCH / f"round{args.round}" / "runs" / f"{args.topic}-three-tier"
    if not run.exists():
        print(f"no run at {run}", file=sys.stderr)
        return 2

    print(f"run: {run}")

    # --- 1. rows ticked, from the mission file -----------------------------------------------
    mission = next((run / "mission").glob("*.md"), None)
    if not mission:
        print("  no mission file", file=sys.stderr)
        return 2
    text = mission.read_text(encoding="utf-8")
    ticked = [int(x) for x in re.findall(r"^- \[x\] (\d+)", text, re.M)]
    unticked = [int(x) for x in re.findall(r"^- \[ \] (\d+)", text, re.M)]
    print(f"  rows ticked  : {ticked or 'none'}")
    print(f"  rows unticked: {unticked or 'none'}")

    # --- 2. criteria pre-registered before the build ----------------------------------------
    prereg = run / "preregistered.json"
    crit = []
    if prereg.exists():
        doc = json.loads(prereg.read_text(encoding="utf-8"))
        crit = doc.get("criteria") or doc.get("items") or []
    print(f"  preregistered: {len(crit)} criteria{' (MISSING FILE)' if not prereg.exists() else ''}")
    tiers = {}
    for c in crit:
        t = c.get("tier")
        tiers[t] = tiers.get(t, 0) + 1
    print(f"  by tier      : {dict(sorted(tiers.items(), key=lambda kv: str(kv[0])))}")

    # --- 3. did the run actually spawn reviewers? -------------------------------------------
    # Input review and output review are sub-agent work. A run with zero spawns did not do them,
    # whatever its tick marks say.
    # The TUI writes a spawn as a "Delegate Nx: <goal>" banner, not as a tool name, so counting
    # "delegate_task" finds nothing on a run that spawned six reviewers. Count the banner, and count
    # the failure banner separately - a spawn that was rejected for a template marker did no review.
    spawns, rejected, goals = 0, 0, []
    transcript_hits = []
    for log in run.glob("stdout.log"):
        body = ANSI.sub("", log.read_text(encoding="utf-8", errors="replace"))
        for m in re.finditer(r"Delegate \d+x: ([^\u2500\n]{0,80})", body):
            goal = m.group(1).strip()
            # A rejected spawn is followed by its error inside the same banner; the banner text is
            # then the goal plus the error, so it is matched rather than counted as a clean spawn.
            if "unexpanded template marker" in body[m.start():m.start() + 400]:
                rejected += 1
            else:
                spawns += 1
            goals.append(goal)
        for pat, label in (("review-input", "review-input"), ("review-output", "review-output"),
                           ("review-visual", "review-visual")):
            n = len(re.findall(pat, body, re.I))
            if n:
                transcript_hits.append(f"{label}x{n}")
    for g in goals:
        print(f"    spawn: {g[:70]}")
    print(f"  transcript   : {', '.join(transcript_hits) or 'no review node mentions'}")
    print(f"  spawns       : {spawns} accepted, {rejected} rejected")

    # --- verdict ---------------------------------------------------------------------------
    problems = []
    if ticked != list(range(1, 11)):
        problems.append(f"ladder incomplete: {len(ticked)}/10 rows")
    if not crit:
        problems.append("no pre-registered criteria")
    if not tiers.get(1) or not tiers.get(2):
        problems.append(f"tiers not both present: {tiers}")
    if spawns == 0:
        problems.append(f"no accepted sub-agent spawns ({rejected} rejected): reviewers did not run")
    if not (run / "NOTES.md").exists():
        problems.append("no NOTES.md")

    print()
    if problems:
        print(f"NOT ESTABLISHED ({len(problems)}):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("ARCHITECTURE ESTABLISHED: 10/10 rows, both tiers pre-registered, "
          f"{spawns} sub-agent spawns recorded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

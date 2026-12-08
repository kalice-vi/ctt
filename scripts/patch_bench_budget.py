"""Raise the bench profiles' agent budget to what the arm actually asks for.

`run_arm.py` passes --max-turns 120 --budget 900 on the command line, but the
profile's config.yaml carries agent.max_turns: 40 / run_budget_seconds: 300 and
wins. Every arm therefore stopped at 40 turns, and a delegate_task child (which
costs turns to spawn, wait for and read) was the first thing to be dropped: the
pelican CTT arm spent three rounds reporting that the input review could not be
completed without ever spawning a reviewer. A comparison run at 40 turns against
a 120-turn claim is not the run the receipt describes.

The budget is a property of the arm being measured, so set it in every profile
the bench uses, and keep the edit idempotent and verifiable.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import yaml

PROFILES = ("bmnonesol", "bmspowersol", "bmcttsol")
WANT = {"run_budget_seconds": 1800, "max_turns": 200}
# The whole delegation block must be stated, not just the key I came here to change, because
# assigning the section replaces it. Round 64 proved the cost: all three CTT arms reached
# `review-output` and could not obtain an independent reviewer, because this assignment left the
# profile with only `max_concurrent_children` and dropped `oneshot_max_children`, which then fell
# back to a default of two. The runtime's own words, from the pelican arm: "Delegation budget for
# this one-shot run is exhausted (2/2 subagents used; delegation.oneshot_max_children)". The two
# children had gone to the input review, both abstaining, so the output review was unreachable and
# the arm refused - correctly - to grade itself. The limit that stranded it was set here.
DELEGATION = {"max_concurrent_children": 4, "oneshot_max_children": 50}


def main(argv: list[str]) -> int:
    home = Path(argv[1] if len(argv) > 1 else Path.home() / "AppData/Local/hermes")
    changed = []
    for name in PROFILES:
        cfg = home / "profiles" / name / "config.yaml"
        if not cfg.is_file():
            print(f"{name}: no config.yaml, skipped")
            continue
        doc = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
        agent = doc.setdefault("agent", {})
        before = {k: agent.get(k) for k in WANT}
        if all(before[k] == v for k, v in WANT.items()) and doc.get("delegation") == DELEGATION:
            print(f"{name}: already {json.dumps(WANT)}")
            continue
        backup = cfg.with_suffix(f".yaml.bak-budget-{time.strftime('%Y%m%d%H%M%S')}")
        shutil.copy2(cfg, backup)
        agent.update(WANT)
        # Merge rather than replace: this assignment is how `oneshot_max_children` disappeared
        # from three profiles in the first place. A key that lives here and is not named above
        # must survive a run of this script.
        section = doc.get("delegation") if isinstance(doc.get("delegation"), dict) else {}
        section.update(DELEGATION)
        doc["delegation"] = section
        cfg.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
        # Read back through a fresh load: a dump that loses a section is exactly the failure
        # this file exists to prevent, and only a re-parse can see it.
        again = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
        # Compare against what the source document actually had, not a fixed list: a profile
        # with an empty `plugins:` section legitimately round-trips to no key at all, and
        # demanding it would reject a correct write.
        lost = [k for k in doc if k not in again]
        if lost:
            shutil.copy2(backup, cfg)
            print(f"{name}: DUMP LOST {lost}, restored from {backup.name}")
            return 1
        changed.append((name, before, {k: again["agent"].get(k) for k in WANT}, backup.name))
    for name, before, after, bak in changed:
        print(f"{name}: {json.dumps(before)} -> {json.dumps(after)} (backup {bak})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

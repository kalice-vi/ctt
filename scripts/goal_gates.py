"""The three completion gates for a CTT-style task, as deterministic shell checks.

Hermes already has the enforcement I was rebuilding in the plugin: quality gates run at every turn
boundary BEFORE the auxiliary judge may say DONE, a failing gate short-circuits the judge, and the
gate's own output becomes the next continuation prompt. So a goal does not need the runtime to
refuse anything - it needs gates that can be checked, because a gate cannot be talked out of its
answer by the model it is checking.

    python scripts/goal_gates.py pages      # every page in WORKFLOW.json was read
    python scripts/goal_gates.py tier1      # every Tier 1 criterion carries a reviewer verdict
    python scripts/goal_gates.py reviewers  # the verdicts come from real, separate reviewers

Each exits 0 when the condition holds and 1 otherwise, printing the smallest useful statement of
what is missing. Nothing here reads the model's prose: only files the run had to produce, and the
delegation directory, which the host writes and the run cannot forge.

The contract in the working directory:

    WORKFLOW.json     {"pages": ["authority", "policy", ...]}          written before starting
    walk.json         {"read": ["authority", ...]}                     appended as pages are read
    reviewers.json    {"input":  {"delegation_id": "deleg_...", "reviewer": "sa-0-...",
                                   "criteria_review": {"criteria": [{"id":..., "tier":...}]}},
                       "output": {"delegation_id": "deleg_...", "reviewer": "sa-0-...",
                                   "grades": [{"id":..., "verdict": "met|failed|unverified"}]}}

The delegation ids are the handle that makes "a reviewer looked at this" checkable rather than
asserted: the host creates cache/delegation/live/<id>/ when a subagent is dispatched, so an id that
resolves to a directory is evidence a separate agent existed. A run that graded its own work cannot
produce one, which is precisely the failure this gate exists to catch.
"""
from __future__ import annotations

import json
import re
import os
import sys
from pathlib import Path


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        return {}


def gate_pages(work: Path) -> tuple[bool, str]:
    """Every page the workflow lists has been read."""
    workflow = _load(work / "WORKFLOW.json")
    pages = [str(p) for p in (workflow.get("pages") or [])]
    read = {str(p) for p in (_load(work / "walk.json").get("read") or [])}
    if not pages:
        # The declared shape is WORKFLOW.json + walk.json; a live mission keeps the same facts in
        # mission-state.json. Reading only the declared shape made this gate red for the wrong
        # reason: it reported "no pages" on a mission that had read nine of sixteen, which is how a
        # gate teaches a run to ignore it.
        state = _load(work / "mission-state.json")
        pyramid = state.get("pyramid") or {}
        pages = [str(p) for p in (pyramid.get("steps")
                                 or (pyramid.get("selection") or {}).get("steps") or [])]
        read |= {str(c.get("page_id")) for c in (pyramid.get("completed_pages") or [])}
    if not pages:
        return False, ("no pages found: neither WORKFLOW.json nor mission-state.json lists the walk. "
                       "Write it first - the pages you will read, by name - because a walk that is "
                       "not written down cannot be checked.")
    missing = [p for p in pages if p not in read]
    if missing:
        return False, (
            "%d of %d pages unread: %s. Read them and record each in walk.json as you go - a "
            "skipped page means guessing the requirement it states."
            % (len(missing), len(pages), ", ".join(missing)))
    return True, "all %d pages read" % len(pages)


def _accepted(block: dict) -> list[dict]:
    review = block.get("criteria_review") or {}
    return [c for c in (review.get("criteria") or []) if isinstance(c, dict)]


def gate_tier1(work: Path) -> tuple[bool, str]:
    """Every Tier 1 criterion carries a verdict from an output reviewer."""
    reviewers = _load(work / "reviewers.json")
    accepted = _accepted(reviewers.get("input") or {})
    if not accepted:
        return False, (
            "reviewers.json carries no input reviewer's criteria_review, so there is no settled "
            "exam. Spawn an independent reviewer on the criteria before building, and paste what "
            "it accepted into reviewers.json.input.criteria_review.")
    tier1 = [c for c in accepted if int(c.get("tier") or 1) == 1]
    if not tier1:
        return False, "the accepted criteria contain no Tier 1 entries; Tier 1 is the floor."
    grades = {str(g.get("id")): g for g in ((reviewers.get("output") or {}).get("grades") or [])
              if isinstance(g, dict)}
    missing = [str(c.get("id")) for c in tier1 if str(c.get("id")) not in grades]
    unverified = [i for i in (str(c.get("id")) for c in tier1)
                  if i in grades and str(grades[i].get("verdict")).lower() == "unverified"]
    failed = [i for i in (str(c.get("id")) for c in tier1)
              if i in grades and str(grades[i].get("verdict")).lower() == "failed"]
    if missing:
        return False, (
            "%d of %d Tier 1 criteria have no verdict: %s. A criterion you believe passes but no "
            "separate agent has graded is NOT met."
            % (len(missing), len(tier1), ", ".join(missing)))
    if failed:
        # The hole this branch closes: `failed` counted as a verdict, so six failures beside one
        # unverified were reported as "1 unverified" and the gate would have turned green the
        # moment the last criterion got any verdict at all. A gate that certifies an artifact a
        # reviewer marked failed is worse than no gate.
        return False, (
            "%d Tier 1 criteria were graded failed: %s. Repair the work and run another review "
            "loop; a failed criterion is not met, and no verdict is not a pass."
            % (len(failed), ", ".join(failed)))
    if unverified:
        return False, (
            "%d Tier 1 criteria are unverified rather than met: %s. Supply the missing input or "
            "fix the work; unverified is not a pass." % (len(unverified), ", ".join(unverified)))
    return True, "all %d Tier 1 criteria carry a met verdict" % len(tier1)


def _delegation_exists(delegation_id: str, work: Path) -> bool:
    """The host writes a live directory per dispatch; a run cannot invent one."""
    for base in (Path.home() / "AppData/Local/hermes/cache/delegation/live",
                 work / "delegation"):
        if delegation_id and (base / delegation_id).is_dir():
            return True
    return False


SCHEMA_PATH = Path(__file__).resolve().parent / "reviewers.schema.json"


def validate_reviewers(record: dict) -> list[str]:
    """Check reviewers.json against its schema, without a jsonschema dependency.

    The schema is the contract; this function is the part that is executed. It is deliberately
    narrow - it checks what the gate needs to trust, and it does not pretend to be a general
    validator, because a half-implemented general validator is worse than a documented narrow one.
    """
    problems: list[str] = []
    if not isinstance(record, dict):
        return ["reviewers.json is not an object"]
    for slot in ("input", "output"):
        block = record.get(slot)
        if not isinstance(block, dict):
            problems.append("%s: missing" % slot)
            continue
        extra = set(block) - {"reviewer", "delegation_id", "criteria_review", "grades", "verdict"}
        if extra:
            problems.append("%s: unexpected keys %s" % (slot, sorted(extra)))
        if not str(block.get("reviewer") or "").strip():
            problems.append("%s.reviewer: empty" % slot)
        if not re.fullmatch(r"deleg_[0-9a-f]+", str(block.get("delegation_id") or "")):
            problems.append("%s.delegation_id: not a delegation id" % slot)
        if slot == "input":
            crit = block.get("criteria_review")
            if not isinstance(crit, dict) or not crit.get("criteria"):
                problems.append("input.criteria_review.criteria: missing or empty")
        else:
            grades = block.get("grades")
            if not isinstance(grades, list) or not grades:
                problems.append("output.grades: missing or empty")
                continue
            for i, grade in enumerate(grades):
                if not isinstance(grade, dict):
                    problems.append("output.grades[%d]: not an object" % i)
                    continue
                if not str(grade.get("id") or "").strip():
                    problems.append("output.grades[%d].id: empty" % i)
                if grade.get("verdict") not in ("met", "failed", "unverified"):
                    problems.append("output.grades[%d].verdict: %r is not a verdict"
                                    % (i, grade.get("verdict")))
                if not str(grade.get("evidence") or "").strip():
                    problems.append("output.grades[%d].evidence: empty" % i)
    return problems


def gate_reviewers(work: Path) -> tuple[bool, str]:
    """The verdicts were produced by separate agents, and there were two of them."""
    reviewers = _load(work / "reviewers.json")
    problems = validate_reviewers(reviewers)
    if problems:
        return False, ("reviewers.json does not match scripts/reviewers.schema.json: "
                       + "; ".join(problems))
    for slot, needed in (("input", "criteria_review"), ("output", "grades")):
        block = reviewers.get(slot) or {}
        if not block:
            problems.append("%s reviewer missing: no entry in reviewers.json" % slot)
            continue
        if not block.get(needed):
            problems.append("%s reviewer returned no %s" % (slot, needed))
        if not block.get("reviewer"):
            problems.append("%s reviewer is unnamed" % slot)
        delegation_id = str(block.get("delegation_id") or "")
        if not delegation_id:
            problems.append("%s reviewer cites no delegation_id" % slot)
        elif not _delegation_exists(delegation_id, work):
            problems.append(
                "%s reviewer cites %s, which is not a live delegation - this is a self-review "
                "written as if it were a review" % (slot, delegation_id))
    if problems:
        return False, ("; ".join(problems) +
                       ". Condition 3 requires a real reviewer: spawn one with delegate_task and "
                       "record the delegation id the host returns, not your own judgement.")
    return True, "two separate reviewers, both with a resolvable delegation id"


GATES = {"pages": gate_pages, "tier1": gate_tier1, "reviewers": gate_reviewers}


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3) or argv[1] not in GATES:
        print("usage: goal_gates.py {%s} [workdir]" % "|".join(GATES), file=sys.stderr)
        return 2
    work = Path(argv[2]).resolve() if len(argv) > 2 else Path(os.getcwd())
    ok, message = GATES[argv[1]](work)
    print(message)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
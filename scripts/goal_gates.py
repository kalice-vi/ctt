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
    """Every page the record claims was read must carry the tool call that read it.

    The first version required WORKFLOW.json or mission-state.json to list the walk, which made the
    gate measurable only against the plugin's own arm: the goal arm writes walk.json and has no
    workflow file, so the gate failed on a missing file rather than on missing evidence. A gate that
    can only read one arm cannot compare two, which is the reason it exists.

    The distinction kept: a workflow file that declares no pages is a broken workflow and is
    refused; no workflow file at all means the walk is judged on its own evidence.
    """
    walk = work / "walk.json"
    workflow = work / "WORKFLOW.json"
    state = work / "mission-state.json"

    declared, workflow_present = [], workflow.exists() or state.exists()
    for path in (workflow, state):
        if not path.exists():
            continue
        try:
            data = _load(path)
        except Exception:
            continue
        pyramid = data.get("pyramid") or {}
        declared = list(data.get("pages")
                        or pyramid.get("steps")
                        or (pyramid.get("selection") or {}).get("steps")
                        or [])
        if declared:
            break
    if workflow_present and not declared:
        return False, (
            "no pages found: neither WORKFLOW.json nor mission-state.json lists the walk. Write it "
            "first - the pages you will read, before you read them.")

    if not walk.exists():
        return False, "no walk.json: the record of which pages were read is missing"
    record = _load(walk)
    # Two writers, two names for the same thing: the plugin's own code appends `transitions`, and
    # the goal text asks for `read`. Accepting both is the whole point of a shared ruler.
    entries = record.get("read") or record.get("transitions") or []
    read, unevidenced = set(), []
    for entry in entries:
        if isinstance(entry, str):                     # a bare page name carries no evidence
            read.add(entry); unevidenced.append(entry); continue
        page = str(entry.get("page") or entry.get("stage") or "")
        ids = entry.get("tool_call_ids") or ([entry["tool_call_id"]] if entry.get("tool_call_id") else [])
        if page and ids:
            read.add(page)
        elif page:
            read.add(page); unevidenced.append(page)

    if not read:
        return False, "walk.json records no page transitions"
    if unevidenced:
        # A page name with no tool call is a claim that it was read, not a record of reading it.
        return False, (
            "%d transitions carry no tool_call_id: %s. Record the call that read each page - a list "
            "of page names is an assertion, and this gate reads evidence."
            % (len(unevidenced), ", ".join(sorted(unevidenced))))

    missing = [page for page in declared if page not in read]
    if missing:
        return False, (
            "%d of %d pages unread: %s. Read them and record each in walk.json as you go - a skipped "
            "page means guessing the requirement it states."
            % (len(missing), len(declared), ", ".join(missing)))
    if declared:
        return True, "all %d pages read, each carrying the tool call that read it" % len(declared)
    return True, "%d transitions, each carrying the tool call that read it" % len(read)


def _accepted(block: dict) -> list[dict]:
    review = (block or {}).get("criteria_review") or {}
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
    """A delegation id is real if the host created a directory for it, under any profile.

    The first version looked only in the current profile's cache, and so declared the goal arm's
    reviewers to be self-reviews written as reviews - the arm had run under `bmgoalsol`, and the ids
    were real, sitting in that profile's cache. A gate that accuses an honest reviewer of fabrication
    is worse than no gate: it replaces a measurement with a false finding.
    """
    if not delegation_id.startswith("deleg_"):
        return False
    home = Path.home()
    candidates = [
        home / "AppData" / "Local" / "hermes" / "cache" / "delegation" / "live" / delegation_id,
        home / ".hermes" / "cache" / "delegation" / "live" / delegation_id,
    ]
    profiles = home / "AppData" / "Local" / "hermes" / "profiles"
    if profiles.is_dir():
        candidates += [d / "cache" / "delegation" / "live" / delegation_id for d in profiles.iterdir()]
    # an explicit override, so a benchmark can point at the tree its arm actually ran in
    for env in ("CTT_DELEGATION_ROOT", "HERMES_DELEGATION_ROOT"):
        root = os.environ.get(env)
        if root:
            candidates.append(Path(root) / delegation_id)
    return any(path.is_dir() for path in candidates)


SCHEMA_PATH = Path(__file__).resolve().parent / "reviewers.schema.json"


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def validate_reviewers(record: dict) -> list[str]:
    """Validate reviewers.json against scripts/reviewers.schema.json.

    The first version of this function was hand-written and the schema file beside it was never
    read - a reader pointed out that the schema was decoration. This walks the schema instead, so
    the file is the contract and the code only applies it. It supports the subset the schema uses:
    object/array/string, `required`, `enum`, `pattern`, `minItems`, `minLength`, and `$ref` to
    `#/definitions/...`.
    """
    schema = _schema()
    problems: list[str] = []

    def resolve(node: dict) -> dict:
        if "$ref" in node:
            ref = node["$ref"].split("/")[-1]
            merged = dict(schema["definitions"][ref])
            merged.update({k: v for k, v in node.items() if k != "$ref"})
            return merged
        return node

    def walk(value, node: dict, path: str) -> None:
        node = resolve(node)
        kind = node.get("type")
        if kind == "object" or "properties" in node:
            if not isinstance(value, dict):
                problems.append("%s: expected an object" % path); return
            for key in node.get("required", []):
                if key not in value:
                    problems.append("%s.%s: required" % (path, key))
            props = node.get("properties", {})
            for key, sub in props.items():
                if key in value:
                    walk(value[key], sub, "%s.%s" % (path, key))
            if node.get("additionalProperties") is False:
                for key in value:
                    if key not in props:
                        problems.append("%s.%s: unexpected" % (path, key))
        elif kind == "array":
            if not isinstance(value, list):
                problems.append("%s: expected an array" % path); return
            if len(value) < int(node.get("minItems", 0)):
                problems.append("%s: fewer than %s items" % (path, node["minItems"]))
            items = node.get("items")
            if isinstance(items, dict):
                for i, item in enumerate(value):
                    walk(item, items, "%s[%d]" % (path, i))
        elif kind == "string":
            if not isinstance(value, str):
                problems.append("%s: expected a string" % path); return
            if len(value) < int(node.get("minLength", 0)):
                problems.append("%s: shorter than %s" % (path, node["minLength"]))
            if "enum" in node and value not in node["enum"]:
                problems.append("%s: %r is not one of %s" % (path, value, node["enum"]))
            if "pattern" in node and not re.fullmatch(node["pattern"], value):
                problems.append("%s: %r does not match %s" % (path, value, node["pattern"]))

    walk(record, schema, "reviewers.json")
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
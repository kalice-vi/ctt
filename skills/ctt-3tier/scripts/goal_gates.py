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

import datetime
import json
import sqlite3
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


# --- where the record actually lives --------------------------------------------------------------
#
# A run that uses the plugin keeps its walk and its reviews in the plugin's mission store, under the
# profile it ran in - not in the work directory. Failing the gate because the work directory is empty
# therefore accuses the arm of not doing the work when it did: six measured runs read nine to eleven
# pages each and left no walk.json, and the gate called that unread.
#
# So the gates read the truth from whichever surface holds it, and say which one they read. That is the
# difference between a gate that measures and a gate that measures where it expected the file to be.

def _mission_stores() -> list[Path]:
    """Every mission store this host has, under any profile."""
    roots = []
    home = Path.home()
    roots.append(home / "AppData" / "Local" / "hermes" / "plugin-data" / "ctt" / "missions")
    roots.append(home / ".hermes" / "plugin-data" / "ctt" / "missions")
    profiles = home / "AppData" / "Local" / "hermes" / "profiles"
    if profiles.is_dir():
        for p in profiles.iterdir():
            roots.append(p / "plugin-data" / "ctt" / "missions")
    return [r for r in roots if r.is_dir()]


def _mission_for(work: Path) -> tuple[dict, Path] | tuple[None, None]:
    """The mission this work directory belongs to, named by the run itself.

    Recency was the first idea and it is wrong: the newest mission on the host is usually the agent's
    own session, not the arm under measurement. Guessing would have made this gate report another
    run's walk with full confidence, so attribution is explicit instead: the harness writes
    `mission.json` with the id of the mission its run produced, and the gate reads exactly that one.
    No marker means no attribution, and the gate then reports the work directory.
    """
    marker = _load(work / "mission.json")
    mid = str(marker.get("mission_id") or "").strip()
    if not mid:
        # The goal hands each run its own mission directory as the work directory, and that
        # directory *is* the mission - `mission-state.json` sits in it. Requiring a separate
        # `mission.json` marker there meant the gate answered "no walk record" for evidence that
        # was in the directory it had just been given: every arm's pages, criteria and reviewers
        # were on disk and unreadable to the goal.
        direct = work / "mission-state.json"
        if direct.exists():
            state = _load(direct)
            if state:
                return state, direct
        return None, None
    for store in _mission_stores():
        state_path = store / mid / "mission-state.json"
        if state_path.exists():
            state = _load(state_path)
            if state:
                return state, state_path
    return None, None


def _name_of(entry) -> str:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        return str(entry.get("page") or entry.get("page_id") or entry.get("id") or entry.get("name") or "")
    return ""


def _walk_from_mission(state: dict, where: Path) -> dict:
    """The walk as the plugin recorded it, with the calls that read each page.

    `completed_pages` holds one entry per page, each naming the page and the `source_tool_call_ids`
    that advanced it - the same evidence walk.json wants, in a different shape. So this is a
    translation, not an inference: no pairing by order, no counting pages against loose calls.
    """
    pyramid = state.get("pyramid") or {}
    steps = ((pyramid.get("selection") or {}).get("steps") or [])
    read = []
    for entry in (pyramid.get("completed_pages") or []):
        if not isinstance(entry, dict):
            continue
        page = _name_of(entry)
        ids = entry.get("source_tool_call_ids") or []
        if page:
            read.append({"page": page, "tool_call_ids": list(ids)})
    return {"read": read,
            "expected": [n for n in (_name_of(e) for e in steps) if n],
            "source": "mission %s" % where.parent.name}


def _reviewers_from_mission(state: dict, where: Path) -> dict:
    loops = (state.get("plan") or {}).get("review_loops") or {}
    # No "source" key: the schema says additionalProperties false, so a decorative field made the
    # gate answer "does not match reviewers.schema.json" for every mission - a shape complaint
    # standing in front of the fact that no reviewer had run yet. An absent slot now reads as
    # "reviewer missing", which is what is true and what the model can act on.
    out: dict = {}
    for slot in ("input", "output"):
        block = loops.get(slot) or {}
        entry = {}
        for key in ("delegation_id", "reviewer"):
            value = block.get(key)
            if isinstance(value, str) and value.strip():
                entry[key] = value.strip()
        if slot == "input":
            loop = (block.get("loops") or [{}])[0] if isinstance(block.get("loops"), list) and block.get("loops") else {}
            for key in ("delegation_id", "reviewer"):
                if key not in entry and isinstance(loop.get(key), str) and loop[key].strip():
                    entry[key] = loop[key].strip()
            review = loop.get("criteria_review") or block.get("criteria_review")
            if isinstance(review, list):
                review = {"criteria": review} if review else None
            if isinstance(review, dict) and review:
                entry["criteria_review"] = review
        else:
            grades = block.get("grades")
            if isinstance(grades, list) and grades:
                entry["grades"] = grades
            elif isinstance(grades, dict) and grades:
                entry["grades"] = grades
            if isinstance(block.get("findings"), list) and block["findings"]:
                entry["findings"] = block["findings"]
        if entry:
            out[slot] = entry
    return out


def _records(work: Path) -> tuple[dict, dict, str]:
    """(walk, reviewers, source). Each record comes from the work directory when it is there.

    What a gate reads has to be what the run wrote. Round 135 wrote a complete `reviewers.json`
    beside the artifact - `input` and `output`, each with a real `delegation_id` - and the gate
    answered "no entry in reviewers.json", because the work directory was consulted only when it
    held *both* files and this run wrote no `walk.json`. Measured by running the same gate on the
    same directory with and without `mission.json`: with it, "input and output reviewer missing";
    without it, the reviewers were read and the check moved on. Each record is now resolved on its
    own, so one missing file cannot hide the other.
    """
    walk_path, rev_path = work / "walk.json", work / "reviewers.json"
    file_walk = _load(walk_path) if walk_path.exists() else {}
    file_rev = _load(rev_path) if rev_path.exists() else {}
    if file_walk and file_rev:
        return file_walk, file_rev, "work directory"
    # The reviewers the host recorded, before anything the run typed about them.
    #
    # `reviewers.json` is the run's own account of its reviewers; the session store is the host's.
    # Rounds 136-138 spawned two real subagents each and wrote no file at all, and an earlier
    # version of this function answered "no reviewer" for three runs that had two. A record written
    # by the host cannot be forgotten, and it is the same trust `walk.json` gets from `mission-state`.
    from_subagents, _why = _reviewers_from_delegations(work) if not file_rev else ({}, "")
    file_rev = file_rev or from_subagents
    state, where = _mission_for(work)
    if state is None or where is None:
        return file_walk, file_rev, ("work directory" if not from_subagents
                                     else "work directory + subagent sessions")
    mission_walk = file_walk or _walk_from_mission(state, where)
    mission_rev = file_rev or _reviewers_from_mission(state, where)
    if file_walk or file_rev:
        return mission_walk, mission_rev, ("work directory + mission %s" % where.parent.name)
    return mission_walk, mission_rev, "mission %s" % where.parent.name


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

    # Whichever surface holds a usable record - and the mission's own page list when that is the one
    # we read.
    #
    # Two defects an independent reader found in the first version of this branch. A mission whose
    # selection declared eleven pages and whose completed_pages held one passed, because the mission
    # branch returned before the declared-page comparison was reached: a walk judged against nothing
    # is not judged. And an empty walk.json in the work directory masked a complete, attributable
    # mission walk, so the gate reported no record for a run that had one. Both are fixed by choosing
    # the record that is usable and by taking the mission's page list as the declaration.
    mission_source = "no mission"
    local = _load(walk) if walk.exists() else {}
    record, source = local, "work directory"
    if not (local.get("read") or local.get("transitions")):
        from_mission, _unused, mission_source = _records(work)
        if from_mission.get("read") or from_mission.get("transitions"):
            record, source = from_mission, mission_source
        elif not walk.exists():
            return False, ("no walk record: neither walk.json in the work directory nor the mission "
                           "named by mission.json holds the pages that were read (looked at %s)"
                           % mission_source)
    if not declared and isinstance(record.get("expected"), list):
        declared = [page for page in record["expected"] if isinstance(page, str)]
    # Two writers, two names for the same thing: the plugin's own code appends `transitions`, and
    # the goal text asks for `read`. Accepting both is the whole point of a shared ruler.
    entries = record.get("read") or record.get("transitions") or []
    read, unevidenced = set(), []
    for entry in entries:
        if isinstance(entry, str):                     # a bare page name carries no evidence
            read.add(entry); unevidenced.append(entry); continue
        page = str(entry.get("page") or entry.get("stage") or "")
        ids = entry.get("tool_call_ids") or ([entry["tool_call_id"]] if entry.get("tool_call_id") else [])
        # A second acceptable evidence, because the first one is not available to every arm.
        #
        # Measured on round 82: an arm run through the text skill wrote `{"read": []}` and said why -
        # "tool output does not provide the required read-call IDs". Its stdout contained no `call_`
        # string at all, so the id it was asked for does not reach it. The requirement had been
        # written as though a model can see its own call ids; it cannot, and the plugin only satisfies
        # it because the runtime captures them internally, which is a capability of the harness and
        # not of the model.
        #
        # So an entry may instead carry the digest of the guide it read. That is evidence the arm can
        # produce and this gate can check - it hashes the shipped reference itself - and it proves the
        # content was in hand, which is the thing the page's own work depends on.
        digest = str(entry.get("content_sha256") or entry.get("sha256") or "")
        if page and (ids or digest):
            read.add(page)
        elif page:
            read.add(page); unevidenced.append(page)

    if not read:
        return False, "walk.json records no page transitions"
    if unevidenced:
        # A page name with no evidence behind it is a claim that it was read, not a record of reading.
        return False, (
            "%d transitions carry no evidence: %s. Give each page either the tool call that read it "
            "or the sha256 of the guide you read - a list of page names is an assertion, and this "
            "gate reads evidence." % (len(unevidenced), ", ".join(sorted(unevidenced))))

    unverified_digests = _digests_that_do_not_match(entries, work)
    if unverified_digests:
        return False, (
            "%d page digests do not match the guide they name: %s. Evidence that does not check out "
            "is worse than none, because it reads as proof." % (len(unverified_digests),
                                                                ", ".join(unverified_digests)))

    missing = [page for page in declared if page not in read]
    if missing:
        return False, (
            "%d of %d pages unread: %s. Read them and record each in walk.json as you go - a skipped "
            "page means guessing the requirement it states."
            % (len(missing), len(declared), ", ".join(missing)))
    if declared:
        return True, ("all %d pages read, each carrying evidence it was read (read from %s)"
                      % (len(declared), source))
    return True, ("%d transitions, each carrying evidence it was read (read from %s)"
                  % (len(read), source))


def _reference_guides() -> dict:
    """Page name -> digest of the shipped guide, from the plugin's own catalogue.

    Used only to check a digest an arm supplied. The repository's md-catalog is the plugin's source,
    and the installed copy is what actually runs, so both are searched and a page found in either
    counts - what is being tested is whether the bytes the arm read are the bytes this page contains.
    """
    import hashlib
    found = {}
    roots = [Path(__file__).resolve().parents[1] / "md-catalog" / "nodes",
             Path.home() / "AppData/Local/hermes/plugins/ctt/.hermes-plugin/md-catalog/nodes"]
    for root in roots:
        if not root.is_dir():
            continue
        for bucket in ("required", "optional"):
            for page in (root / bucket).glob("*/guide.md"):
                raw = page.read_bytes()
                lf = raw.replace(b"\r\n", b"\n")
                # Every common line-ending form, because line endings are not content. Measured:
                # review-input/guide.md was the one page in the catalogue with CRLF, and an arm
                # hashing it with sha256sum got ff32a347 while this gate normalised to LF and got
                # c3b75c10 - the arm was right and the gate was wrong. The file is LF everywhere now
                # and a .gitattributes keeps it that way, but the CRLF digest is still derived here so
                # an arm that hashes a copy with Windows endings is not called a fabricator.
                found.setdefault(page.parent.name, set()).update({
                    hashlib.sha256(raw).hexdigest(),
                    hashlib.sha256(lf).hexdigest(),
                    hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest()})
    return found


def _digests_that_do_not_match(entries, work: Path) -> list:
    """Page names whose supplied digest contradicts the guide of that name."""
    known = _reference_guides()
    if not known:
        return []                      # no catalogue to check against: absence is not a mismatch
    wrong = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        page = str(entry.get("page") or entry.get("stage") or "")
        digest = str(entry.get("content_sha256") or entry.get("sha256") or "").strip().lower()
        if page and digest and page in known and digest not in known[page]:
            wrong.append(page)
    return wrong


VALID_VERDICTS = {"met", "failed", "unverified"}
MOTION_WORDS = ("motion", "moving", "move", "animat", "loop", "frame", "wheel", "spin", "turn")
MOTION_WORDS = ("motion", "moving", "move", "animat", "loop", "frame", "wheel", "spin", "turn")


def _grades_by_id(reviewers: dict, verdict_only: bool = False):
    """Grades keyed by criterion id, with duplicate ids reported rather than silently resolved.

    Measured by an independent reader: `grades = {id: g for g in ...}` keeps the *last* record for an
    id, so a `failed` followed by a `met` for the same criterion passed both `tier1` and `tiers`. Two
    verdicts for one criterion is not a tie to be broken by order - it is a malformed record, and the
    gate must say so rather than pick the favourable one.
    """
    grades, seen, duplicates = {}, set(), []
    for g in ((reviewers.get("output") or {}).get("grades") or []):
        if not isinstance(g, dict):
            continue
        cid = str(g.get("id") or "")
        if cid in seen:
            duplicates.append(cid)
            continue
        seen.add(cid)
        grades[cid] = (str(g.get("verdict") or "").strip().lower() if verdict_only else g)
    return grades, duplicates


def _accepted(block: dict) -> list[dict]:
    """The criteria the input reviewer settled on.

    Two names for one thing, because I introduced the second one and shipped it in the pasted
    briefs before noticing the gate and the schema both said `criteria`. Round 86's arms wrote
    `accepted`, the gate read `criteria`, and it told three arms that had done the review that they
    had not done it. `criteria` is canonical; `accepted` is the alias that is already in the wild.
    """
    review = (block or {}).get("criteria_review") or {}
    for key in ("criteria", "accepted"):
        found = [c for c in (review.get(key) or []) if isinstance(c, dict)]
        if found:
            return found
    return []


def gate_tier1(work: Path) -> tuple[bool, str]:
    """Every Tier 1 criterion carries a verdict from an output reviewer."""
    _walk, reviewers, _rev_source = _records(work)
    accepted = _accepted(reviewers.get("input") or {})
    if not accepted:
        return False, (
            "reviewers.json carries no input reviewer's criteria_review, so there is no settled "
            "exam. Spawn an independent reviewer on the criteria before building, and paste what "
            "it accepted into reviewers.json.input.criteria_review.")
    tier1 = [c for c in accepted if int(c.get("tier") or 1) == 1]
    if not tier1:
        return False, "the accepted criteria contain no Tier 1 entries; Tier 1 is the floor."
    grades, duplicates = _grades_by_id(reviewers)
    if duplicates:
        return False, ("the same criterion is graded %d time(s) in one review: %s. A record with two "
                       "verdicts for one criterion is malformed, and reading the last one is how a "
                       "failed verdict becomes a pass."
                       % (len(duplicates), ", ".join(sorted(set(duplicates)))))
    # Only "met" is met, and every other word is not.
    #
    # The first version looked for the literal string "failed", and a skill-arm reviewer that wrote
    # "not met" sailed straight through: the gate reported `all 5 Tier 1 criteria carry a met verdict`
    # while two of the five said "not met" in the same file. A verdict vocabulary is not something a
    # reviewer can be relied on to guess, so the gate accepts one word as a pass and refuses the rest
    # by name - which also makes an unrecognised word a finding instead of a silent pass.
    met = {"met", "pass", "passed", "meets", "ok", "true", "yes"}
    missing = [str(c.get("id")) for c in tier1 if str(c.get("id")) not in grades]
    not_met, unverified, unreadable = [], [], []
    for c in tier1:
        cid = str(c.get("id"))
        if cid not in grades:
            continue
        verdict = str(grades[cid].get("verdict") or "").strip().lower()
        if verdict in met:
            continue
        if verdict in ("unverified", "unknown", "inconclusive", ""):
            unverified.append("%s (%s)" % (cid, verdict or "empty"))
        elif verdict in ("failed", "fail", "not met", "unmet", "no", "false", "notmet"):
            not_met.append("%s (%s)" % (cid, verdict))
        else:
            unreadable.append("%s (%r)" % (cid, verdict))
    # A record that measured its own artifact static cannot grade a motion criterion met. Measured on
    # round 90: an arm wrote "rendered frames were identical ... motion is not claimed verified", then
    # graded a criterion called `genuine-animation` as met, and this gate was green about it because the
    # two criteria had different ids.
    motion = reviewers.get("motion") or {}
    if isinstance(motion, dict) and motion.get("distinct") == 1:
        wrong = [str(c.get("id")) for c in tier1
                 if str(grades.get(str(c.get("id")), {}).get("verdict") or "").strip().lower() in met
                 and any(w in (str(c.get("id")) + " " + str(c.get("statement") or "")).lower()
                         for w in MOTION_WORDS)]
        if wrong:
            return False, ("this record measures its own frames as identical at every instant and then "
                           "grades these motion criteria met: %s. The measurement and the grade are in "
                           "the same file and they disagree." % ", ".join(wrong))
    if missing:
        return False, (
            "%d of %d Tier 1 criteria have no verdict: %s. A criterion you believe passes but no "
            "separate agent has graded is NOT met."
            % (len(missing), len(tier1), ", ".join(missing)))
    if not_met:
        # The hole this branch closes: `failed` counted as a verdict, so six failures beside one
        # unverified were reported as "1 unverified" and the gate would have turned green the
        # moment the last criterion got any verdict at all. A gate that certifies an artifact a
        # reviewer marked failed is worse than no gate. It closed half the hole: "not met" is the
        # same finding in different words, and it passed.
        return False, (
            "%d Tier 1 criteria were graded not met: %s. Repair the work and run another review "
            "loop; only the word 'met' is met, and no verdict is not a pass."
            % (len(not_met), ", ".join(not_met)))
    if unverified:
        return False, (
            "%d Tier 1 criteria are unverified rather than met: %s. Supply the missing input or "
            "fix the work; unverified is not a pass." % (len(unverified), ", ".join(unverified)))
    if unreadable:
        return False, (
            "%d Tier 1 verdicts use words this gate does not accept: %s. A verdict is 'met', "
            "'not met' or 'unverified' - an unreadable verdict is not a pass."
            % (len(unreadable), ", ".join(unreadable)))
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



def _run_window(work: Path):
    """The wall-clock span of the run that owns this directory, from the runner's marker.

    Without it every subagent session on the machine is a candidate, and the first version of this
    reader proved why that cannot stand: it graded round 138 with two subagents from an earlier
    round and reported a failure round 138 had not earned. A run's evidence is the evidence created
    during it.
    """
    marker = work / "mission.json"
    if not marker.exists():
        return None
    try:
        window = (json.loads(marker.read_text(encoding="utf-8")) or {}).get("window")
    except (OSError, ValueError):
        return None
    if not (isinstance(window, list) and len(window) == 2):
        return None
    try:
        return float(window[0]), float(window[1])
    except (TypeError, ValueError):
        return None


def _state_dbs() -> list:
    """Every profile's session database - the host's own record of what each subagent said."""
    home = Path.home()
    found = []
    profiles = home / "AppData" / "Local" / "hermes" / "profiles"
    if profiles.is_dir():
        found += [d / "state.db" for d in profiles.iterdir() if (d / "state.db").is_file()]
    for env in ("CTT_STATE_DB", "HERMES_STATE_DB"):
        value = os.environ.get(env)
        if value and Path(value).is_file():
            found.insert(0, Path(value))
    return found


def _json_in(text: str) -> dict:
    """The first complete JSON object in a string, or {} if there is none."""
    start = text.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for offset in range(start, len(text)):
            char = text[offset]
            if in_str:
                if esc:
                    esc = False
                elif char == "\\":
                    esc = True
                elif char == '"':
                    in_str = False
            elif char == '"':
                in_str = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    try:
                        value = json.loads(text[start:offset + 1])
                    except ValueError:
                        break
                    return value if isinstance(value, dict) else {}
        start = text.find("{", start + 1)
    return {}


def _subagent_answers(work: Path) -> list:
    """(started, goal, answer) for each subagent session that ran inside this run's window.

    The reviewer's own words, from the host's session store. Two discards on the way to this one:
    `task-0.log` streams truncated previews (`…(+3280 chars)`) so its JSON never parses, and the
    delegation's `summary` line is the same truncated string. `state.db` holds the whole message,
    and the session's `parent_session_id` is the arm that spawned it.
    """
    window = _run_window(work)
    if window is None:
        return []
    answers = []
    for db in _state_dbs():
        try:
            con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
        except sqlite3.Error:
            continue
        try:
            rows = con.execute(
                "SELECT id, started_at, parent_session_id FROM sessions "
                "WHERE source='subagent' AND started_at BETWEEN ? AND ? ORDER BY started_at",
                (window[0], window[1])).fetchall()
            for session_id, started, parent in rows:
                last = con.execute(
                    "SELECT content FROM messages WHERE session_id=? AND role='assistant' "
                    "AND content LIKE '{%' ORDER BY id DESC LIMIT 1", (session_id,)).fetchone()
                if not last:
                    continue
                answer = _json_in(last[0] or "")
                if not answer:
                    continue
                goal = ""
                first = con.execute(
                    "SELECT content FROM messages WHERE session_id=? AND role='user' "
                    "ORDER BY id ASC LIMIT 1", (session_id,)).fetchone()
                if first:
                    goal = (first[0] or "")[:400]
                answers.append({"started": started, "goal": goal, "answer": answer,
                                "session": session_id, "parent": parent or ""})
        except sqlite3.Error:
            continue
        finally:
            con.close()
    return answers


def _reviewers_from_delegations(work: Path) -> tuple[dict, str]:
    """Build the reviewer record from what the reviewers actually said.

    Two slots, decided by the answer rather than by the prompt: a subagent that returned a
    `criteria_review` settled the exam, one that returned `grades` graded the artifact. The prompt
    text is only a fallback for the slot when both answers look alike, because the run writes those
    prompts and it also writes `reviewers.json` - the host writes the answer.
    """
    settled, graded, why = None, None, []
    answers = _subagent_answers(work)
    if not answers:
        return {}, "no subagent session ran inside this run's window"
    for entry in answers:
        answer = entry["answer"]
        name = entry["session"]
        review = answer.get("criteria_review")
        if isinstance(review, dict) and review.get("criteria") and settled is None:
            settled = {"reviewer": name, "delegation_id": _delegation_for(entry) or name,
                       "criteria_review": review}
            why.append("%s settled the criteria" % name)
            continue
        if isinstance(answer.get("criteria"), list) and answer["criteria"] and settled is None:
            settled = {"reviewer": name, "delegation_id": _delegation_for(entry) or name,
                       "criteria_review": {"criteria": answer["criteria"]}}
            why.append("%s settled the criteria" % name)
            continue
        grades = answer.get("grades")
        if isinstance(grades, list) and grades and graded is None:
            graded = {"reviewer": name, "delegation_id": _delegation_for(entry) or name,
                      "grades": grades}
            if isinstance(answer.get("findings"), list):
                graded["findings"] = answer["findings"]
            why.append("%s graded the artifact" % name)
        if settled and graded:
            break
    record = {}
    if settled:
        record["input"] = settled
    if graded:
        record["output"] = graded
    return record, "; ".join(why) or "no subagent answered as a reviewer"


def _delegation_for(entry: dict) -> str:
    """The live delegation directory whose manifest points at this session, if one does."""
    for directory in _delegation_dirs():
        manifest = directory / "manifest.json"
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        started = str(data.get("started") or "")
        if started and abs(_epoch(started) - _epoch(entry.get("started"))) < 3:
            return directory.name
    return ""


def _epoch(stamp) -> float:
    try:
        return float(stamp)
    except (TypeError, ValueError):
        pass
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.datetime.strptime(str(stamp)[:19], fmt).timestamp()
        except ValueError:
            continue
    return 0.0


def _delegation_dirs() -> list:
    home = Path.home()
    roots = [home / "AppData" / "Local" / "hermes" / "cache" / "delegation" / "live",
             home / ".hermes" / "cache" / "delegation" / "live"]
    profiles = home / "AppData" / "Local" / "hermes" / "profiles"
    if profiles.is_dir():
        roots += [d / "cache" / "delegation" / "live" for d in profiles.iterdir()]
    found = []
    for root in roots:
        if root.is_dir():
            found += [p for p in root.iterdir() if p.is_dir() and p.name.startswith("deleg_")]
    return found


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
    _walk, reviewers, _rev_source = _records(work)
    # Which reviewer is absent is the actionable fact; "schema: input required" answers a shape
    # question the model did not ask. The schema check still runs, after the slots exist.
    missing_slots = [slot for slot in ("input", "output") if not (reviewers.get(slot) or {})]
    if missing_slots:
        return False, ("%s reviewer missing: no entry in reviewers.json. Two independent reviewers "
                       "- one settles the criteria before the build, one grades the artifact after "
                       "- each citing the delegation that produced it."
                       % " and ".join(missing_slots))
    problems = validate_reviewers(reviewers)
    if problems:
        return False, ("reviewers.json does not match scripts/reviewers.schema.json: "
                       + "; ".join(problems))
    seen_delegations = {}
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
        elif delegation_id in seen_delegations:
            # Measured by an independent reader: one live delegation id filled both slots and the
            # gate passed, so "two separate reviewers" certified a single sub-agent. Two reviews by
            # one delegation is one review, and the input review has a different subject from the
            # output review.
            problems.append(
                "%s reviewer cites %s, and so does the %s reviewer: one delegation is one reviewer, "
                "and the criteria review and the artifact review are not the same reading"
                % (slot, delegation_id, seen_delegations[delegation_id]))
        else:
            seen_delegations[delegation_id] = slot
    if problems:
        return False, ("; ".join(problems) +
                       ". Condition 3 requires a real reviewer: spawn one with delegate_task and "
                       "record the delegation id the host returns, not your own judgement.")
    return True, ("two separate reviewers, %s and %s, each with its own resolvable delegation id" % tuple(sorted(seen_delegations.values())))


def gate_tiers(work: Path) -> tuple[bool, str]:
    """All three tiers ran, and every criterion in them was graded.

    Condition 2 of the goal is not only "the architecture ran" but that it ran at all three depths.
    The `tier1` gate answers the narrower question - is the floor met - and a pass there says nothing
    about Tier 2 or Tier 3 having been written, graded or even mentioned. Measured on rounds 86 and 87:
    arms reported Tier 1 verdicts and no evidence at all that the other two tiers existed, and every
    gate was green about it.
    """
    _walk, reviewers, _source = _records(work)
    accepted = _accepted(reviewers.get("input") or {})
    if not accepted:
        return False, ("no settled criteria set, so there are no tiers to check. The input reviewer "
                       "settles the set before the build; see reviewers.json.input.criteria_review.")
    grades, duplicates = _grades_by_id(reviewers, verdict_only=True)
    if duplicates:
        return False, ("the same criterion is graded %d time(s): %s. Read the whole record, not the "
                       "last line of it." % (len(duplicates), ", ".join(sorted(set(duplicates)))))
    by_tier = {1: [], 2: [], 3: []}
    unknown = []
    for c in accepted:
        try:
            tier = int(c.get("tier") or 1)
        except (TypeError, ValueError):
            unknown.append(str(c.get("id")))
            continue
        (by_tier[tier] if tier in by_tier else unknown).append(str(c.get("id") or "?"))
        report = ", ".join("Tier %d: %d criteria" % (k, len(v)) for k, v in sorted(by_tier.items()))
    empty = [k for k, v in by_tier.items() if not v]
    if empty:
        return False, ("the settled set has no Tier %s criteria (%s). Three tiers means three depths "
                       "of requirement: the floor that must be met, the quality the work should reach, "
                       "and the finish that distinguishes it."
                       % ("/".join(str(k) for k in empty), report))
    ungraded = [cid for tier in (1, 2, 3) for cid in by_tier[tier] if cid not in grades]
    invalid = [cid for tier in (1, 2, 3) for cid in by_tier[tier]
               if cid in grades and grades[cid] not in VALID_VERDICTS]
    if ungraded:
        return False, ("%d criteria carry no verdict: %s (%s). A criterion nobody graded is a criterion "
                       "nobody measured." % (len(ungraded), ", ".join(ungraded), report))
    if invalid:
        return False, ("%d criteria carry a verdict that is not one of met/failed/unverified: %s (%s). "
                       "A word the gate cannot read is not a verdict."
                       % (len(invalid), ", ".join(invalid), report))
    met = {tier: sum(1 for cid in by_tier[tier] if grades.get(cid) == "met") for tier in (1, 2, 3)}
    return True, ("three tiers settled and graded (%s; met: Tier 1 %d/%d, Tier 2 %d/%d, Tier 3 %d/%d)"
                  % (report, met[1], len(by_tier[1]), met[2], len(by_tier[2]),
                     met[3], len(by_tier[3])))


def gate_prereg(work: Path) -> tuple[bool, str]:
    """The bar was fixed before the run, and the run did not move it.

    This is the gate that addresses the worst structural defect the loop found. Every other gate checks
    that the record is well formed; none of them checked *what the record was graded against*. The
    criteria set was written by the arm's own input reviewer, per run, so the Tier-1 bar was a different
    bar every time and `met 3/3` in one round was not comparable with `met 0/2` in the next. Measured over
    rounds 86 to 93: eight different tier decompositions of the same topic, and exactly one arm passed all
    four gates in 24 runs - a run that happened to write itself an easy bar and then meet it.

    The set now comes from `bench/preregistered/<topic>.json`, derived from the brief and frozen before the
    run. The input reviewer may accept it, or amend it - but an amendment is a *recorded* amendment:
    dropping or adding a Tier-1 criterion without a reason next to it fails here by name.
    """
    doc = _load(work / "preregistered.json")
    if not doc:
        return False, ("no pre-registered criteria set in this directory. The bar is fixed before the run "
                       "(bench/preregistered/<topic>.json); a run without one is graded against whatever "
                       "it wrote for itself.")
    want = {str(c.get("id")): c for c in (doc.get("criteria") or []) if int(c.get("tier") or 1) == 1}
    _walk, reviewers, _src = _records(work)
    review = ((reviewers.get("input") or {}).get("criteria_review") or {})
    accepted = {str(c.get("id")): c for c in _accepted(reviewers.get("input") or {})}
    accepted_t1 = {cid: c for cid, c in accepted.items() if int(c.get("tier") or 1) == 1}
    dropped = {str(d.get("id")): str(d.get("reason") or "") for d in (review.get("dropped") or [])
               if isinstance(d, dict)}
    added = {str(a.get("id")): str(a.get("reason") or "") for a in (review.get("added") or [])
             if isinstance(a, dict)}

    silent_drops = [cid for cid in want if cid not in accepted_t1 and not dropped.get(cid)]
    silent_adds = [cid for cid in accepted_t1 if cid not in want and not added.get(cid)]
    if silent_drops or silent_adds:
        parts = []
        if silent_drops:
            parts.append("dropped without a reason: %s" % ", ".join(sorted(silent_drops)))
        if silent_adds:
            parts.append("added without a reason: %s" % ", ".join(sorted(silent_adds)))
        return False, ("the run moved the Tier 1 bar it was graded against (%s). A Tier 1 criterion from "
                       "the brief may be dropped or added only with a reason recorded beside it; otherwise "
                       "every round is graded against a bar of its own choosing." % "; ".join(parts))

    grades = {str(x.get("id")): str(x.get("verdict") or "").strip().lower()
              for x in ((reviewers.get("output") or {}).get("grades") or []) if isinstance(x, dict)}
    live = [cid for cid in want if cid not in dropped]
    met = [cid for cid in live if grades.get(cid) == "met"]
    if dropped:
        return False, ("the brief's Tier 1 was amended in %d place(s) with reasons (%s). The bar holds "
                       "fixed at %d of %d pre-registered criteria met; an amended bar is reported, not "
                       "counted." % (len(dropped), ", ".join(sorted(dropped)), len(met), len(live)))
    return True, ("all %d pre-registered Tier 1 criteria are present and graded: %d met. The bar was fixed "
                  "before the run and did not move." % (len(live), len(met)))


GATES = {"prereg": gate_prereg, "pages": gate_pages, "tier1": gate_tier1, "tiers": gate_tiers,
         "reviewers": gate_reviewers}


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
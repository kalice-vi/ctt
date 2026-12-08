"""CTT runtime task registry and checkpoint/event journal (SQLite, stdlib only).

Design
------
* SQLite (WAL) is the authoritative store. One connection per call; every
  operation is a single explicit transaction.
* The append-only ``events`` journal carries idempotency keys and is the source
  of truth for "what happened"; ``missions.state_json`` is the materialised
  projection with a monotonically increasing ``checkpoint_version``.
* ``missions/<id>/mission-state.json`` is a *derived* export for host tooling and
  agent inspection. It is written best-effort/atomically and may be deleted or
  corrupted at any time: it is rebuilt from the DB on the next read.
* Nothing here claims external verification. A tool result only ever records an
  *observed* payload; only an explicit verification checkpoint can set
  ``verification.result`` to ``pass``, and ``close_task('done')`` refuses
  without it.
* Secrets never reach the journal or the JSON export: sensitive argument keys
  are dropped, values known to be secret are scrubbed from sibling text, and
  large payloads are compacted.

Public API (parent owns ``__init__.py`` / wiring):

    Registry(root: Path)
    ensure(session_id, goal, intake_key, parent_session_id='', host_task_id='', force_new=False)
    resolve(session_id='', host_task_id='', mission_id='')
    checkpoint(mission_id, kind, payload, event_key='')
    get(mission_id)
    record_tool(session_id, host_task_id, tool_name, args, result, tool_call_id='')
    append_decision(mission_id, receipt)
    mark_step(mission_id, step, next_action='')
    close_task(mission_id, status, next_action='')
    adopt_state(mission_id, state)
    journal_count(mission_id) / journal(mission_id)
"""
from __future__ import annotations

import datetime as dt
import hashlib, importlib.util, sys, types
import json
import os
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
_POLICY_CACHE = {}


def _policy():
    """Routing and close policy read from the current bytes, not from import time.

    This module is cached by the host, so holding a module object captured at import
    would pin policy behaviour to whatever the file said when the process started.
    """
    path = Path(__file__).resolve().parent / "ctt_policy.py"
    source = path.read_bytes()
    for _ in range(6):
        time.sleep(0.02)
        again = path.read_bytes()
        if again == source:
            break
        source = again
    digest = hashlib.sha256(source).hexdigest()
    entry = _POLICY_CACHE.get(digest)
    if entry is not None:
        return entry
    module = types.ModuleType("ctt_runtime_policy")
    module.__file__ = str(path)
    module.__package__ = ""
    exec(compile(source, str(path), "exec"), module.__dict__)
    sys.modules["ctt_runtime_policy"] = module
    _POLICY_CACHE.clear()
    _POLICY_CACHE[digest] = module
    return module


__all__ = ["Registry", "STEPS", "EVENT_KINDS", "CLOSE_STATUSES"]

DB_NAME = "ctt-runtime.sqlite3"
STEP_NAMES = ["00-contract", "01-gate", "02-research", "03-strategy",
              "04-design", "05-execute", "06-verify", "07-close"]
STEPS = frozenset([f"references/{s}.md" for s in STEP_NAMES] + ["references/09-router.md", "stay", "close", "blocked"])

EVENT_KINDS = frozenset([
    "ensure", "state_update", "tool_intent", "tool_observed", "tool_rollback",
    "decision", "verification", "step", "close", "adopt_state", "note", "context_selection", "intake_features", "workflow_route", "pyramid_enable", "workflow_choice", "workflow_page_read",
    "workflow_advance", "workflow_reflection", "workflow_candidate", "workflow_review",
    "workflow_progress_review", "workflow_output_review",
    "workflow_ranking", "workflow_inspection", "workflow_composition",
    "delegate_reader", "workflow_revision_adopt",
])
REVIEW_ACTIONS = ('keep', 'improve', 'create_child', 'core_proposal')


def review_content_hash(mission_id, payload):
    """Canonical main-review content identity; never a model receipt."""
    import hashlib
    import json
    canonical = {
        'mission_id': str(mission_id),
        'action': payload.get('action'),
        'rationale': payload.get('rationale'),
        'findings': payload.get('findings'),
        'source_tool_call_ids': payload.get('source_tool_call_ids'),
        'verification_fingerprint': payload.get('verification_fingerprint'),
        'workflow_id': payload.get('workflow_id'),
        'revision': payload.get('revision'),
        'intake_revision': payload.get('intake_revision'),
        'workflow_completion_fingerprint': payload.get('workflow_completion_fingerprint'),
    }
    return hashlib.sha256(json.dumps(canonical, sort_keys=True, separators=(',', ':'),
        ensure_ascii=False).encode()).hexdigest()
CLOSE_STATUSES = frozenset(["done", "partial", "blocked"])
ACTIVE_STATUSES = ("active", "verifying")

# Fields a state_update checkpoint may merge. Identity (mission_id, goal,
# session_id), status, route and tracking are never writable this way.
STATE_UPDATE_FIELDS = ("plan", "verification", "constraints", "boundaries",
                       "assumptions", "next_action", "evidence", "progress")
# Plan-shaped record keys a caller may send at the top level of a state_update: these are
# records the plan stores as they are, so folding them cannot change what the plan means.
PLAN_SHAPED_FIELDS = ("criteria", "reviews", "review_loops", "tier3", "unknowns")
# Plan-shaped keys the plan validates the shape of. A caller that sends `frame` as the object it
# thinks in - deliverables, constraints - is not merged and not silently dropped either: the plan
# names it under ignored_top_level. Before this, that one mismatch rejected the whole payload, so
# five criteria and a finished reviewer loop were journalled and never projected, and a fully
# reviewed run reported `criteria: 0`.
PLAN_SHAPED_VALIDATED = ("frame", "core", "relations")


def _beacon(message, root=None):
    """Env-gated runtime beacon: proves which module a live process actually imported.

    The walk report read criteria 0 for a run whose journal held them, while the same payload
    replayed through the module on disk merged them. Nothing on disk could say which process
    handled the call or which copy of this module it imported, so the module says so itself.

    The environment is not a channel this can rely on: a plugin loaded by `hermes -p <profile>
    chat` does not inherit the launcher's environment, which is why the catalogue had to move to
    a marker file too. So the path is read from CTT_BEACON when the environment does reach us,
    and otherwise from `beacon` beside the journal - root here is the plugin data root that also
    holds the sqlite journal, a file the launcher can write and a child cannot lose. Unset and
    absent, this costs one stat per state_update and writes nothing.
    """
    path = os.environ.get("CTT_BEACON")
    if not path and root is not None:
        marker = Path(root) / "beacon"
        try:
            path = marker.read_text(encoding="utf-8").strip() if marker.is_file() else ""
        except OSError:
            path = ""
    if not path:
        return
    try:
        # not _now(): that helper is defined later in the module, and a beacon that crashes the
        # import it is meant to observe reports nothing at all
        stamp = dt.datetime.now().isoformat(timespec="seconds")
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("%s %s %s\n" % (stamp, os.path.abspath(__file__), message))
    except OSError:
        pass



def _fold_plan_shaped(payload):
    """Move top-level plan-shaped keys under `plan`, leaving explicit nesting alone."""
    if not isinstance(payload, dict):
        return payload
    moved = {k: payload[k] for k in PLAN_SHAPED_FIELDS if k in payload}
    ignored = {}
    frame = payload.get("frame")
    frame_usable = (isinstance(frame, list) and bool(frame) and
                    all(isinstance(v, str) and v.strip() for v in frame))
    for key in PLAN_SHAPED_VALIDATED:
        if key not in payload:
            continue
        value = payload[key]
        if key == "frame":
            usable = frame_usable
        elif key == "core":
            # a semantic core is only meaningful beside the frame it names the whole of
            usable = (isinstance(value, str) and bool(value.strip()) and frame_usable)
        else:
            # a relation names two frame endpoints, so without a usable frame there is
            # nothing for it to relate and the plan would refuse it on arrival
            usable = isinstance(value, list) and frame_usable
        if usable:
            moved[key] = value
        else:
            ignored[key] = "not in the shape the plan accepts"
    if not moved:
        return payload
    folded = dict(payload)
    plan = folded.get("plan")
    plan = dict(plan) if isinstance(plan, dict) else {}
    for key, value in moved.items():
        plan.setdefault(key, value)
    for key in list(moved) + list(ignored):
        folded.pop(key, None)
    if ignored:
        plan.setdefault("ignored_top_level", ignored)
    folded["plan"] = plan
    return folded


_beacon("import fold=%s validated=%s" % ("_fold_plan_shaped" in globals(),
                                        _fold_plan_shaped({"criteria": []})["plan"]["criteria"] == []))

# Fields adopt_state may import from a legacy/exported JSON blob. Deliberately
# narrower: no status, no verification result, no tracking counts.
ADOPT_FIELDS = ("evidence", "progress", "plan", "next_action", "constraints",
                "boundaries", "assumptions")
# Verification sub-keys adopt_state may import (never `result`).
ADOPT_VERIFICATION_KEYS = ("checks", "gaps")

MAX_STR = 1200
# How deep _scrub walks before it gives up and writes a marker. It has to clear the nesting a
# legitimate checkpoint arrives in - args.calls[0].arguments.payload.plan.criteria[n].statement
# is depth nine - or a plan arrives as a list of empty dicts and the merge records nothing.
# At eight, three measured missions stored `criteria: 0` while carrying four to six graded
# criteria. Secret discovery walks its own unbounded path, so this ceiling is not the redaction
# boundary; do not lower it back without re-checking that plans still survive.
MAX_SCRUB_DEPTH = 32
MAX_LIST = 200

def _live_origins(state):
    """Call ids that the handle registry still says are running.

    `background_operations` is the only authority on live work: a deferred call registers
    its handle with the originating call id as the value. Everything else in
    `unfinished_actions` is an intent whose observation was lost to a restart, a
    compaction boundary or a stop, so the process that would resolve it is gone.
    """
    live = set()
    for origins in (state.get("background_operations") or {}).values():
        for origin in (origins if isinstance(origins, list) else [origins]):
            live.add(str(origin))
    return live


def _input_criteria_review(state):
    """The input reviewer's verdict on the plan's criteria, when one is recorded.

    A plan's criteria are written by the arm that will be judged by them, so on their own they are
    an exam the candidate set. The reviewer that reads the plan before the work is built is the
    only actor placed to notice that the criteria are weaker than the task, and the only one who
    may amend them - added, changed, or dropped. This reads that verdict back; it does not require
    a shape the reviewer cannot produce, it looks for the one the input loop carries.

    Returns the record, or None when no input review has ruled on the criteria.
    """
    loops = ((state.get('plan') or {}).get('review_loops') or {}).get('input')
    loops = loops if isinstance(loops, dict) else {}
    for loop in reversed(loops.get('loops') or []):
        if not isinstance(loop, dict):
            continue
        review = loop.get('criteria_review')
        if isinstance(review, dict) and review:
            return review
    # A single review recorded directly rather than as a list of loops is the same fact.
    review = loops.get('criteria_review')
    return review if isinstance(review, dict) and review else None


def _approved_criteria(state):
    """Ids the input reviewer approved, or None when it has not ruled.

    None and an empty set mean different things and must not be conflated: None is 'nobody has
    reviewed the exam', which is what the close gate refuses; {} would be 'the reviewer approved
    nothing', which is a verdict, not an absence.
    """
    review = _input_criteria_review(state)
    if review is None:
        return None
    rows = review.get('criteria')
    if not isinstance(rows, list):
        return None
    return {str(r.get('id')).strip() for r in rows
            if isinstance(r, dict) and str(r.get('id') or '').strip()}


def _unruled_exam(state):
    """Criteria a workflow proposes while the input review that should rule on them has not.

    Returns the ids, or an empty set when nothing is owed. Three ways that is empty, and they are
    different facts: the workflow places no input review (no page could have ruled), nothing is
    committed (no exam to agree), or the reviewer has already ruled (its set governs instead).
    Only the fourth case - criteria proposed, an input review in the workflow, no ruling - is a
    shortfall, and it is the one that lets a run be graded against an exam it wrote itself.
    """
    steps = ((state.get("pyramid") or {}).get("selection") or {}).get("steps") or []
    criteria = (state.get("plan") or {}).get("criteria") or []
    if not criteria or "review-input" not in steps or _approved_criteria(state) is not None:
        return set()
    ids = {str(c.get('id')).strip() for c in criteria
           if isinstance(c, dict) and str(c.get('id') or '').strip()}
    return ids or {'<unnamed>'}


def _ungraded_commitments(state):
    """Committed criteria the output reviewer has not graded met.

    A plan that commits criteria has already said how it wants to be judged, so the run may not
    decide the verdict itself. `verification.result` is written by the run under test;
    `pyramid.output_review` is written only by the reviewer slot. Keeping them apart is the point,
    and until this guard existed only the first one gated `done`, so a run could certify its own
    work by recording a passing verification - the arm that emitted an ungraded artifact had
    exactly that shape: 11/11 pages, `verification.result` still 'pending', no grade recorded.

    When the input reviewer has ruled on the criteria, its set is what must be met: it is the one
    the arm did not write alone. Otherwise the plan's own committed ids apply.

    Returns the ids still lacking a done-review, so the refusal can name them. A plan with no
    committed criteria returns nothing and is unaffected: no commitment, nothing to enforce.
    """
    approved = _approved_criteria(state)
    if approved is not None:
        committed = set(approved)
    else:
        criteria = (state.get('plan') or {}).get('criteria') or []
        committed = {str(c.get('id')).strip() for c in criteria
                     if isinstance(c, dict) and str(c.get('id') or '').strip()}
    if not committed:
        return set()
    graded = {}
    for row in ((state.get('pyramid') or {}).get('output_review') or {}).get('criteria') or []:
        if isinstance(row, dict) and str(row.get('criterion_id') or '').strip():
            graded[str(row['criterion_id']).strip()] = str(row.get('verdict') or '').strip()
    return {cid for cid in committed if graded.get(cid) != DONE_REVIEW}


def _unresolved_actions(state):
    """Pending call ids that still have a live handle, in their recorded order."""
    pending = state.get("unfinished_actions")
    if not isinstance(pending, list) or not pending:
        return []
    live = _live_origins(state)
    return [c for c in pending if str(c) in live]
MAX_JOURNAL_PAYLOAD = 16000

_SENSITIVE_KEY = re.compile(
    r"(pass(word|wd)?|secret|token|api[_-]?key|apikey|card(_?number)?|cvc|cvv|"
    r"ssn|authorization|auth[-_]?code|cookie|private[_-]?key)", re.I)
_SECRET_VALUE = re.compile(
    r"(sk-[A-Za-z0-9_\-]{12,}|AIza[0-9A-Za-z_\-]{20,}|ghp_[A-Za-z0-9]{20,}|"
    r"\b\d{13,19}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----)")
_OPAQUE_TOOL_ID = re.compile(r"(?:chatcmpl-tool-[0-9a-f]{16}|call_[0-9a-f]{12,64})\Z")
REDACTED = "[REDACTED]"

# Artifact freshness is a boundary, not a permission firewall. A tool result
# saying "pass" or a caller-supplied read_only flag is never treated as proof
# of a read-only action. Direct edits always count; execution tools are
# classified from their actual command/code text, and any shape that cannot be
# shown read-only is treated as potentially mutating.
_DIRECT_MUTATING_TOOLS = frozenset((
    "write_file", "patch", "computer_use", "process_manage", "browser_vault"))
_EXECUTION_TOOLS = frozenset(("terminal", "execute_code", "browser_exec"))
_EXEC_ARGS_KEYS = ("command", "cmd", "code", "script", "input", "expression", "text")
_WRITE_MARKER = re.compile(
    r"(?:\b(?:write_text|write_bytes|writelines|writeline|mkdir|makedirs|rmtree|"
    r"unlink|remove|rename|replace|chmod|chown|touch|tee|dd|truncate|mv|cp|rm|"
    r"sed\s+-i|git\s+(?:apply|commit|checkout|reset|clean|stash|add)|"
    r"npm\s+(?:install|i)|pip\s+(?:install|uninstall)|apt(?:-get)?\s+install|"
    r"shutil\.(?:copy|move|rmtree|copyfile)|"
    r"os\.(?:remove|unlink|rename|replace|mkdir|makedirs)|"
    r"Path\([^)]*\)\.write|open\s*\([^)]*['\"][wax+]['\"])|"
    r"\.write\s*\(|>\s*>?\s*[^&;|]|"
    r"fill_input\s*\(|fill_form\s*\(|click_at_xy\s*\(|click\s*\(|type_text\s*\(|"
    r"press_key\s*\(|upload_file\s*\(|evaluate_script\s*\(|js\s*\(|"
    r"goto_url\s*\(|new_tab\s*\(|navigate_page\s*\(|close_page\s*\(|"
    r"drag\s*\(|emulate\s*\(|resize_page\s*\()", re.I)
_RESULT_MUTATION = re.compile(
    r'"(?:bytes_written|written|wrote|modified|created|deleted|applied|patched|mode)"\s*:\s*(?:true|\d+|"|\{)',
    re.I)
_SHELL_CONTROL = re.compile(r"[;&|`$\r\n]|\$\(|>>?|<<")
_READ_ONLY_SHELL = re.compile(
    r"^\s*(?:cat|head|tail|ls|pwd|grep|rg|which|stat|wc|sha256sum|md5sum|diff|true|false)(?:\s|$)", re.I)
_READ_ONLY_BROWSER = re.compile(
    r"^\s*(?:page_info\s*\(\s*\)|capture_screenshot\s*\(\s*\)|wait_for_load\s*\(\s*\))\s*$", re.I)


def _bounded_python_inspection(text):
    """Only a complete expression with bounded pure built-ins, never a prefix."""
    import ast
    if len(text) > 4000:
        return False
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return False
    allowed = (ast.Module, ast.Expr, ast.Assert, ast.Call, ast.Name, ast.Load,
               ast.Constant, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare,
               ast.List, ast.Tuple, ast.Dict, ast.Set, ast.operator, ast.unaryop,
               ast.boolop, ast.cmpop)
    pure = {'print', 'len', 'sorted', 'str', 'int', 'float', 'sum', 'max', 'min', 'abs', 'round'}
    return bool(tree.body) and all(isinstance(node, allowed) and
        (not isinstance(node, ast.Name) or node.id in pure) and
        (not isinstance(node, ast.Call) or isinstance(node.func, ast.Name) and node.func.id in pure)
        for node in ast.walk(tree))


def _bounded_shell_inspection(text):
    import shlex
    if _SHELL_CONTROL.search(text):
        return False
    try:
        words = shlex.split(text)
    except ValueError:
        return False
    if not words:
        return False
    command = words[0]
    if command == 'date':
        return not _policy().terminal_promotes({'command':text})
    if command == 'git':
        # Repository config/attributes can execute diff, textconv or fsmonitor
        # helpers even without explicit flags. No static argv is authority over
        # that environment; ordinary Git remains usable with fresh checks.
        return False
    if re.fullmatch(r'python(?:3(?:\.\d+)?)?', command):
        if len(words) == 3 and words[1] == '-c':
            return _bounded_python_inspection(words[2])
        # Suites and scripts execute arbitrary project code and can mutate artifacts.
        return False
    if command in ('grep','rg') and any(value.startswith(('--pre','--exec')) for value in words[1:]):
        return False
    return bool(_READ_ONLY_SHELL.match(text))


def _current_task_bookkeeping(payload, state, bundle_root):
    """Recognize the exact bundled phase/close commands; never a caller flag."""
    if payload.get('tool_name') != 'terminal' or not state:
        return False
    import shlex
    args = payload.get('args') or {}
    command = args.get('command') if isinstance(args, dict) else None
    if not isinstance(command,str) or any(c in command for c in ';|&<>`$\r\n'):
        return False
    try:
        words = [word.strip('\"\'') for word in shlex.split(command, posix=False)]
    except ValueError:
        return False
    if len(words) < 4 or Path(words[0].replace(chr(92),'/')).name.lower() not in ('python','python3','python.exe','python3.exe'):
        return False
    root = Path(bundle_root).resolve()
    script = Path(words[1].replace(chr(92),'/'))
    if not script.is_absolute():
        return False
    if script.resolve() == root/'skills/ctt/scripts/task_cli.py':
        if words[2] == 'status':
            if len(words) != 5:
                return False
            return ((words[3] == '--mission-id' and words[4] == state['mission_id']) or
                    (words[3] == '--session' and bool(words[4]) and words[4] == state.get('session_id')))
        if len(words) != 7 or words[2] != 'close':
            return False
        flags = {words[3]:words[4], words[5]:words[6]}
        return set(flags)=={'--mission-id','--status'} and flags['--mission-id']==state['mission_id'] and flags['--status'] in CLOSE_STATUSES
    if script.resolve() != root/'skills/ctt/decisions/decision_call.py' or len(words[2:]) % 2:
        return False
    flags = {}
    for index in range(2,len(words),2):
        flag,value=words[index:index+2]
        if flag not in ('--state','--phase','--alias') or flag in flags:
            return False
        flags[flag]=value
    target=Path(flags.get('--state','').replace(chr(92),'/'))
    return (flags.get('--phase') in ('gate','research','strategy','design','execute','verify','close')
        and flags.get('--alias','gemini-decision-1')=='gemini-decision-1'
        and target.is_absolute() and target.resolve()==Path(state['state_path']).resolve())


def _execution_text(payload):
    """Actual command/code text of an observed execution action (no flags)."""
    args = payload.get("args")
    texts = []
    if isinstance(args, dict):
        for key in _EXEC_ARGS_KEYS:
            value = args.get(key)
            if isinstance(value, str):
                texts.append(value)
            elif isinstance(value, dict):
                texts.extend(str(item) for item in value.values() if isinstance(item, str))
    elif isinstance(args, str):
        texts.append(args)
    return [text for text in texts if text.strip()]


def tool_observation_may_mutate(payload, state=None, bundle_root=None):
    """Whether an observed tool action may have changed the tested artifact.

    Conservative by design: a zero exit code, a passing verdict and any caller
    assertion (e.g. ``read_only=True``) do not grant an exemption. Unknown or
    ambiguous execution shapes invalidate freshness; a later observation of
    that same action can still certify the newly current artifact.
    """
    payload = payload if isinstance(payload, dict) else {}
    if isinstance(payload.get('observation_may_mutate'), bool):
        return payload['observation_may_mutate']
    tool = str(payload.get("tool_name") or "tool")
    if tool in _DIRECT_MUTATING_TOOLS:
        return True
    if tool not in _EXECUTION_TOOLS:
        return False
    if bundle_root is not None and _current_task_bookkeeping(payload,state,bundle_root):
        # Status is inspection-only evidence, not the narrow phase/close
        # no-mutation permission; identifying it must not widen exemptions.
        import shlex
        command = (payload.get('args') or {}).get('command', '')
        words = [word.strip('"\'') for word in shlex.split(command, posix=False)]
        if len(words) > 2 and words[2] == 'status':
            return True
        return False
    texts = _execution_text(payload)
    summary = payload.get("summary")
    if isinstance(summary, str) and _RESULT_MUTATION.search(summary):
        return True
    if any(_WRITE_MARKER.search(text) for text in texts):
        return True
    if not texts:
        # Known check bookkeeping only: no command/code was ever supplied and
        # an explicit verdict was observed, so no action text exists that could
        # have changed the artifact. This is not a blanket success exemption:
        # a command/code shape with a passing verdict is still classified above,
        # and a no-command shape without an explicit verdict stays uncertain.
        summary = payload.get("summary")
        if isinstance(summary, str) and re.search(r'"verdict"\s*:\s*"pass"', summary):
            return False
        return True
    if tool == "terminal":
        return any(not _bounded_shell_inspection(text) for text in texts)
    if tool == "execute_code":
        return any(not _bounded_python_inspection(text) for text in texts)
    return any(not _READ_ONLY_BROWSER.fullmatch(text) for text in texts)


def _operation_facts(tool_name, args, result):
    """Derive background lifecycle facts; launch acknowledgement is not exit."""
    args = args if isinstance(args, dict) else {}
    for _ in range(4):
        if not isinstance(result, str):
            break
        try:
            result = json.loads(result)
        except (ValueError, TypeError):
            return {}
    if not isinstance(result, dict):
        return {}
    handle = result.get('session_id') or result.get('process_id') or args.get('session_id')
    if not isinstance(handle, str) or not handle or len(handle) > 200:
        handle = ''
    started = result.get('output') == 'Background process started'
    running = result.get('status') in ('running','started') or result.get('process_running') is True
    expected_handle = args.get('session_id')
    completion_bound = (tool_name == 'process_manage' and args.get('action') in ('poll','wait','kill')
                        and isinstance(expected_handle, str) and bool(expected_handle)
                        and (not result.get('session_id') or result['session_id'] == expected_handle))
    exited = (completion_bound and result.get('status') in ('exited','already_exited')
              and type(result.get('exit_code')) is int)
    return {'deferred': bool((started or running) and
                            (tool_name != 'process_manage' or args.get('action') in ('write','submit'))),
            'handle': handle if started or running else '',
            'completed_handle': expected_handle if exited else '',
            'running': bool(started or running)}



def catalog_source(data_root=None):
    """Which catalogue to read for THIS root: env switch, then that root's marker, then JSON.

    CTT_CATALOG is the documented switch, but a plugin only sees it when it inherits the
    launcher's environment, and a `hermes -p <profile> chat` child does not. The marker file
    gives the same switch a path a child process cannot lose. The env stays authoritative so
    rolling back remains a variable for anyone who can set one.

    The marker is read from the given root ONLY. An earlier version fell back to
    $HERMES_HOME/plugin-data/ctt when the given root had no marker, which let one root's
    configuration decide another's behaviour: a temporary test bundle loaded a catalogue from
    the real install, and the failure surfaced as a missing *_md.py file inside an unrelated
    test rather than as "this root has no catalogue chosen".

    Returns 'json' or 'markdown', or None when this root states no preference - the caller
    decides what its own default is, and None is distinguishable from a chosen value.
    """
    env = (os.environ.get('CTT_CATALOG') or '').strip().lower()
    if env in ('json', 'markdown'):
        return env
    if data_root is None:
        return None
    try:
        marker = Path(data_root) / 'catalog'
        if marker.is_file():
            value = marker.read_text(encoding='utf-8').strip().lower()
            if value in ('json', 'markdown'):
                return value
    except OSError:
        return None
    return None


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _json_fragments(text):
    """Find complete JSON containers in mixed logs with bounded decoding."""
    if len(text) > 1024 * 1024 or text.count('\n') > 4096:
        return [], False
    decoder = json.JSONDecoder()
    fragments, cursor, attempts = [], 0, 0
    while cursor < len(text):
        match = re.search(r'[\[{]', text[cursor:])
        if match is None:
            break
        start = cursor + match.start()
        attempts += 1
        if attempts > 4096:
            return fragments, False
        try:
            value, end = decoder.raw_decode(text, start)
        except (ValueError, TypeError, RecursionError):
            cursor = start + 1
            continue
        if isinstance(value, (dict, list)):
            fragments.append((start, end, value))
        cursor = end
    return fragments, True


def _scrub(value, known_secrets, *, depth=0):
    """Recursively drop sensitive keys and scrub known secret values."""
    # A plan-shaped checkpoint nests legitimately: the payload arrives as
    # args.calls[0].arguments.payload.plan.criteria[n].statement, which is depth nine before
    # its own content is even reached. A ceiling of eight replaced every field of every
    # criterion with the marker below, so the plan that arrived was structurally a list of
    # empty dicts - the merge saw no criteria, and a run that had written four graded
    # criteria reported `criteria: 0` and could not be reviewed against them. Secret discovery
    # runs its own unbounded walk (_discover_secrets) and does not depend on this ceiling, so
    # raising it here does not weaken redaction; a sensitive key is still replaced wherever it
    # sits, it is only deep ordinary text that now survives.
    if depth > MAX_SCRUB_DEPTH:
        return "[truncated:depth]"
    if isinstance(value, dict):
        out = {}
        for key, val in value.items():
            name = str(key)
            if _SENSITIVE_KEY.search(name):
                if isinstance(val, str) and val.strip():
                    known_secrets.add(val.strip())
                out[name] = REDACTED
                continue
            # These typed fields carry host-owned provenance. Exempt only
            # canonical IDs; a matching secret elsewhere in the payload wins.
            if name in ('tool_call_id', 'source_tool_call_id',
                        'invalidated_by_tool_call_id') and isinstance(val, str):
                out[name] = _scrub_provenance_id(val, known_secrets, depth=depth + 1)
                continue
            if name == 'source_tool_call_ids' and isinstance(val, (list, tuple)):
                out[name] = [(_scrub_provenance_id(item, known_secrets, depth=depth + 1)
                              if isinstance(item, str) else _scrub(item, known_secrets, depth=depth + 1))
                             for item in val[:MAX_LIST]]
                continue
            out[name] = _scrub(val, known_secrets, depth=depth + 1)
        return out
    if isinstance(value, (list, tuple)):
        return [_scrub(v, known_secrets, depth=depth + 1) for v in value[:MAX_LIST]]
    if isinstance(value, str):
        fragments, complete = _json_fragments(value)
        if not complete:
            return '[REDACTED: structured-text scan budget exceeded]'
        text, cursor = '', 0
        for start, end, parsed in fragments:
            safe = _scrub(parsed, known_secrets, depth=depth + 1)
            text += value[cursor:start]
            text += value[start:end] if safe == parsed else json.dumps(safe, ensure_ascii=False)
            cursor = end
        text += value[cursor:]
        text = _SECRET_VALUE.sub(REDACTED, text)
        for secret in known_secrets:
            if len(secret) >= 4 and secret in text:
                text = text.replace(secret, REDACTED)
        if len(text) > MAX_STR:
            text = f"{text[:MAX_STR]} ...[truncated {len(text) - MAX_STR} chars]"
        return text
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return _scrub(str(value), known_secrets, depth=depth + 1)

def _scrub_provenance_id(value, known_secrets, *, depth):
    # Same ceiling as _scrub, for the same reason: provenance ids ride inside the same nested
    # payload, and cutting them at depth eight replaced the tool_call_id the walk needs to
    # accept an advance with a marker string, so a correct id read as an id this mission never
    # observed.
    if depth > MAX_SCRUB_DEPTH:
        return '[truncated:depth]'
    if _OPAQUE_TOOL_ID.fullmatch(value):
        # A bare 16-digit suffix is a possible PAN, but only canonical host
        # IDs in these exact fields are exempt. Elsewhere it remains redacted.
        return REDACTED if any(s in value for s in known_secrets if len(s) >= 4) else value
    return _scrub(value, known_secrets, depth=depth)


def _discover_secrets(value, known):
    """Discover across complete containers before bounded display projection.

    Refuse persistence when the scan cannot finish; an omitted sensitive field
    must not leave its unidentified value safe in an earlier sibling string.
    """
    pending = [(value, False)]
    visited = scanned_chars = scanned_lines = 0
    while pending:
        item, sensitive = pending.pop()
        visited += 1
        if visited > 4096:
            raise ValueError('Privacy discovery object budget exceeded; observation not persisted')
        if isinstance(item, dict):
            if len(item) + len(pending) + visited > 4096:
                raise ValueError('Privacy discovery object budget exceeded; observation not persisted')
            pending.extend((val, sensitive or bool(_SENSITIVE_KEY.search(str(key))))
                           for key, val in item.items())
        elif isinstance(item, (list, tuple)):
            if len(item) + len(pending) + visited > 4096:
                raise ValueError('Privacy discovery object budget exceeded; observation not persisted')
            pending.extend((val, sensitive) for val in item)
        elif isinstance(item, str):
            scanned_chars += len(item)
            scanned_lines += item.count('\n')
            if scanned_chars > 1024 * 1024 or scanned_lines > 4096:
                raise ValueError('Privacy discovery text budget exceeded; observation not persisted')
            if sensitive and item.strip():
                known.add(item.strip())
            fragments, complete = _json_fragments(item)
            if not complete:
                raise ValueError('Privacy discovery structured text budget exceeded; observation not persisted')
            pending.extend((parsed, sensitive) for start, end, parsed in fragments)


def redact(value, known=None):
    """Privacy filter for anything written to the journal or the JSON export."""
    known = set() if known is None else known
    # Discovery is complete and independent of display list/depth limits.
    # Exhaustion refuses persistence instead of retaining uncertain sibling text.
    _discover_secrets(value, known)
    return _scrub(value, known)


def _canonical_decision_rows(rows):
    """Mirror of decision_call.canonical_decision_rows: receipts are the source."""
    selected = {}
    for row in rows or []:
        if not isinstance(row, dict) or not row.get("request_id"):
            continue
        if not isinstance(row.get("inference_succeeded"), bool):
            continue
        if not isinstance(row.get("decision_valid"), bool):
            continue
        key = row["request_id"]
        rank = (row.get("status") in ("succeeded", "failed"), len(row))
        previous = selected.get(key)
        if previous is None or rank > (previous.get("status") in ("succeeded", "failed"), len(previous)):
            selected[key] = row
    return list(selected.values())


def tracking_summary(decisions):
    rows = _canonical_decision_rows(decisions)
    return {
        "decision_requests": len(rows),
        "decision_calls": sum(bool(d.get("inference_succeeded")) for d in rows),
        "decision_successes": sum(bool(d.get("decision_valid")) for d in rows),
        "decision_failures": sum(d.get("status") == "failed" for d in rows),
        "gemini-decision-1_calls": sum(
            bool(d.get("inference_succeeded")) and d.get("actual_model") == "gemini-decision-1"
            for d in rows),
    }


class _Retry(Exception):
    """Raised inside a transaction to request a bounded retry."""


def verification_fingerprint(state):
    """Bind final decisions and activation to one authoritative check set."""
    verification = state.get('verification') or {}
    value = {key: verification.get(key) for key in ('result', 'checks', 'gaps')}
    return __import__('hashlib').sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), default=str).encode()).hexdigest()


def workflow_completion_fingerprint(state):
    """Neutral digest binding fit to the exact completed selected procedure."""
    flow = state.get('pyramid') or {}
    selection = flow.get('selection') or {}
    value = {'selection': {key: selection.get(key) for key in ('workflow_id', 'revision', 'content_hash', 'first_page', 'tier')},
             'current_page': flow.get('current_page'), 'completed_pages': flow.get('completed_pages') or []}
    return __import__('hashlib').sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), default=str).encode()).hexdigest()


class Registry:
    """Mission registry rooted at ``<profile>/plugin-data/ctt``."""

    def __init__(self, root, bundle_root=None):
        self.bundle_root = Path(bundle_root or Path(__file__).resolve().parent).resolve()
        self._bound_catalog_root = None
        self._workflow_catalog = None
        self.root = Path(root)
        self.db_path = self.root / DB_NAME
        self.missions_dir = self.root / "missions"
        self.root.mkdir(parents=True, exist_ok=True)
        self.missions_dir.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def bind_catalog_root(self, bundle_root):
        """Bind this registry instance to its actual host bundle, never task input."""
        root = Path(bundle_root).resolve()
        if self._bound_catalog_root is not None and root != self._bound_catalog_root:
            raise ValueError('Registry catalogue root is already bound')
        if root != self.bundle_root:
            self._workflow_catalog = None
        self.bundle_root = root
        self._bound_catalog_root = root

    def _catalog(self):
        """Load the catalogue, and reload it when its source changes on disk.

        A long-lived process keeps the first module it imported for its whole life,
        so an upgraded bundle was served from stale code: the menu the model
        received was built by the previous version, carried that version's
        fingerprint, and every selection against the new code's menu was rejected
        as a mismatch. Keying the cache on the source signature makes an upgrade
        take effect without a restart.
        """
        # The catalog has two implementations behind one interface: the JSON one in
        # ctt_workflows.py and the markdown one in ctt_workflows_md.py. The runtime loads
        # its own copy (the service is not the only caller), so the choice has to be made
        # here too or the two would disagree on menu fingerprints - which is exactly how a
        # valid selection gets rejected as "not bound to the current menu".
        # The service resolves the source once and binds it here. Resolving independently in
        # both places let them disagree - one reading markdown while the other read json -
        # and the two menus then carried different revisions, so every selection was
        # refused as 'not bound to the current menu/revision'.
        bound = getattr(self, 'catalog_source_name', None)
        if (bound or catalog_source(getattr(self, 'data_root', None)) or 'json') == 'markdown':
            path = self.bundle_root / 'ctt_workflows_md.py'
            root = self.bundle_root / 'md-catalog'
        else:
            path = self.bundle_root / 'ctt_workflows.py'
            root = self.bundle_root
        try:
            stat = path.stat()
            signature = (str(path), stat.st_mtime_ns, stat.st_size)
        except OSError:
            signature = None
        if self._workflow_catalog is None or getattr(self, '_workflow_signature', None) != signature:
            spec = importlib.util.spec_from_file_location('ctt_registry_catalog_' + uuid.uuid4().hex, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self._workflow_module = module
            self._workflow_signature = signature
            if root == self.bundle_root:
                self._workflow_catalog = module.Catalog(self.bundle_root, lock_dir=self.root / 'workflow-locks')
            else:
                self._workflow_catalog = module.MarkdownCatalog(root)
        return self._workflow_catalog

    @staticmethod
    def _binding_view(payload):
        """Flatten the places a caller may put binding fields.

        `select` is called with a flat payload in the documented shape, but a
        model that only sees a menu with a `fingerprint` key reasonably writes
        `{"payload": {"fingerprint": ...}}` or `{"evidence": {"fingerprint": ...}}`.
        Recorded runs did exactly that and every selection was refused for a
        missing key, not a wrong value. Nothing is trusted by flattening: each
        field is still compared against the live catalogue.
        """
        view = dict(payload) if isinstance(payload, dict) else {}
        for key in ('payload', 'evidence', 'binding'):
            inner = view.get(key)
            if isinstance(inner, dict):
                for k, v in inner.items():
                    view.setdefault(k, v)
        for alias in ('menu_fingerprint', 'fingerprint'):
            if not view.get('catalog_menu_fingerprint') and view.get(alias):
                view['catalog_menu_fingerprint'] = view[alias]
        return view

    def _menu_fingerprints(self, menu):
        """Every fingerprint the server can derive for this exact menu.

        ``menu()`` fingerprints the choice list it returns. A caller may be handed
        those choices with the optional provenance keys trimmed, and the value it
        can echo is then the fingerprint of that trimmed form. Both are computed
        here from the live catalogue, so accepting either still proves the caller
        saw the current menu - it does not weaken the binding.
        """
        digest = getattr(self._workflow_module, 'digest', None)
        out = {menu.get('fingerprint')}
        if digest is not None:
            base = {'gate_id': menu.get('gate_id'), 'title': menu.get('title'),
                    'tier': menu.get('tier')}
            for choices in (menu.get('choices') or [],
                            [{k: v for k, v in c.items() if k not in ('summary_source', 'summary_hash')}
                             for c in menu.get('choices') or []]):
                try:
                    out.add(digest({**base, 'choices': choices}))
                except Exception:
                    pass
        return {x for x in out if isinstance(x, str) and x}

    # ------------------------------------------------------------------ plumbing
    def _connect(self):
        con = sqlite3.connect(str(self.db_path), timeout=30.0, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA busy_timeout=30000")
        con.execute("PRAGMA foreign_keys=ON")
        return con

    def _init_schema(self):
        con = self._connect()
        try:
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("PRAGMA synchronous=NORMAL")
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS missions (
                    mission_id        TEXT PRIMARY KEY,
                    session_id        TEXT NOT NULL,
                    parent_session_id TEXT NOT NULL DEFAULT '',
                    goal              TEXT NOT NULL,
                    status            TEXT NOT NULL,
                    route             TEXT NOT NULL,
                    state_json        TEXT NOT NULL,
                    version           INTEGER NOT NULL DEFAULT 1,
                    created_at        TEXT NOT NULL,
                    updated_at        TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS missions_session ON missions(session_id, status);
                CREATE TABLE IF NOT EXISTS events (
                    seq          INTEGER PRIMARY KEY AUTOINCREMENT,
                    mission_id   TEXT NOT NULL,
                    event_key    TEXT NOT NULL,
                    kind         TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at   TEXT NOT NULL,
                    UNIQUE(mission_id, event_key)
                );
                CREATE INDEX IF NOT EXISTS events_mission ON events(mission_id, seq);
                CREATE TABLE IF NOT EXISTS intake_keys (
                    session_id  TEXT NOT NULL,
                    intake_key  TEXT NOT NULL,
                    mission_id  TEXT NOT NULL,
                    created_at  TEXT NOT NULL,
                    PRIMARY KEY(session_id, intake_key)
                );
                CREATE TABLE IF NOT EXISTS aliases (
                    alias_type  TEXT NOT NULL,
                    alias_value TEXT NOT NULL,
                    mission_id  TEXT NOT NULL,
                    created_at  TEXT NOT NULL,
                    PRIMARY KEY(alias_type, alias_value)
                );
                """
            )
        finally:
            con.close()

    @contextmanager
    def _transaction(self):
        con=self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            yield con
            con.execute("COMMIT")
        except BaseException:
            try: con.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally: con.close()

    def _run_transaction(self, body, attempts=8):
        for attempt in range(attempts):
            try:
                with self._transaction() as con: return body(con)
            except (_Retry, sqlite3.OperationalError) as error:
                if not isinstance(error,_Retry) and not any(x in str(error).lower() for x in ('locked','busy')): raise
                if attempt==attempts-1: raise
                time.sleep(min(.02*2**attempt,.5))

    # -------------------------------------------------------------- projections
    def _projection(self, con, mission_id):
        row = con.execute("SELECT state_json FROM missions WHERE mission_id=?",
                          (mission_id,)).fetchone()
        if row is None:
            return None
        try:
            state = json.loads(row["state_json"])
        except json.JSONDecodeError:  # pragma: no cover - defensive
            return None
        return state if isinstance(state, dict) else None

    def _write_projection(self, state):
        """Best-effort atomic mirror; the DB remains authoritative."""
        if not isinstance(state, dict) or not state.get("mission_id"):
            return
        path = Path(state["state_path"]) if state.get("state_path") else (
            self.missions_dir / state["mission_id"] / "mission-state.json")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            text = json.dumps(state, ensure_ascii=False, indent=2, default=str)
            if path.is_file() and path.read_bytes() == text.encode("utf-8"):
                return
            tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, path)
        except OSError:
            pass

    @staticmethod
    def _event_exists(con, mission_id, event_key):
        return con.execute("SELECT 1 FROM events WHERE mission_id=? AND event_key=?",
                           (mission_id, event_key)).fetchone() is not None

    def _append_event(self, con, mission_id, kind, payload, event_key):
        con.execute(
            "INSERT INTO events(mission_id,event_key,kind,payload_json,created_at) "
            "VALUES(?,?,?,?,?)",
            (mission_id, event_key, kind, json.dumps(payload, ensure_ascii=False, default=str), _now()),
        )

    # ------------------------------------------------------------------- state mat
    @staticmethod
    def _merge_plan(previous, supplied):
        """Keep a bounded, runtime-owned trail of substantive plan revisions.

        Legacy steps-only plans remain valid. A relationship is meaningful only
        when both endpoints refer to named frame parts; revision metadata is
        never imported from callers or a legacy export.
        """
        if not isinstance(supplied, dict):
            raise ValueError('plan must be an object')
        old = previous if isinstance(previous, dict) else {}
        prior = {k: v for k, v in old.items() if k not in ('revision', 'history')}
        clean = {k: v for k, v in supplied.items()
                 if k not in ('revision', 'history')}
        for k, v in prior.items():
            if k not in clean:
                clean[k] = v
            elif isinstance(v, dict) and isinstance(clean[k], dict) and clean[k]:
                # A plan fact that lives one level down - review_loops.input, review_loops.output -
                # was being destroyed by a later checkpoint writing a sibling key. Supplying
                # {'review_loops': {'process': ...}} replaced the whole mapping and silently
                # dropped the two review loops the delivery page requires the plan to carry. The
                # loss is invisible: the run looks like it reviewed once because the record says
                # so. Non-empty mappings now merge; an explicit {} still clears, so replacing a
                # whole mapping stays possible when that is what is meant.
                clean[k] = {**v, **clean[k]}
        clean.setdefault('relations', [])
        for key in ('steps', 'hitl', 'criteria', 'frame', 'relations'):
            if key in clean and not isinstance(clean[key], list):
                raise ValueError(f'plan {key} must be a list')
        if 'core' in supplied and 'core' not in prior and not clean.get('frame'):
            raise ValueError('plan frame must name the whole outcome before a new semantic core')
        if 'frame' in clean and any(not isinstance(v, str) or not v.strip()
                                    for v in clean['frame']):
            raise ValueError('plan frame must name its parts')
        if 'core' in clean and (not isinstance(clean['core'], str) or not clean['core'].strip()):
            raise ValueError('plan core must name the outcome')
        if 'relations' in clean:
            frame = clean.get('frame', [])
            if not isinstance(frame, list):
                raise ValueError('plan frame must be a list')
            kept, dropped = [], []
            for edge in clean['relations']:
                if (not isinstance(edge, dict) or
                    any(not isinstance(edge.get(k), str) or not edge[k].strip()
                        for k in ('from', 'to', 'type', 'contract', 'check')) or
                    edge['from'] not in frame or edge['to'] not in frame):
                    dropped.append(edge)
                    continue
                kept.append(edge)
            clean['relations'] = kept
            if dropped:
                # An edge that does not name two frame parts is not a relation, so it is not
                # applied - but one bad edge is not a reason to lose the plan around it. Raising
                # here refused the whole payload, so four criteria and a finished reviewer loop
                # were journalled and never projected while the run reported `criteria: 0`.
                # The edges that do not fit are named where a caller can see them.
                ignored = dict(clean.get('ignored_top_level') or {})
                ignored['relations'] = (
                    'dropped %d edge(s) needing named frame endpoints, type, contract and check'
                    % len(dropped))
                clean['ignored_top_level'] = ignored
        if not old.get('revision') and not clean:
            return dict(old)
        if clean == {**prior, 'relations': prior.get('relations', [])}:
            return dict(old)
        revision = old.get('revision', 0)
        if type(revision) is not int or revision < 0:
            raise ValueError('plan revision must be a nonnegative integer')
        number = revision + 1
        history = list(old.get('history', []))
        if revision:
            history.append({'revision': number - 1, **prior})
        return {**clean, 'revision': number, 'history': history[-6:]}

    @staticmethod
    def _new_state(mission_id, session_id, goal, parent_session_id, route, step):
        return {
            "mission_id": mission_id,
            "session_id": session_id,
            "parent_session_id": parent_session_id,
            "goal": goal,
            "status": "active",
            "route": route,
            "current_step_file": step,
            "evidence": [],
            "progress": [],
            "decisions": [],
            "verification": {"checks": [], "result": "pending", "gaps": []},
            "tracking": tracking_summary([]),
            "plan": {"steps": [], "hitl": [], "fallback": ""},
            "constraints": [],
            "boundaries": [],
            "assumptions": [],
            "privacy": "private",
            "workflow": {"decision_policy":"event_driven"},
            "unfinished_actions": [],
            "rolled_back_actions": [],
            "checkpoint_version": 1,
            "state_path": "",
            "next_action": "",
            "updated_at": _now(),
        }

    @staticmethod
    def _normalise(state):
        """Fill derived keys so callers always see the full agreed shape."""
        state.setdefault("evidence", [])
        state.setdefault("progress", [])
        state.setdefault("decisions", [])
        state.setdefault("constraints", [])
        state.setdefault("boundaries", [])
        state.setdefault("assumptions", [])
        state.setdefault("plan", {"steps": [], "hitl": [], "fallback": ""})
        state.setdefault("privacy", "private")
        state.setdefault("unfinished_actions", [])
        state.setdefault("rolled_back_actions", [])
        v = state.setdefault("verification", {"checks": [], "result": "pending", "gaps": []})
        if not isinstance(v, dict):
            v = state["verification"] = {"checks": [], "result": "pending", "gaps": []}
        v.setdefault("checks", [])
        v.setdefault("gaps", [])
        v.setdefault("result", "pending")
        state["tracking"] = tracking_summary(state.get("decisions", []))
        state.setdefault("checkpoint_version", 1)
        state.setdefault("next_action", "")
        return state

    def _load(self, con, mission_id):
        row = con.execute("SELECT * FROM missions WHERE mission_id=?", (mission_id,)).fetchone()
        if row is None:
            return None
        state = self._projection(con, mission_id)
        if state is None:
            return None
        state["state_path"] = str(self.missions_dir / mission_id / "mission-state.json")
        return self._normalise(state)

    def _finish(self, state):
        self._write_projection(state)
        return state

    # ------------------------------------------------------------ event applying
    def _apply_event(self, kind, payload, state):
        """Pure projection mutation for one journal event. May raise (rolls back)."""
        payload = payload if isinstance(payload, dict) else {}

        if kind in ('state_update', 'adopt_state'):
            merged = payload if kind == 'state_update' else payload.get('merged', {})
            updates = merged.get('verification', {}) if isinstance(merged, dict) else {}
            current = state.get('verification', {})
            if isinstance(updates, dict) and any(
                    key in updates and updates[key] != current.get(key)
                    for key in ('checks', 'gaps')):
                state.setdefault('verification', {})['result'] = 'pending'
                if state.get('status') == 'verifying':
                    state['status'] = 'active'
                reflection = state.get('pyramid', {}).get('reflection')
                if reflection:
                    reflection['current'] = False

        if kind == "state_update":
            payload = _fold_plan_shaped(payload)
            if "plan" in payload:
                _beacon("state_update plan criteria=%s ignored=%s" % (
                    len((payload["plan"].get("criteria") or [])),
                    sorted((payload["plan"].get("ignored_top_level") or {}))),
                    root=getattr(self, "root", None))
            for field in STATE_UPDATE_FIELDS:
                if field not in payload:
                    continue
                value = payload[field]
                if field in ("evidence", "progress"):
                    if isinstance(value, list):
                        existing = state.setdefault(field, [])
                        existing.extend(value[:MAX_LIST])
                        del existing[:-MAX_LIST * 4]
                elif field == "verification":
                    if isinstance(value, dict):
                        target = state.setdefault("verification", {})
                        target.update({k:v for k,v in value.items() if k in ("checks","gaps")})
                elif field == "next_action":
                    state["next_action"] = str(value)
                elif field == "plan":
                    if isinstance(value, dict):
                        state["plan"] = self._merge_plan(state.get('plan'), value)
                else:
                    if isinstance(value, list):
                        state[field] = value[:MAX_LIST]
            return state

        if kind == "tool_intent":
            call_id = str(payload.get("tool_call_id") or "")
            pending = state.setdefault("unfinished_actions", [])
            if call_id and call_id not in pending:
                pending.append(call_id)
            return state

        if kind == "tool_rollback":
            call_id = str(payload.get("tool_call_id") or "")
            pending = state.setdefault("unfinished_actions", [])
            rolled = state.setdefault("rolled_back_actions", [])
            if call_id in pending:
                pending.remove(call_id)
            if call_id and call_id not in rolled:
                rolled.append(call_id)
            running = state.get('background_operations', {})
            for handle, value in list(running.items()):
                origins = list(value) if isinstance(value,list) else [value]
                if call_id in origins:
                    origins.remove(call_id)
                if origins:
                    running[handle] = origins
                else:
                    running.pop(handle)
            return state

        if kind == "tool_observed":
            call_id = str(payload.get("tool_call_id") or "")
            pending = state.setdefault("unfinished_actions", [])
            operation = payload.get('operation_facts') or {}
            running = state.setdefault('background_operations', {})
            if operation.get('deferred'):
                if call_id and call_id not in pending:
                    pending.append(call_id)
                if call_id and operation.get('handle'):
                    previous = running.get(operation['handle'], [])
                    origins = list(previous) if isinstance(previous,list) else [previous]
                    if call_id not in origins:
                        origins.append(call_id)
                    running[operation['handle']] = origins
            elif call_id in pending:
                pending.remove(call_id)
            completed = operation.get('completed_handle')
            if completed and completed in running:
                origins = running.pop(completed)
                origins = origins if isinstance(origins,list) else [origins]
                for origin in origins:
                    if origin in pending:
                        pending.remove(origin)
            tool_name = str(payload.get("tool_name") or "tool")
            # A tested artifact can no longer be certified by old observations
            # after a direct edit. Keep checks for provenance, invalidate verdict.
            if tool_observation_may_mutate(payload,state,self.bundle_root) and state.get("verification", {}).get("result") == "pass":
                state["verification"]["result"] = "pending"
                state["verification"]["invalidated_by_tool_call_id"] = call_id
                if state.get("status") == "verifying":
                    state["status"] = "active"
                if state.get("pyramid", {}).get("reflection"):
                    state["pyramid"]["reflection"]["current"] = False
            entry = {
                "step": "05",
                "action": tool_name,
                "result": payload.get("outcome", "observed"),
                "note": str(payload.get("summary") or "")[:280],
                "tool_call_id": call_id,
                "at": _now(),
            }
            # Keep already-redacted args visible for traceability (e.g. file path),
            # compacted so a large payload cannot bloat the projection.
            args = payload.get("args")
            if args:
                text = json.dumps(args, ensure_ascii=False, default=str)
                entry["args"] = json.loads(text) if len(text) <= 600 else {"summary": text[:600]}
            state.setdefault("progress", []).append(entry)
            del state["progress"][:-400]
            handles = payload.get("source_handles")
            if handles:
                state.setdefault("evidence", []).append({
                    "step": "05",
                    "claim": f"observed result of {tool_name} (not externally verified)",
                    "source": handles,
                })
            return state

        if kind == "decision":
            receipt = payload.get("receipt") if isinstance(payload.get("receipt"), dict) else payload
            rid = str(receipt.get("request_id") or "")
            existing = state.setdefault("decisions", [])
            if rid and not any(isinstance(d, dict) and d.get("request_id") == rid for d in existing):
                receipt = dict(receipt)
                # A live Gate receipt already carries the exact intake revision
                # its inference evaluated (phase_packet -> decide). Preserve it:
                # arriving later must never make a stale Gate look current.
                # Only older synthetic receipts without the field use the
                # controlled legacy fallback.
                if receipt.get("step") == "gate" and "intake_revision" not in receipt and not receipt.get('native_decisions'):
                    receipt["intake_revision"] = state.get("workflow", {}).get("intake_revision", 0)
                existing.append(receipt)
                result = receipt.get('result') or {}
                if (receipt.get('step') == 'verify' and self._phase_receipt_usable(receipt)
                        and receipt.get('inference_succeeded') and receipt.get('decision_valid')
                        and receipt.get('verification_fingerprint') == verification_fingerprint(state)
                        and (result.get('decision') != 'pass' or result.get('needs_review'))):
                    state.setdefault('verification', {})['result'] = 'pending'
                    state['verification']['invalidated_by_decision_request_id'] = rid
                    if state.get('status') == 'verifying':
                        state['status'] = 'active'
                    if state.get('pyramid', {}).get('reflection'):
                        state['pyramid']['reflection']['current'] = False
            return state

        if kind == "intake_features":
            old=state.setdefault("workflow",{}).get("intake_features") or _policy().task_features(state["goal"])
            new=payload.get("features",{})
            state["workflow"]["intake_features"]=_policy().merge_features(old,new) if old else new
            fp=payload.get('fingerprint')
            if fp and fp!=state['workflow'].get('intake_fingerprint'):
                state['workflow']['intake_revision']=state['workflow'].get('intake_revision',0)+1
                state['workflow']['intake_fingerprint']=fp
                if state.get('verification',{}).get('result')=='pass':state['verification']['result']='pending';state['status']='active'
            return state

        if kind == "workflow_route":
            state.setdefault("workflow",{}).update(payload["workflow"])
            state["current_step_file"]="references/09-router.md"
            return state

        if kind == "delegate_reader":
            # Durable across processes: a spawned child's own plugin instance must be able to
            # read this. Without the projection branch the event was journalled and dropped, so
            # `pre` and `select` in the child saw an ordinary owner and re-ran selection.
            state["delegate_reader"] = {"reader": bool(payload.get("reader")),
                                        "parent_session_id": str(payload.get("parent_session_id") or "")}
            return state

        if kind == "pyramid_enable":
            state.setdefault("pyramid", {"required": True, "version": 1,
                "gate_id": "root", "selection": {}, "current_page": None,
                "read_page": None, "completed_pages": [], "reflection": {},
                "candidate": {}, "gate_history": []})
            return state

        if kind == 'workflow_composition':
            flow = state['pyramid']
            flow['task_plan'] = payload['plan']
            flow['selection'] = dict(payload['selection'])
            flow['current_page'] = payload['selection']['first_page']
            flow['completed_pages'] = []
            flow['read_page'] = None
            flow['reflection'] = {}
            flow['review'] = {}
            return state
        if kind == 'workflow_ranking':
            state['pyramid']['ranking'] = dict(payload)
            state['pyramid']['inspected'] = []
            return state
        if kind == 'workflow_inspection':
            state['pyramid'].setdefault('inspected', []).append(dict(payload))
            return state
        if kind == "workflow_revision_adopt":
            # A catalogue revision that adds or drops pages must not strand a mission that is
            # already walking the workflow. The selection hash is over the workflow's page ids,
            # so adding `workflow-audit` changed it and every frozen mission was refused with
            # 'Selected workflow content changed; selection is frozen' - on every page, forever,
            # with nothing the agent could do about it. Adoption is recorded with both hashes and
            # the exact page delta, so the scope change is auditable rather than silent.
            flow = state["pyramid"]
            selection = dict(flow.get("selection") or {})
            for key in ("content_hash", "revision", "catalog_menu_fingerprint", "menu_fingerprint"):
                if payload.get(key):
                    selection[key] = payload[key]
            if payload.get("steps"):
                selection["steps"] = list(payload["steps"])
            flow["selection"] = selection
            return state

        if kind == "workflow_choice":
            flow = state["pyramid"]
            flow["gate_history"].append(dict(payload))
            if payload.get("kind") == "gate":
                flow["gate_id"] = payload["choice_id"]
            else:
                flow["selection"] = dict(payload)
                flow["current_page"] = payload["first_page"]
            return state

        if kind == "workflow_page_read":
            flow = state["pyramid"]
            page_id = payload.get("page_id")
            # `page` used to stamp whatever string it was handed, so a skill reference such as
            # `references/01-gate.md` was accepted as a walk page and recorded as read. That
            # put a page in the record that no workflow row ever contained, and a walk that
            # reports reading it cannot be trusted to have covered its own pages.
            #
            # The walk's own page ids are the only ones that are read pages. This does not
            # refuse the call - authority belongs to the main model, and a refusal here would
            # halt authorized work - it declines to stamp the cursor.
            known = set()
            plan = flow.get("task_plan") or {}
            if isinstance(plan, dict):
                for step in (plan.get("steps") or ()):
                    if isinstance(step, dict) and step.get("page_id"):
                        known.add(step["page_id"])
            if known and page_id not in known:
                return state
            flow["read_page"] = page_id
            return state

        if kind == "workflow_advance":
            flow = state["pyramid"]
            flow["completed_pages"].append(dict(payload))
            flow["current_page"] = payload.get("next_page")
            flow["read_page"] = None
            if flow.get("reflection"):
                flow["reflection"]["current"] = False
            return state

        if kind == "workflow_reflection":
            state["pyramid"]["reflection"] = dict(payload, current=True)
            return state

        if kind == "workflow_review":
            # Main-owned authority supersedes the native fit for this task; the
            # original native decision receipt stays in the immutable journal.
            flow = state["pyramid"]
            flow["review"] = dict(payload, current=True)
            flow["reflection"] = dict(payload, current=True, authority="main_review")
            return state

        if kind == "workflow_progress_review":
            # Deliberately NOT flow['review'] and NOT flow['reflection']: those two are what
            # close and final fit read, so writing a mid-walk review there would let a
            # partial walk satisfy completion. It lands in its own bounded list, newest last,
            # and it says close_eligible: false about itself.
            flow = state["pyramid"]
            trail = flow.setdefault("progress_reviews", [])
            trail.append(dict(payload, current=True))
            del trail[:-10]
            return state

        if kind == "workflow_output_review":
            # The output reviewer's grade, and the only place the tier goal reads from.
            # It is a separate slot from flow['review'] on purpose: `review` is main's own
            # bounded review and is what close and fit read, so folding a reviewer's grade
            # into it would let two different authorities answer the same question. Newest
            # wins outright - a later review supersedes an earlier one rather than merging,
            # because merging grades is how a criterion that was graded fail stays counted.
            flow = state["pyramid"]
            flow["output_review"] = dict(payload, current=True)
            return state

        if kind == "workflow_candidate":
            state["pyramid"]["candidate"] = dict(payload)
            return state

        if kind == "context_selection":
            state.setdefault('context_selections',[]).append(payload)
            state['context_selections']=state['context_selections'][-20:]
            return state

        if kind == "verification":
            target = state.setdefault("verification", {})
            # Fit certifies one verification cycle, not any later recovered run.
            if payload.get("result") != "pass" or any(
                    key in payload and payload[key] != target.get(key)
                    for key in ("result", "checks", "gaps")):
                reflection = state.get("pyramid", {}).get("reflection")
                if reflection:
                    reflection["current"] = False
            if isinstance(payload.get("checks"), list):
                target["checks"] = payload["checks"][:MAX_LIST]
            if isinstance(payload.get("gaps"), list):
                target["gaps"] = payload["gaps"][:MAX_LIST]
            if isinstance(payload.get("result"), str):
                target["result"] = payload["result"]
            if payload.get("result") == "pass" and state.get("status") == "active":
                state["status"] = "verifying"
            return state

        if kind == "step":
            state["current_step_file"] = payload.get("step", state.get("current_step_file"))
            if payload.get("next_action"):
                state["next_action"] = str(payload["next_action"])
            return state

        if kind == "close":
            state["status"] = payload.get("status", state.get("status"))
            if "next_action" in payload:
                state["next_action"] = str(payload.get("next_action") or "")
            return state

        if kind == "adopt_state":
            merged = payload.get("merged") if isinstance(payload.get("merged"), dict) else {}
            for field in ADOPT_FIELDS:
                if field not in merged:
                    continue
                if field in ("evidence", "progress") and isinstance(merged[field], list):
                    state.setdefault(field, []).extend(merged[field][:MAX_LIST])
                elif field == "plan" and isinstance(merged[field], dict):
                    state["plan"] = self._merge_plan(state.get('plan'),
                        {**state.get('plan', {}), **merged[field]})
                elif field == "next_action":
                    state["next_action"] = str(merged[field])
                elif isinstance(merged[field], list):
                    state[field] = merged[field][:MAX_LIST]
            for key in ADOPT_VERIFICATION_KEYS:
                value = merged.get("verification", {}).get(key) if isinstance(merged.get("verification"), dict) else None
                if isinstance(value, list):
                    state.setdefault("verification", {})[key] = value[:MAX_LIST]
            return state

        # ensure / note: metadata only
        return state

    # ------------------------------------------------------------------- public
    def ensure(self, session_id, goal, intake_key, parent_session_id="",
               host_task_id="", force_new=False):
        session_id = (session_id or "").strip()
        goal = (goal or "").strip()
        intake_key = (intake_key or "").strip()
        if not session_id:
            raise ValueError("session_id is required")
        if not goal:
            raise ValueError("goal must be a non-empty string")
        if not intake_key:
            raise ValueError("intake_key is required")
        safe_goal = redact(goal)

        def work(con):
            # 1. Idempotency: same (session, intake_key) never creates new work.
            row = con.execute(
                "SELECT mission_id FROM intake_keys WHERE session_id=? AND intake_key=?",
                (session_id, intake_key)).fetchone()
            if row:
                return self._load(con, row["mission_id"]), True
            if not force_new:
                # 2. Host task alias is a scoped association, never an authorization boundary.
                host = json.dumps([session_id,host_task_id]) if host_task_id else ""
                if host:
                    alias = con.execute(
                        "SELECT mission_id FROM aliases WHERE alias_type='host_task' AND alias_value=?",
                        (host,)).fetchone()
                    if alias and (candidate := self._load(con, alias["mission_id"])) is not None and candidate["status"] in ACTIVE_STATUSES and candidate["session_id"]==session_id:
                        state = self._load(con, alias["mission_id"])
                        con.execute(
                            "INSERT OR IGNORE INTO intake_keys(session_id,intake_key,mission_id,created_at) "
                            "VALUES(?,?,?,?)", (session_id, intake_key, state["mission_id"], _now()))
                        return state, True
                # 3. Resume the session's active mission (parent decides NEW work).
                active = con.execute(
                    "SELECT mission_id FROM missions WHERE session_id=? AND status IN (?,?) "
                    "ORDER BY created_at DESC, rowid DESC LIMIT 1",
                    (session_id, *ACTIVE_STATUSES)).fetchone()
                if active:
                    mission_id = active["mission_id"]
                    con.execute("UPDATE missions SET route='CONTINUE', updated_at=? WHERE mission_id=?",
                                (_now(), mission_id))
                    con.execute(
                        "INSERT OR IGNORE INTO intake_keys(session_id,intake_key,mission_id,created_at) "
                        "VALUES(?,?,?,?)", (session_id, intake_key, mission_id, _now()))
                    key = f"ensure:{uuid.uuid4().hex}"
                    self._append_event(con, mission_id, "ensure", {
                        "intake_key": intake_key, "route": "CONTINUE",
                        "parent_session_id": parent_session_id or "", "session_id": session_id}, key)
                    state = self._load(con, mission_id)
                    state["route"] = "CONTINUE"
                    version = state["checkpoint_version"] + 1
                    state["checkpoint_version"] = version
                    self._persist(con, state)
                    return state, False

            # 4. Create a new isolated mission.
            mission_id = "m-" + uuid.uuid4().hex[:12]
            step = "references/01-gate.md"
            state = self._new_state(mission_id, session_id, safe_goal, parent_session_id, "NEW", step)
            state["state_path"] = str(self.missions_dir / mission_id / "mission-state.json")
            ts = _now()
            con.execute(
                "INSERT INTO missions(mission_id,session_id,parent_session_id,goal,status,route,"
                "state_json,version,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (mission_id, session_id, parent_session_id or "", safe_goal, "active", "NEW",
                 json.dumps(state, ensure_ascii=False, default=str), 1, ts, ts))
            con.execute(
                "INSERT INTO intake_keys(session_id,intake_key,mission_id,created_at) VALUES(?,?,?,?)",
                (session_id, intake_key, mission_id, ts))
            con.execute(
                "INSERT OR REPLACE INTO aliases(alias_type,alias_value,mission_id,created_at) "
                "VALUES('session',?,?,?)", (session_id, mission_id, ts))
            host = json.dumps([session_id,host_task_id]) if host_task_id and session_id else ""
            if host:
                con.execute(
                    "INSERT OR REPLACE INTO aliases(alias_type,alias_value,mission_id,created_at) "
                    "VALUES('host_task',?,?,?)", (host, mission_id, ts))
            self._append_event(con, mission_id, "ensure", {
                "intake_key": intake_key, "route": "NEW", "goal": safe_goal,
                "session_id": session_id, "parent_session_id": parent_session_id or "",
                "host_task_id": host}, f"ensure:{uuid.uuid4().hex}")
            return state, False

        state = None
        for attempt in range(6):
            try:
                state, _existing = self._run_transaction(work)
                break
            except sqlite3.IntegrityError:
                # Lost a race on intake_keys; re-read the winner.
                if attempt == 5:
                    raise
                continue
        if state is None:  # pragma: no cover - defensive
            raise sqlite3.OperationalError("ensure did not complete")
        return self._finish(state)

    def _persist(self, con, state):
        """Version-checked projection write inside the caller's transaction."""
        version = int(state.get("checkpoint_version", 1))
        updated = con.execute(
            "UPDATE missions SET state_json=?, version=?, status=?, route=?, updated_at=? "
            "WHERE mission_id=? AND version=?",
            (json.dumps(state, ensure_ascii=False, default=str), version, state.get("status", "active"),
             state.get("route", "NEW"), state.get("updated_at", _now()), state["mission_id"], version - 1)
        ).rowcount
        if not updated:
            raise _Retry("version conflict")

    def resolve(self, session_id="", host_task_id="", mission_id=""):
        if mission_id:
            return self.get(mission_id)
        con = self._connect()
        try:
            host = json.dumps([session_id,host_task_id]) if host_task_id and session_id else ""
            if host:
                row = con.execute(
                    "SELECT mission_id FROM aliases WHERE alias_type='host_task' AND alias_value=?",
                    (host,)).fetchone()
                if row:
                    state = self._load(con, row["mission_id"])
                    if state is not None and (not session_id or state["session_id"]==session_id):
                        if state["status"] in ACTIVE_STATUSES:
                            return self._finish(state)
                        # A finished alias cannot steal observations from older active work.
                        active=con.execute("SELECT mission_id FROM missions WHERE session_id=? AND status IN (?,?) ORDER BY created_at DESC,rowid DESC LIMIT 1",(session_id,*ACTIVE_STATUSES)).fetchone()
                        if active:return self._finish(self._load(con,active["mission_id"]))
                        return self._finish(state)
            sid = (session_id or "").strip()
            if not sid:
                return None
            row = con.execute(
                "SELECT mission_id FROM missions WHERE session_id=? AND status IN (?,?) "
                "ORDER BY created_at DESC, rowid DESC LIMIT 1", (sid, *ACTIVE_STATUSES)).fetchone()
            if row is None:
                return None
            state = self._load(con, row["mission_id"])
            return self._finish(state) if state else None
        finally:
            con.close()

    def get(self, mission_id):
        if not mission_id:
            return None
        con = self._connect()
        try:
            state = self._load(con, mission_id)
        finally:
            con.close()
        if state is None:
            return None
        return self._finish(state)

    def checkpoint(self, mission_id, kind, payload, event_key="", *, _complete_observation=None):
        if kind not in EVENT_KINDS:
            raise ValueError(f"unknown event kind: {kind}")
        observation_mutation = None
        operation_facts = None
        check_facts = None
        validation_facts = None
        observed_bookkeeping = None
        if kind == 'tool_observed':
            # Internal record_tool supplies complete args/result transiently.
            # Public checkpoints cannot declare their own trusted classification.
            complete = dict(_complete_observation if isinstance(_complete_observation, dict)
                            else payload if isinstance(payload, dict) else {})
            complete.pop('observation_may_mutate', None)
            observation_state = self.get(mission_id)
            result = complete.get('summary')
            check_facts = self._observed_check_facts(str(complete.get('tool_name')), result)
            validation_facts = self._validation_facts(result)
            observed_bookkeeping = (str(complete.get('tool_name', '')).startswith('ctt_') or
                                    _current_task_bookkeeping(complete, observation_state, self.bundle_root))
            operation_facts = _operation_facts(complete.get('tool_name'),complete.get('args'),result)
            observation_mutation = tool_observation_may_mutate(complete,observation_state,self.bundle_root)
        if kind == 'workflow_review' and isinstance(payload, dict) and redact(payload) != payload:
            raise ValueError('Main review privacy refusal: narrative cannot be redacted into authority')
        if kind in ('state_update', 'adopt_state') and isinstance(payload, dict):
            raw_plan = payload.get('plan') if kind == 'state_update' else payload.get('merged', {}).get('plan') if isinstance(payload.get('merged'), dict) else None
            if raw_plan is not None and len(json.dumps(raw_plan, ensure_ascii=False, default=str)) > MAX_JOURNAL_PAYLOAD:
                raise ValueError('plan checkpoint too large for the journal; reduce plan detail')
        payload = redact(payload) if isinstance(payload, dict) else {}
        if observation_mutation is not None:
            payload['observation_may_mutate'] = observation_mutation
        if kind == "close":
            # Only close_task() may emit this; it validates the done gate first.
            status = payload.get("status") if isinstance(payload, dict) else None
            if status not in CLOSE_STATUSES:
                raise ValueError(f"close requires status in {sorted(CLOSE_STATUSES)}")
            current = self.get(mission_id)
            if current is None:
                raise KeyError(f"unknown mission: {mission_id}")
            result = (current.get("verification") or {}).get("result")
            if status == "done" and result != "pass":
                raise ValueError(
                    f"refusing done: verification.result is {result!r}, requires 'pass'")
            # `verification.result` is written by the run itself, so on its own it lets a run
            # certify its own work - the exact self-assessment the reviewer slot exists to stop.
            # Measured: the pelican arm reached 11/11 pages, emitted an artifact and never once
            # recorded a grade (verification.result 'pending', checks []), while its NOTES.md
            # said "Structural checks confirmed ..." about work it had done itself. The artifact
            # was therefore judged by nobody, and only the close path would have noticed.
            #
            # A plan that commits criteria is a plan that says how it will be judged. Then only
            # the output reviewer decides whether they were met, and done waits for that verdict.
            if status == "done":
                unruled = _unruled_exam(current)
                if unruled:
                    raise ValueError(
                        'refusing done: this workflow places an input review before the build, and '
                        '%d committed criteria have not been ruled on by it (%s). The plan\'s '
                        'criteria are written by the run being judged, so the input reviewer must '
                        'approve, amend, add or drop them before they can be graded: record its '
                        'verdict under plan.review_loops.input with a criteria_review listing the '
                        'criteria it accepts. Until then there is no agreed exam, and a grade '
                        'against an unagreed exam is the arm marking its own paper.'
                        % (len(unruled), ', '.join(sorted(unruled)[:8])))
                ungraded = _ungraded_commitments(current)
                if ungraded:
                    raise ValueError(
                        'refusing done: %d committed criteria have no done-review from the output '
                        'reviewer (%s). A passing verification recorded by the run is its own '
                        'assessment, not a grade. Have the reviewer grade them with '
                        'ctt_workflow(action="grade", payload={"reviewer": ..., "criteria": '
                        '[{"criterion_id": ..., "verdict": "met|failed|unverified", '
                        '"source_tool_call_id": ...}]}), then close. Until every one is met, the '
                        'work is not done and the next step is more work, not a close.'
                        % (len(ungraded), ', '.join(sorted(ungraded)[:8])))
            # Only ids with a live handle are actually still running. An intent whose
            # observation was lost to a restart or a compaction has nothing left to
            # resolve it, so it must not keep the mission open for good.
            unresolved = _unresolved_actions(current)
            if status == "done" and unresolved:
                # Name the handles, not only opaque call ids: the release path is
                # process_manage(action="poll", session_id=<handle>) and the call id
                # alone gives the caller nothing to act on.
                running = current.get("background_operations") or {}
                hints = []
                for handle, origins in list(running.items()):
                    origins = origins if isinstance(origins, list) else [origins]
                    hints.append(f"{handle} -> {', '.join(map(str, origins))}")
                detail = "; ".join(hints) if hints else "no background handles recorded"
                raise ValueError(
                    "refusing done: unfinished external actions remain: "
                    + ", ".join(unresolved)
                    + " (release each with process_manage(action=\"poll\", session_id=<handle>): "
                    + detail + ")")
        if len(json.dumps(payload, ensure_ascii=False, default=str)) > MAX_JOURNAL_PAYLOAD and kind in ('state_update','adopt_state') and ('plan' in payload or 'plan' in payload.get('merged',{})):
            raise ValueError('plan checkpoint too large for the journal; reduce plan detail')
        if len(json.dumps(payload, ensure_ascii=False, default=str)) > MAX_JOURNAL_PAYLOAD:
            payload = {"summary": json.dumps(payload, ensure_ascii=False, default=str)[:MAX_JOURNAL_PAYLOAD],
                       "compacted": True}
        if observation_mutation is not None:
            payload['observation_may_mutate'] = observation_mutation
            payload['operation_facts'] = operation_facts
            payload['observed_check'] = check_facts['checked']
            payload['observed_failed'] = check_facts['failed']
            payload['validation_facts'] = redact(validation_facts)
            payload['observed_bookkeeping'] = bool(observed_bookkeeping)
        key = (event_key or "").strip() or f"{kind}:{uuid.uuid4().hex}"

        def work(con):
            if self._event_exists(con, mission_id, key):
                return self._load(con, mission_id)  # idempotent: same turn retry
            state = self._load(con, mission_id)
            if state is None:
                raise KeyError(f"unknown mission: {mission_id}")
            if kind=='workflow_route':
                # Recompute inside transaction: never accept a caller-supplied lower tier.
                proposed=payload.get('workflow',{})
                features=_policy().merge_features(_policy().task_features(state['goal']),state.get('workflow',{}).get('intake_features') or _policy().task_features(state['goal']))
                signals=[k for k in _policy().UPWARD_SIGNALS if proposed.get('features',{}).get(k)]
                gates=[d for d in _canonical_decision_rows(state.get('decisions',[])) if d.get('step')=='gate']
                gate=gates[-1] if gates else {};result=gate.get('result',{})
                usable=(self._phase_receipt_usable(gate) and gate.get('inference_succeeded') and
                        gate.get('decision_valid') and result.get('decision') in ('NEW','CONTINUE') and
                        not result.get('needs_review') and gate.get('intake_revision',0)==state.get('workflow',{}).get('intake_revision',0))
                # Same rule as route_task: a missing or unusable Gate receipt routes on
                # the main model's signals and is flagged, it does not refuse. The two
                # sites must agree or the router refuses the very route it just computed.
                selected=_policy().select_tier(features,state.get('workflow',{}).get('tier'),
                                            signals if usable else signals+['multi_step'])
                if not usable:
                    selected.update(route_source='main_fallback', needs_review=True)
                else:
                    selected.update(route_source='decision', needs_review=False)
                if proposed!=selected:raise ValueError('Route payload is not authoritative policy selection')
            if kind.startswith("workflow_") and kind != "workflow_route":
                self._validate_pyramid_event(con, state, kind, payload)
            if kind == 'workflow_review':
                prior = state.get('pyramid', {}).get('review') or {}
                if prior.get('content_hash') == payload.get('content_hash'):
                    return state
            if kind=='close' and payload.get('status')=='done':
                flow = state.get("pyramid", {})
                if flow.get("required"):
                    if not flow.get("selection") or flow.get("current_page") is not None:
                        # A bare refusal leaves the caller with a built artifact and no
                        # route: name the page that still owes work and the call that
                        # continues it, so the workflow is finishable rather than a trap.
                        pending = flow.get("current_page")
                        done = [p.get('page_id') for p in flow.get('completed_pages') or []]
                        if not flow.get("selection"):
                            raise ValueError(
                                'Cannot close as done: a workflow is required but none is '
                                'selected. Call ctt_workflow(action="rank"), then '
                                'action="select" with a real choice and rationale.')
                        raise ValueError(
                            'Cannot close as done: workflow %r still has page %r to '
                            'complete (finished: %s). Read it with '
                            'ctt_workflow(action="page"), do its work, advance with '
                            'ctt_workflow(action="next", page_id=%r, '
                            'source_tool_call_ids=[observed ids]), and repeat until no '
                            'page remains. If the remaining pages cannot be done, close '
                            'with status="partial" and say what was skipped.'
                            % (flow.get('selection', {}).get('workflow_id'), pending,
                               ', '.join(done) or 'none', pending))
                    if not flow.get("reflection", {}).get("current"):
                        raise ValueError("Current end-task workflow fit assessment required")
                    fit_action = flow.get("reflection", {}).get("action")
                    if fit_action == 'insufficient_evidence':
                        raise ValueError('insufficient workflow fit evidence cannot authorize done; gather evidence or close partial')
                    candidate = flow.get("candidate", {})
                    if fit_action in ("improve", "create_child") and not candidate.get("activated"):
                        raise ValueError("Required workflow improvement candidate is not validated and activated")
                    if fit_action == "core_proposal" and candidate.get("class") != "core":
                        raise ValueError("Required core improvement proposal must be prepared for review")
                if state.get('verification',{}).get('result')!='pass' or state.get('unfinished_actions'):
                    raise ValueError('Cannot close done without current verification pass and resolved observations')
                if state.get('workflow',{}).get('decision_policy') in ('adaptive','event_driven'):
                    good=[d for d in _canonical_decision_rows(state.get('decisions',[])) if self._phase_receipt_usable(d) and d.get('inference_succeeded') and d.get('decision_valid') and not d.get('result',{}).get('needs_review') and (d.get('step')!='gate' or (d.get('intake_revision',0)==state.get('workflow',{}).get('intake_revision',0) and d.get('result',{}).get('decision') in ('NEW','CONTINUE'))) and (d.get('step') not in ('verify','close') or d.get('verification_fingerprint')==verification_fingerprint(state))]
                    gates=[d for d in _canonical_decision_rows(state.get('decisions',[])) if d.get('step')=='gate']
                    latest_gate=gates[-1] if gates else {}
                    if not (self._phase_receipt_usable(latest_gate) and latest_gate.get('inference_succeeded') and latest_gate.get('decision_valid') and latest_gate.get('result',{}).get('decision') in ('NEW','CONTINUE') and not latest_gate.get('result',{}).get('needs_review') and latest_gate.get('intake_revision',0)==state.get('workflow',{}).get('intake_revision',0)):
                        raise ValueError('Latest usable Gate decision required for done')
                    required=_policy().required_phases(state)
                    missing=[phase for phase in required if not any(d.get('step')==phase for d in good)]
                    if missing:raise ValueError('Missing decision coverage: '+','.join(missing))
                verify_rows=[d for d in _canonical_decision_rows(state.get('decisions',[]))
                             if d.get('step')=='verify' and d.get('decision_valid') and self._phase_receipt_usable(d)]
                if verify_rows:
                    latest = verify_rows[-1]
                    result = latest.get('result',{})
                    if (result.get('decision') != 'pass' or result.get('needs_review') or
                            latest.get('verification_fingerprint') != verification_fingerprint(state)):
                        raise ValueError('Latest Verify decision is not current unambiguous pass; verify and replan')
                close_rows=[d for d in state.get('decisions',[]) if isinstance(d,dict) and d.get('step')=='close' and d.get('decision_valid')]
                if close_rows:
                    result=close_rows[-1].get('result',{})
                    if result.get('decision')!='done' or result.get('needs_review'):
                        raise ValueError('Latest close decision is not unambiguous done; preserve partial/blocked or verify and replan')
            if kind=='verification' and payload.get('result')=='pass':
                resulting_verification = dict(state.get('verification') or {})
                resulting_verification.update(payload)
                checks=resulting_verification.get('checks',[])
                rows = list(con.execute("SELECT seq,payload_json FROM events WHERE mission_id=? AND kind='tool_observed'",(mission_id,)))
                observed = {}
                edit_rows = []
                for row in rows:
                    event = json.loads(row['payload_json'])
                    observed[event.get('tool_call_id')] = (row['seq'], event)
                    if tool_observation_may_mutate(event,state,self.bundle_root):
                        edit_rows.append(row['seq'])
                observations = set(observed)
                last_edit = max(edit_rows, default=0)
                for check in checks:
                    source = observed.get(check.get('source_tool_call_id')) if isinstance(check, dict) else None
                    if source and source[1].get('observed_bookkeeping'):
                        raise ValueError('Passing verification cannot use task bookkeeping or status as an artifact check')
                    if source and source[1].get('observed_failed'):
                        raise ValueError('Passing verification cannot use an actual failed tool check')
                    if source and source[0] < last_edit:
                        # A refusal that does not say which check went stale and when the artifact
                        # changed leaves the caller with one option: give up on verifying. Three
                        # consecutive refusals of this exact shape ended a run's review chain, so
                        # the output loop was never written even though the checks had been run.
                        raise ValueError(
                            'Passing verification cannot use stale checks before the latest edit: '
                            'check %r was observed at event %d, but the artifact changed at event '
                            '%d. Re-run that same check now and verify with its new tool_call_id.'
                            % (str(check.get('source_tool_call_id'))[:40], source[0], last_edit))
                    if source and not source[1].get('observed_check'):
                        raise ValueError('Passing verification requires an actual tool-produced check outcome')
                if not checks or any(not isinstance(c,dict) or c.get('verdict')!='pass' or c.get('source_tool_call_id') not in observations for c in checks):
                    raise ValueError(
                        'Passing verification needs checks that cite observed tool calls: send '
                        'verdict "pass" with source_tool_call_id set to an id from a tool call '
                        'that actually ran a check after the latest edit. Checks received: %r. '
                        'Ids seen this mission: %s'
                        % (checks, ', '.join(sorted(observations)[-5:]) or 'none yet'))
                gaps = resulting_verification.get('gaps',[])
                open_gaps = [g for g in gaps if not isinstance(g, dict) or g.get('blocking', True)]
                if open_gaps:
                    named = []
                    for gap in open_gaps[:6]:
                        named.append(str(gap.get('text') or gap.get('gap') or gap.get('note')
                                         or 'unnamed gap')[:90] if isinstance(gap, dict) else str(gap)[:90])
                    # The old message said only that something remained, so the caller had nothing
                    # to answer. A gap is cleared by an observation or by classifying it; the
                    # refusal now names each one and says which of the two clears it.
                    raise ValueError(
                        'Blocking verification gaps remain: %s. Clear each with an observed check, '
                        'or record it as non-blocking with the reason.' % ' | '.join(named))
            self._append_event(con, mission_id, kind, payload, key)
            state = self._apply_event(kind, payload, state)
            state["checkpoint_version"] = int(state.get("checkpoint_version", 1)) + 1
            state["updated_at"] = _now()
            self._normalise(state)
            self._persist(con, state)
            return state

        state = self._run_transaction(work)
        if state is None:
            raise KeyError(f"unknown mission: {mission_id}")
        return self._finish(state)

    @staticmethod
    def _validation_facts(result):
        """Retain compact test output facts, never infer a pass from tool arguments."""
        data = result
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except (ValueError, TypeError):
                return {}
        if not isinstance(data, dict):
            return {}
        if data.get("exit_code", 0) != 0 or data.get("error"):
            return {}
        if not data.get("candidate_hash"):
            for key in ("output", "content"):
                if isinstance(data.get(key), str):
                    try:
                        data = json.loads(data[key])
                    except (ValueError, TypeError):
                        continue
                    break
        if not isinstance(data, dict) or not re.fullmatch(r"[0-9a-f]{64}", str(data.get("candidate_hash", ""))):
            return {}
        if data.get("verdict") not in ("pass", "fail"):
            return {}
        facts = {key: data[key] for key in ("candidate_hash", "verdict", "reviewer")
                 if key in data and isinstance(data[key], str)}
        for key in ("coverage_before", "coverage_after", "regression_count"):
            value = data.get(key)
            if type(value) is int and value >= 0:
                facts[key] = value
        return facts

    @staticmethod
    def _observed_check_facts(tool_name, result):
        """Classify actual results, never command arguments or a caller's check label.

        A successful read/write/status is provenance, not validation. Execution
        tools supply a zero exit code or an explicit returned validation verdict.
        This cannot establish semantic truth for arbitrary code; it prevents
        unrelated instruction reads from being relabeled as passing tests.
        """
        failed, checked = False, False
        if _operation_facts(tool_name, {}, result).get('running'):
            return {'failed': False, 'checked': False}
        execution_tool = tool_name in ('terminal', 'execute_code', 'browser_exec')
        pending = [result]
        visited, scanned_chars, scanned_lines = 0, 0, 0
        # Exhaustion is uncertainty, never permission to keep an outer pass.
        while pending:
            visited += 1
            if visited > 4096:
                return {'failed': True, 'checked': False}
            value = pending.pop()
            if isinstance(value, str):
                scanned_chars += len(value)
                if scanned_chars > 1024 * 1024:
                    return {'failed': True, 'checked': False}
                try:
                    parsed = json.loads(value)
                except (ValueError, TypeError, RecursionError):
                    scanned_lines += value.count('\n') + 1
                    if scanned_lines > 4096:
                        return {'failed': True, 'checked': False}
                    fragments, complete = _json_fragments(value)
                    if not complete:
                        return {'failed': True, 'checked': False}
                    pending.extend(parsed for start, end, parsed in fragments)
                else:
                    if isinstance(parsed, (dict, list)):
                        pending.append(parsed)
                continue
            if isinstance(value, list):
                if len(value) + visited > 4096:
                    return {'failed': True, 'checked': False}
                pending.extend(value)
                continue
            if not isinstance(value, dict):
                continue
            if value.get('error') or value.get('ok') is False or value.get('status') in ('error', 'failed'):
                failed = True
            code = value.get('exit_code')
            if type(code) is int:
                failed = failed or code != 0
                checked = checked or (execution_tool and code == 0)
            verdict = value.get('verdict')
            if verdict in ('fail', 'failed'):
                failed = True
            if execution_tool and verdict == 'pass':
                checked = True
            if len(value) + len(pending) + visited > 4096:
                return {'failed': True, 'checked': False}
            # Field names are not a trust boundary. Inspect every structured
            # container/string value within the same complete scan budgets.
            pending.extend(child for child in value.values()
                           if isinstance(child, (str, dict, list)))
        return {'failed': failed, 'checked': checked and not failed}

    def record_tool(self, session_id, host_task_id, tool_name, args, result, tool_call_id=""):
        mission = self.resolve(session_id=session_id, host_task_id=host_task_id)
        if mission is None:
            return None
        call_id = (tool_call_id or "").strip()
        # One shared secret set across args+result so a password typed into a
        # form and echoed back in the result cannot survive in either field.
        known = set()
        original_args = args if isinstance(args, dict) else {"value": args}
        # Discover sensitive sibling values across the pair before serializing either.
        redact({'args':original_args,'result':result}, known)
        safe_args = redact(original_args, known)
        safe_result = redact(result, known)
        outcome = "observed"
        summary, handles = summarize_result(safe_result)
        # Classification uses complete returned facts before privacy compaction;
        # only derived booleans enter the durable journal.
        check_facts = self._observed_check_facts(str(tool_name), result)
        payload = {
            "tool_name": str(tool_name or "tool"),
            "tool_call_id": call_id,
            "args": safe_args,
            "outcome": outcome,
            "summary": summary,
            "source_handles": handles,
            "validation_facts": self._validation_facts(safe_result),
            "observed_failed": check_facts["failed"],
            "observed_check": check_facts["checked"],
        }
        key = f"tool:{call_id}" if call_id else f"tool:{uuid.uuid4().hex}"
        complete = {'tool_name':str(tool_name or 'tool'), 'args':args,
                    'summary':result if isinstance(result,str) else json.dumps(result,ensure_ascii=False,default=str)}
        return self.checkpoint(mission["mission_id"], "tool_observed", payload,
                               event_key=key, _complete_observation=complete)

    discover_secrets = staticmethod(_discover_secrets)
    verification_fingerprint = staticmethod(verification_fingerprint)
    review_content_hash = staticmethod(review_content_hash)
    redact = staticmethod(redact)
    workflow_completion_fingerprint = staticmethod(workflow_completion_fingerprint)

    def commit_workflow_activation(self, mission_id, expected, callback):
        """Serialize task authorization with bounded local source activation.

        The callback may touch catalog files, not the Registry. It is never
        retried: replay after a DB failure must use content-idempotent recovery.
        No network, commands or generated executable are run under this lock.
        """
        with self._transaction() as con:
            state = self._load(con, mission_id)
            if state is None:
                raise ValueError('Missing activation task authority')
            flow = state.get('pyramid', {})
            reflection = flow.get('reflection') or {}
            candidate = flow.get('candidate') or {}
            if state.get('verification', {}).get('result') != 'pass':
                raise ValueError('Current passing verification required for activation authority')
            if not reflection.get('current') or reflection.get('request_id') != expected.get('reflection_request_id'):
                raise ValueError('Activation reflection authority changed')
            if candidate.get('id') != expected.get('candidate_hash') or state.get('unfinished_actions'):
                raise ValueError('Activation candidate authority changed or operations unresolved')
            if verification_fingerprint(state) != expected.get('verification_fingerprint'):
                raise ValueError('Activation verification authority changed')
            event_key = 'activation:' + str(candidate['id'])
            committed = self._event_exists(con, mission_id, event_key)
            if committed and not candidate.get('activated'):
                raise ValueError('Activation journal and candidate authority disagree')
            # Always call the catalog: an idempotent retry must still validate
            # the exact source bytes rather than trust a stored activated flag.
            result = callback()
            if not isinstance(result, dict):
                raise ValueError('Activation callback must return a structured result')
            if result.get('activated'):
                payload = dict(candidate, activated=True, workflow_id=result.get('workflow_id', ''), source='parent-integration')
                self._validate_pyramid_event(con, state, 'workflow_candidate', payload, activation_commit=True)
                if committed:
                    if result.get('workflow_id') != candidate.get('workflow_id'):
                        raise ValueError('Idempotent activation workflow authority changed')
                else:
                    self._append_event(con, mission_id, 'workflow_candidate', payload, event_key)
                    state = self._apply_event('workflow_candidate', payload, state)
                    state['checkpoint_version'] = int(state.get('checkpoint_version', 1)) + 1
                    state['updated_at'] = _now()
                    self._persist(con, state)
        return result, self._finish(state)

    def _phase_receipt_usable(self, receipt):
        """Reject explicit fixtures; validate newly native phase contract identity.

        Schema-less historical rows retain the documented migration fallback.
        They do not become native inference evidence.
        """
        if receipt.get('test_mode') is True:
            return False
        if 'native_decisions' not in receipt:
            return True  # controlled legacy schema-less compatibility
        if receipt.get('native_decisions') is not True:
            return False
        path = self.bundle_root/'skills/ctt/decisions/decision_call.py'
        spec = importlib.util.spec_from_file_location('ctt_phase_contract_validation', path)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        phase = receipt.get('step')
        if phase not in helper.PHASE_SPECS:
            return False
        expected = helper.phase_contract(phase)
        return (receipt.get('phase_contract') == expected and
                receipt.get('phase_contract_fingerprint') == helper.phase_contract_fingerprint(expected))

    def append_decision(self, mission_id, receipt):
        if not isinstance(receipt, dict) or not receipt.get("request_id"):
            raise ValueError("receipt requires a request_id")
        receipt = dict(receipt)
        if receipt.get('step') in ('verify', 'close') and 'verification_fingerprint' not in receipt and 'native_decisions' not in receipt:
            state = self.get(mission_id)
            receipt['verification_fingerprint'] = verification_fingerprint(state or {})
        payload = redact({"receipt": receipt})
        key = f"decision:{receipt['request_id']}"
        return self.checkpoint(mission_id, "decision", payload, event_key=key)

    def enable_pyramid(self, mission_id):
        """Enable new-host workflow contract; older tasks keep their old _policy()."""
        return self.checkpoint(mission_id, "pyramid_enable", {},
                               event_key="pyramid-enable-v1")

    @staticmethod
    def _validate_choice_menu(receipt, expected):
        if receipt.get('option_criteria') != expected or receipt.get('option_ids') != sorted(expected):
            raise ValueError('Decision receipt options/criteria differ from authoritative menu')
        # Neutral feature values can be redacted again in the journal (for
        # example pass_count). Compare the exact public criteria rather than
        # reconstructing a full pre-redaction feature fingerprint here.
        fingerprint = __import__('hashlib').sha256(json.dumps(
            expected, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
        if receipt.get('criteria_fingerprint') != fingerprint:
            raise ValueError('Decision receipt criteria fingerprint differs from exact menu')

    def _workflow_page(self, state, page_id=None):
        flow = state['pyramid']
        selection = flow['selection']
        if selection.get('scope') == 'task_local':
            return self._catalog().task_page(flow['task_plan'], page_id)
        return self._catalog().page(selection['workflow_id'], page_id)

    def _derived_tier(self, state):
        """The tier a mission is (or would be) routed to. One definition, in ctt_policy.

        Selection must not require routing to have run first: a main-owned choice on an
        unrouted mission is normal, and refusing it with 'unknown tier: None' silently
        drops the choice. This used to look for a Policy class that does not exist and
        then return 'standard' for every mission, which is not deriving anything - a
        high-risk unrouted mission was validated as standard.
        """
        try:
            import ctt_policy as _policy
            return _policy.tier_for(state)
        except Exception:
            return 'standard'

    def _validate_pyramid_event(self, con, state, kind, payload, *, activation_commit=False):
        flow = state.get("pyramid", {})
        if not flow.get("required"):
            raise ValueError("Pyramid workflow contract is not enabled")
        if kind == 'workflow_composition':
            if (payload.get('gate_id') != flow.get('gate_id')
                    or payload.get('intake_revision') != state['workflow'].get('intake_revision')
                    or payload.get('tier') != state['workflow'].get('tier')):
                raise ValueError('Task composition must match current scope')
            reason = payload.get('rationale')
            if not isinstance(reason, str) or not reason.strip() or len(reason) > 1200:
                raise ValueError('Task composition requires main-model rationale')
            plan = payload.get('plan') or {}
            page = self._catalog().task_page(plan)
            selected = payload.get('selection') or {}
            if (selected.get('selection_source') != 'main' or selected.get('scope') != 'task_local'
                    or selected.get('request_id') or any(selected.get(k) != page.get(a)
                    for k, a in (('workflow_id', 'workflow_id'), ('first_page', 'page_id'),
                                 ('content_hash', 'content_hash'), ('revision', 'revision')))):
                raise ValueError('Task-local selection must match its actual plan, never a Decision')
        if kind in ('workflow_ranking', 'workflow_inspection'):
            # An unrouted mission has no 'tier' key at all, and indexing it raised a bare
            # KeyError('tier') out of a ranking call - an advice request failing with a crash
            # rather than advice. Derive the tier the router would have produced.
            _tier = state.get('workflow', {}).get('tier') or self._derived_tier(state)
            menu = self._catalog().menu(flow.get('gate_id'), _tier)
            if (payload.get('gate_id') != flow.get('gate_id')
                    or payload.get('revision') != menu['revision']
                    or payload.get('intake_revision') != state['workflow'].get('intake_revision')):
                raise ValueError('Ranking/preview is not bound to current scope and source')
            if kind == 'workflow_ranking' and payload.get('menu_fingerprint') not in self._menu_fingerprints(menu):
                raise ValueError('Ranking/preview is not bound to current scope and source')
            if flow.get('selection'):
                raise ValueError('Workflow already selected; inspect execution guidance instead')
            eligible = {c['id'] for c in menu['choices'] if c.get('eligible')}
            if kind == 'workflow_inspection':
                if payload.get('choice_id') not in eligible:
                    raise ValueError('Inspected preview is not a currently eligible sibling')
                preview = self._catalog().preview(flow.get('gate_id'), payload.get('choice_id'), _tier)
                if payload.get('summary_hash') != preview['summary_hash']:
                    raise ValueError('Preview hash differs from actual summary')
            else:
                ranking = payload.get('ranking')
                if (not isinstance(ranking, list) or len(ranking) != len(eligible)
                        or {c.get('id') for c in ranking if isinstance(c, dict)} != eligible):
                    raise ValueError('Ranking must contain exactly the current siblings')
                for item in ranking:
                    for name, upper in (('score', 4), ('confidence', 1)):
                        value = item.get(name)
                        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                or not __import__('math').isfinite(value) or not 0 <= value <= upper):
                            raise ValueError('Invalid ranking numeric value')
                if payload.get('source') == 'decision':
                    rows = [d for d in _canonical_decision_rows(state.get('decisions', []))
                            if d.get('request_id') == payload.get('request_id') and d.get('step') == 'workflow_rank']
                    receipt = rows[-1] if rows else {}
                    if (not receipt.get('native_decisions') or receipt.get('test_mode')
                            or not receipt.get('inference_succeeded') or not receipt.get('decision_valid')
                            or receipt.get('input_fingerprint') != payload.get('input_fingerprint')):
                        raise ValueError('Ranking cannot claim an unobserved Decision')
                elif payload.get('source') not in ('fixture', 'catalog_order', 'unavailable'):
                    raise ValueError('Unknown ranking source')
        if kind == "workflow_review":
            if state.get("verification", {}).get("result") != "pass":
                raise ValueError("Main review requires current passing verification")
            if not flow.get("selection") or flow.get("current_page") is not None or not flow.get("completed_pages"):
                raise ValueError("Main review requires the completed selected workflow")

            if any(key in payload for key in ('receipt', 'actual_model', 'model',
                    'choice_receipt', 'inference_succeeded', 'decision_valid')):
                raise ValueError("Main review cannot claim a model or decision receipt")
            action = payload.get("action")
            if action not in REVIEW_ACTIONS:
                raise ValueError("Invalid main review action")
            rationale = payload.get("rationale")
            if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 1200:
                raise ValueError("Main review needs a bounded non-empty rationale")
            findings = payload.get("findings")
            if not isinstance(findings, list) or len(findings) > 12:
                raise ValueError("Main review findings must be a bounded list")
            if action != 'keep' and not findings:
                raise ValueError("Improvement review requires a concrete observed finding")
            clean = []
            for finding in findings:
                if not isinstance(finding, dict):
                    raise ValueError("Malformed main review finding")
                weak, change = finding.get("weakness"), finding.get("change")
                ids = finding.get("source_tool_call_ids") or []
                if not (isinstance(weak, str) and weak.strip() and len(weak) <= 400
                        and isinstance(change, str) and change.strip() and len(change) <= 400
                        and isinstance(ids, list) and ids and len(ids) <= 12
                        and all(isinstance(i, str) for i in ids)
                        and len(set(ids)) == len(ids)):
                    raise ValueError("Main review finding lacks bounded weakness/change/provenance")
                clean.append({'weakness': weak, 'change': change,
                              'source_tool_call_ids': ids})
            sources = payload.get("source_tool_call_ids")
            if not (isinstance(sources, list) and sources and len(sources) <= 12
                    and all(isinstance(s, str) for s in sources)
                    and len(set(sources)) == len(sources)):
                raise ValueError("Main review needs bounded observed source ids")
            narrative = json.dumps({'rationale': rationale, 'findings': clean},
                                   ensure_ascii=False, sort_keys=True)
            if redact(narrative) != narrative or _SECRET_VALUE.search(narrative):
                raise ValueError("Main review narrative contains private material")
            observations = {}
            for row in con.execute("SELECT seq,payload_json FROM events WHERE mission_id=? AND kind='tool_observed'", (state['mission_id'],)):
                event = json.loads(row['payload_json'])
                observations[event.get('tool_call_id')] = (row['seq'], event)
            last_advance = con.execute("SELECT COALESCE(MAX(seq),0) FROM events WHERE mission_id=? AND kind='workflow_advance'", (state['mission_id'],)).fetchone()[0]
            for source in sources + [s for f in clean for s in f['source_tool_call_ids']]:
                found = observations.get(source)
                if not found:
                    raise ValueError("Main review source_tool_call_ids is not an authoritative observation")
                seq, event = found
                if seq <= last_advance or event.get('observed_failed') or event.get('observed_bookkeeping') \
                        or str(event.get('tool_name', '')).startswith('ctt_') \
                        or _current_task_bookkeeping(event, state, self.bundle_root):
                    raise ValueError("Main review source must be a current non-bookkeeping observation after the final page")
            if payload.get('verification_fingerprint') != verification_fingerprint(state):
                raise ValueError("Main review is not bound to the current verification")
            selection = flow['selection']
            if (payload.get('workflow_id') != selection.get('workflow_id')
                    or payload.get('revision') != selection.get('revision')
                    or payload.get('intake_revision') != int(state.get('workflow', {}).get('intake_revision') or 0)
                    or payload.get('workflow_completion_fingerprint') != workflow_completion_fingerprint(state)):
                raise ValueError("Main review is not bound to current workflow completion and intake")
            if self._workflow_page(state, selection['first_page'])['content_hash'] != selection.get('content_hash'):
                raise ValueError("Selected workflow content changed before main review")
            allowed = {'action', 'rationale', 'findings', 'source_tool_call_ids',
                'verification_fingerprint', 'content_hash', 'request_id',
                'workflow_id', 'revision', 'intake_revision', 'workflow_completion_fingerprint'}
            if set(payload) - allowed:
                raise ValueError("Unknown main review fields cannot supply authority")
            prior = flow.get('review') or {}
            if (prior and flow.get('reflection', {}).get('current')
                    and prior.get('verification_fingerprint') == payload.get('verification_fingerprint')
                    and prior.get('workflow_completion_fingerprint') == payload.get('workflow_completion_fingerprint')
                    and prior.get('content_hash') != payload.get('content_hash')):
                raise ValueError('Current main review cannot be changed within the same verification cycle')
            if flow.get('candidate'):
                stable = ('action', 'rationale', 'findings', 'source_tool_call_ids',
                          'workflow_id', 'revision', 'intake_revision', 'workflow_completion_fingerprint')
                if not prior or any(payload.get(k) != prior.get(k) for k in stable):
                    raise ValueError("Frozen candidate requires the same original main review")
            content_hash = review_content_hash(state['mission_id'], {
                'action': action, 'rationale': rationale, 'findings': clean,
                'source_tool_call_ids': sources,
                'verification_fingerprint': payload.get('verification_fingerprint'),
                'workflow_id': payload.get('workflow_id'), 'revision': payload.get('revision'),
                'intake_revision': payload.get('intake_revision'),
                'workflow_completion_fingerprint': payload.get('workflow_completion_fingerprint')})
            if payload.get('content_hash') != content_hash or payload.get('request_id') != 'main-review-' + content_hash[:32]:
                raise ValueError("Main review content hash and request id must match exact narrative")
        if kind == "workflow_reflection" and payload.get('authority') == 'main_review':
            raise ValueError("Main review authority requires the workflow_review event")
        if kind in ("workflow_choice", "workflow_reflection"):
            if kind == "workflow_choice" and flow.get("selection"):
                raise ValueError("Selected workflow revision is frozen")
            if kind == "workflow_reflection" and state.get("verification", {}).get("result") != "pass":
                raise ValueError("Current passing verification evidence required for reflection")
            if kind == 'workflow_reflection' and (not flow.get('selection') or flow.get('current_page') is not None):
                raise ValueError('Complete selected workflow before final fit assessment')
            choice = payload.get("choice_id") if kind == "workflow_choice" else payload.get("action")
            main_owned = kind == "workflow_choice" and payload.get('selection_source') == 'main'
            deterministic = kind == "workflow_choice" and payload.get("deterministic") is True
            if main_owned:
                if deterministic or payload.get('request_id') or payload.get('input_fingerprint'):
                    raise ValueError('Main workflow choice cannot claim Decision or deterministic authority')
                reason = payload.get('rationale')
                if not isinstance(reason, str) or not reason.strip() or len(reason) > 1200:
                    raise ValueError('Main workflow choice requires a bounded rationale')
                if redact(reason) != reason or _SECRET_VALUE.search(reason):
                    raise ValueError('Main workflow choice rationale contains private material')
                if payload.get('eligible_count') is not None or payload.get('no_inference'):
                    raise ValueError('Main workflow choice cannot claim a singleton derivation')
            if deterministic:
                # A single eligible catalogue choice is selected by code, never
                # by an invented model receipt. No inference is counted.
                fp = payload.get("catalog_menu_fingerprint")
                if payload.get("eligible_count") != 1 or not re.fullmatch(r"[0-9a-f]{64}", str(fp or "")):
                    raise ValueError("Deterministic selection requires one eligible catalog choice")
                if not re.fullmatch(r"[0-9a-f]{64}", str(payload.get("revision") or "")):
                    raise ValueError("Deterministic selection requires a frozen catalog revision")
            elif not main_owned:
                phase = "workflow_gate" if kind == "workflow_choice" else "workflow_fit"
                rows = [d for d in _canonical_decision_rows(state.get("decisions", []))
                        if d.get("request_id") == payload.get("request_id") and d.get("step") == phase]
                receipt = rows[-1] if rows else {}
                fingerprint = payload.get("menu_fingerprint") if kind == "workflow_choice" else payload.get("input_fingerprint")
                if not (receipt.get("inference_succeeded") and receipt.get("decision_valid")
                        and not receipt.get("test_mode") and not receipt.get("result", {}).get("needs_review")
                        and receipt.get("result", {}).get("decision") == choice
                        and fingerprint and receipt.get("input_fingerprint") == fingerprint):
                    raise ValueError("Usable bound decision receipt and input fingerprint required")
            if kind == "workflow_choice":
                if payload.get("gate_id") != flow.get("gate_id"):
                    raise ValueError("Workflow gate is not the current gate")
                current_tier = state.get('workflow', {}).get('tier')
                if current_tier and payload.get('tier') != current_tier:
                    raise ValueError('Workflow selection tier no longer matches current routed tier')
                # A mission that has not been routed carries no tier, while the service
                # derives one from the mission's own features. Validating against the derived
                # tier keeps an unrouted mission workable; leaving it None made every main
                # selection fail with 'unknown tier: None' before the choice was recorded.
                validate_tier = (current_tier or payload.get('tier')
                                 or self._derived_tier(state))
                current_intake = int(state.get('workflow', {}).get('intake_revision') or 0)
                bound_intake = payload.get('intake_revision') if deterministic or main_owned else (receipt.get('feature_contract') or {}).get('intake_revision', receipt.get('intake_revision'))
                if bound_intake != current_intake:
                    raise ValueError('Workflow choice receipt intake revision no longer current')
                catalog = self._catalog()
                menu = catalog.menu(flow.get('gate_id'), validate_tier)
                bound = self._binding_view(payload)
                if not deterministic and not main_owned:
                    contract = receipt.get('feature_contract') or {}
                    if contract and (contract.get('revision') != payload.get('revision') or contract.get('menu_revision') not in self._menu_fingerprints(menu)):
                        raise ValueError('Workflow choice receipt catalogue revision/menu does not match selection')
                eligible = [option for option in menu['choices'] if option.get('eligible')]
                if not deterministic and not main_owned:
                    self._validate_choice_menu(receipt, catalog.choice_options(menu))
                if main_owned and (not re.fullmatch(r'[0-9a-f]{64}', str(payload.get('revision') or ''))
                                   or bound.get('menu_fingerprint', bound.get('catalog_menu_fingerprint')) not in self._menu_fingerprints(menu)):
                    raise ValueError(
                        'Main workflow choice is not bound to the current menu/revision: '
                        'revision=%r bound_fingerprint=%r current_fingerprints=%r '
                        'gate=%r catalogue=%s. Read ctt_workflow(action="menu") again and '
                        'select from that response without editing the fields.'
                        % (payload.get('revision'),
                           bound.get('menu_fingerprint', bound.get('catalog_menu_fingerprint')),
                           sorted(self._menu_fingerprints(menu))[:3],
                           flow.get('gate_id'), type(catalog).__name__))
                if deterministic and (len(eligible) != 1 or eligible[0]['id'] != payload.get('choice_id')):
                    raise ValueError('Deterministic choice needs the one actual eligible catalogue choice')
                selected = catalog.choose(flow.get('gate_id'), payload.get('choice_id'), validate_tier)
                if bound.get('catalog_menu_fingerprint') not in self._menu_fingerprints(menu) or bound.get('revision') != menu['revision']:
                    raise ValueError('Workflow catalogue menu/revision does not match checkpoint')
                if payload.get('kind') != selected['kind']:
                    raise ValueError('Workflow choice kind differs from actual catalogue')
                if selected['kind'] == 'workflow' and any(payload.get(key) != selected.get(actual)
                        for key, actual in (('workflow_id','workflow_id'), ('first_page','page_id'), ('content_hash','content_hash'))):
                    raise ValueError('Workflow selection material differs from actual catalogue')
                if payload.get("kind") not in ("gate", "workflow"):
                    raise ValueError("Unknown workflow choice kind")
                if payload.get("kind") == "workflow" and not all(payload.get(k) for k in ("workflow_id", "revision", "first_page")):
                    raise ValueError("Workflow leaf requires frozen revision and first page")
            if kind == 'workflow_reflection':
                contract = receipt.get('feature_contract') or {}
                if contract.get('intake_revision', receipt.get('intake_revision', 0)) != int(state.get('workflow', {}).get('intake_revision') or 0):
                    raise ValueError('Workflow fit receipt intake revision no longer current')
                bound_check = contract.get('verification_fingerprint', receipt.get('verification_fingerprint'))
                if bound_check != verification_fingerprint(state):
                    raise ValueError('Workflow fit receipt verification fingerprint no longer current')
                selection = flow['selection']
                if contract.get('workflow_id') != selection.get('workflow_id') or contract.get('revision') != selection.get('revision'):
                    raise ValueError('Workflow fit receipt is detached from frozen workflow selection')
                if contract.get('workflow_completion_fingerprint') != workflow_completion_fingerprint(state):
                    raise ValueError('Workflow fit receipt completion fingerprint no longer current')
                decision_seq = next((row['seq'] for row in con.execute(
                    "SELECT seq,payload_json FROM events WHERE mission_id=? AND kind='decision' ORDER BY seq DESC", (state['mission_id'],))
                    if (json.loads(row['payload_json']).get('receipt') or {}).get('request_id') == payload.get('request_id')), 0)
                final_page_seq = con.execute("SELECT COALESCE(MAX(seq),0) FROM events WHERE mission_id=? AND kind='workflow_advance'", (state['mission_id'],)).fetchone()[0]
                if decision_seq <= final_page_seq:
                    raise ValueError('Workflow fit inference receipt precedes final page completion')
                self._validate_choice_menu(receipt, self._catalog().fit_options())
            if kind == "workflow_reflection" and choice not in ("keep", "improve", "create_child", "core_proposal", "insufficient_evidence"):
                raise ValueError("Invalid fit action")
        if kind in ("workflow_page_read", "workflow_advance"):
            if not flow.get("selection") or payload.get("page_id") != flow.get("current_page"):
                raise ValueError("Workflow page must be current selected page")
        if kind in ('workflow_page_read', 'workflow_advance'):
            selection = flow['selection']
            page = self._workflow_page(state, payload.get('page_id'))
            if page['content_hash'] != selection.get('content_hash'):
                raise ValueError('Selected workflow source material changed')
            if payload.get('node_id') != page['node_id']:
                raise ValueError('Workflow checkpoint node differs from actual page material')
        if kind == "workflow_advance":
            if flow.get("read_page") != payload.get("page_id"):
                raise ValueError("Read current page/node before advancing")
            # The review-input page tells the parent to write its loops to plan.review_loops.input,
            # and round 56 advanced to delivery-emit with only `output` recorded - so the plan was
            # never independently checked while the run looked finished. Refusing the advance was
            # the obvious way to make that record mandatory, and it was tried: five contract tests
            # in tests/test_internal_goal.py walk a workflow to completion with no review loops,
            # and they are the project's own statement that the walk completes without them. The
            # requirement stays advice in the guide, and the gap is reported rather than forced.
            sources = payload.get("source_tool_call_ids", []) or []
            observations = {json.loads(row['payload_json']).get('tool_call_id'): (row['seq'], json.loads(row['payload_json'])) for row in
                con.execute("SELECT seq,payload_json FROM events WHERE mission_id=? AND kind='tool_observed'", (state['mission_id'],))}
            # An empty citation list is not an error. Demanding observed ids to turn a page
            # turned an ordinary multi-page task into a gate over the main model's work: a
            # recorded arm called next() on the page it had just read, exactly as the hint
            # said, was refused for citing nothing, and then wrote the artifact instead.
            # The rule is that a citation must be real when one is given - an invented id is
            # refused - not that the main model owes the runtime a receipt to keep working.
            unknown = [s for s in sources if not isinstance(s, str) or s not in observations]
            used_so_far = {s for page in flow.get("completed_pages", []) for s in page.get("source_tool_call_ids", [])}

            def _usable():
                """Ids this advance would actually accept, newest last.

                The refusals below used to name raw recent ids, failed and bookkeeping ones
                included, so a caller that followed the advice picked one that was refused for a
                different reason and stopped: round 58 sat on `design-plan` reporting only that
                the id it had was a failed observation. An id list is advice, and advice that
                names the wrong ids is worse than none.
                """
                return sorted(cid for cid, (_seq, event) in observations.items()
                              if cid and cid not in used_so_far
                              and not event.get('observed_failed')
                              and not event.get('observed_bookkeeping')
                              and not str(event.get('tool_name', '')).startswith('ctt_')
                              and not _current_task_bookkeeping(event, state, self.bundle_root))

            if unknown:
                usable = _usable()[-5:]
                raise ValueError(
                    'Workflow advance requires actual observed source IDs when any are given: '
                    'page %r cited %r, which this mission never observed. Usable ids from this '
                    'mission, if any, are: %s. Cite ids produced by this page\'s own work, or '
                    'advance with no citations at all.'
                    % (payload.get('page_id'), unknown, ', '.join(usable) or 'none yet'))
            used = {s for page in flow.get("completed_pages", []) for s in page.get("source_tool_call_ids", [])}
            if any(s in used for s in sources):
                usable = _usable()[-5:]
                raise ValueError(
                    'Observed workflow completion source already used by an earlier page: %s. '
                    'One observation clears one page, so cite a different id from this page\'s own '
                    'work - usable ids, if any, are: %s - or advance with no citations at all.'
                    % (', '.join(s for s in sources if s in used), ', '.join(usable) or 'none yet'))
            last_advance = con.execute("SELECT COALESCE(MAX(seq),0) FROM events WHERE mission_id=? AND kind='workflow_advance'", (state['mission_id'],)).fetchone()[0]
            reads = [row['seq'] for row in con.execute("SELECT seq,payload_json FROM events WHERE mission_id=? AND kind='workflow_page_read' AND seq>?", (state['mission_id'], last_advance))
                     if json.loads(row['payload_json']).get('page_id') == payload.get('page_id')]
            read_seq = min(reads) if reads else 0
            # The page's evidence window opens when the previous page completed, not when
            # this page was read. Three recorded arms did the page work first and read the
            # guide afterwards - a natural order for a page whose own instruction is to
            # inspect what you already built - and every one was refused for evidence that
            # was inside its page but older than the read. Ordering inside one page is the
            # session's business; what must not happen is evidence reused from an earlier
            # page, which the `used` check below still refuses.
            window_start = last_advance
            for source in sources:
                seq, observed = observations[source]
                if (str(observed.get('tool_name', '')).startswith('ctt_') or
                        observed.get('observed_bookkeeping') or
                        _current_task_bookkeeping(observed, state, self.bundle_root)):
                    raise ValueError('Workflow bookkeeping is not observed page work')
                if observed.get('observed_failed'):
                    usable = _usable()[-5:]
                    raise ValueError(
                        'Failed observations cannot complete the current workflow page: %r is '
                        'recorded as failed. Usable ids, if any, are: %s. Cite one of those, or '
                        'advance with no citations at all - an empty list is not an error.'
                        % (source, ', '.join(usable) or 'none yet'))
                if not read_seq:
                    raise ValueError(
                        'Workflow completion evidence needs the current page to be read first: '
                        'page %r has no page read in this window. Call '
                        'ctt_workflow(action="page") for it, then advance.'
                        % (payload.get('page_id'),))
                if seq <= window_start:
                    raise ValueError(
                        'Workflow completion evidence must come from this page: page %r '
                        'started at event %s but source %r was observed at event %s, before '
                        'the page began. Use an observation made while working this page; the '
                        'most recent are in ctt_task(action="status")'
                        '.state.observations.items.'
                        % (payload.get('page_id'), window_start, source, seq))
            successors = page['next']
            following = payload.get('next_page')
            if (successors and following not in successors) or (not successors and following is not None):
                raise ValueError('Workflow next_page is not a validated successor or terminal')
        if kind == "workflow_candidate":
            if payload.get('activated') and not activation_commit:
                raise ValueError('Activated candidate requires the source activation commit API')
            if not flow.get("reflection", {}).get("current") or flow["reflection"].get("action") not in ("improve", "create_child", "core_proposal"):
                raise ValueError("Candidate needs current fit assessment authorizing this branch")
            candidate = flow.get("candidate")
            if candidate and not activation_commit:
                raise ValueError("Only one candidate per task is allowed; frozen proposal cannot be replaced")
            if candidate and candidate.get("id") != payload.get("id"):
                raise ValueError("Only one candidate per task is allowed")

    def mark_step(self, mission_id, step, next_action=""):
        step=str(step).replace(chr(92),"/")
        if step not in STEPS:
            raise ValueError(f"unknown step: {step!r} (expected one of {sorted(STEPS)})")
        return self.checkpoint(mission_id, "step", {"step": step, "next_action": next_action},
                               event_key=f"step:{uuid.uuid4().hex}")

    def record_intake(self, mission_id, value):
        features=_policy().task_features(value)
        return self.checkpoint(mission_id,"intake_features",{"features":features,"fingerprint":__import__("hashlib").sha256(_policy().text_of(value).encode()).hexdigest()})

    def route_task(self, mission_id, signals=()):
        state=self.get(mission_id)
        if not state:raise ValueError("Missing task")
        gates=[d for d in _canonical_decision_rows(state.get("decisions",[])) if d.get("step")=="gate"]
        gate=gates[-1] if gates else {}
        result=gate.get("result",{})
        usable=(self._phase_receipt_usable(gate) and gate.get("inference_succeeded") and
                gate.get("decision_valid") and result.get("decision") in ("NEW","CONTINUE") and
                not result.get("needs_review") and
                gate.get("intake_revision",0)==state.get("workflow",{}).get("intake_revision",0))
        # A Decision is advice on how much process the work needs; it is not authority
        # over whether the work may proceed. The branch below already handles a missing
        # or unusable receipt by routing on the main model's own signals and flagging
        # needs_review, so refusing here was a dead end with a working path underneath:
        # a probe that began a task and routed immediately could never reach the router.
        # A Decision is advice about how much process the work needs; it is not authority
        # over whether the work may proceed. The branch below already handles a missing or
        # unusable receipt - it routes on the main model's own signals and flags needs_review
        # - so raising here was a dead end sitting on top of a working path. A caller that
        # began a task and routed without first running `decision` could never reach the
        # router at all.
        _ = usable  # reported on the route below, never a reason to refuse
        old=state.get("workflow",{})
        features=_policy().merge_features(_policy().task_features(state['goal']),old.get('intake_features') or _policy().task_features(state['goal']))
        selected=_policy().select_tier(features,old.get("tier"),
                                    signals if usable else list(signals)+['multi_step'])
        if not usable:
            selected.update(route_source='main_fallback', needs_review=True)
        else:
            selected.update(route_source='decision', needs_review=False)
        return self.checkpoint(mission_id,"workflow_route",{"workflow":selected})

    def close_task(self, mission_id, status, next_action=""):
        if status not in CLOSE_STATUSES:
            raise ValueError(f"status must be one of {sorted(CLOSE_STATUSES)}")
        # checkpoint('close') owns the done gate so no path can bypass it.
        return self.checkpoint(mission_id, "close",
                               {"status": status, "next_action": next_action},
                               event_key=f"close:{uuid.uuid4().hex}")

    def adopt_state(self, mission_id, legacy):
        """Import semantic fields from a legacy/exported JSON blob (DB wins).

        Only evidence/progress/plan/next_action/constraints/boundaries/assumptions
        and verification checks/gaps are merged. Identity, status, route, privacy
        and every tracking/receipt count stay under DB authority.
        """
        if not isinstance(legacy, dict):
            raise ValueError("legacy state must be a JSON object")
        merged = {}
        for field in ADOPT_FIELDS:
            if field in legacy and legacy[field] not in (None, "", [], {}):
                merged[field] = legacy[field]
        ver = legacy.get("verification")
        if isinstance(ver, dict):
            keep = {k: ver[k] for k in ADOPT_VERIFICATION_KEYS if isinstance(ver.get(k), list)}
            if keep:
                merged["verification"] = keep
        payload = redact({"merged": merged, "source": "adopt_state"})
        return self.checkpoint(mission_id, "adopt_state", payload,
                               event_key=f"adopt:{uuid.uuid4().hex}")

    # ---------------------------------------------------------------- inspection
    def journal_count(self, mission_id):
        con = self._connect()
        try:
            return con.execute("SELECT COUNT(*) FROM events WHERE mission_id=?",
                               (mission_id,)).fetchone()[0]
        finally:
            con.close()

    def journal(self, mission_id):
        con = self._connect()
        try:
            rows = con.execute(
                "SELECT seq,mission_id,event_key,kind,payload_json,created_at FROM events "
                "WHERE mission_id=? ORDER BY seq", (mission_id,)).fetchall()
        finally:
            con.close()
        return [dict(r) for r in rows]

    # The goal is module-level so it can be changed without a restart; the registry exposes it
    # because every caller already holds a registry and nothing else would find it.
    goal_progress = staticmethod(lambda state, page=None: goal_progress(state, page))

    def approved_criteria(self, state):
        """Ids the input reviewer approved, or None when it has not ruled on the criteria.

        Exposed here so the workflow service and the close gate read the same set from one
        definition: two implementations of "what was agreed" would eventually disagree, and the
        disagreement would decide whether an artifact counts as done.
        """
        return _approved_criteria(state)

    def stamp_output_review(self, mission_id, payload):
        """The only writer of the output reviewer's grade.

        Deliberately not reachable from a generic checkpoint: the goal reads this record, so
        letting any caller write it would put the grade back in the hands of the run being
        graded. It answers with the state after the stamp so a caller sees the goal it moved.
        """
        if not isinstance(payload, dict):
            raise ValueError('output review payload must be an object')
        rows = []
        for row in payload.get('criteria') or []:
            if not isinstance(row, dict):
                raise ValueError('each graded criterion must be an object')
            cid = ''
            for key in ('criterion_id', 'criterion', 'criteria_id', 'id'):
                val = row.get(key)
                if isinstance(val, str) and val.strip():
                    cid = val.strip()
                    break
            if not cid:
                raise ValueError('a graded criterion must name the criterion it grades')
            verdict = str(row.get('verdict') or '').strip().lower().replace('_', '-')
            # Two spellings for the same three states. The checkpoint is `done-review`, and the
            # live guides say `met` / `failed` / `unverified`; both mean the same thing, and a
            # grade must not be refused over which page taught it the word.
            verdict = {'met': DONE_REVIEW, 'done': DONE_REVIEW, 'pass': DONE_REVIEW,
                       'failed': 'fail', 'unproven': 'unproven',
                       'unverified': 'unproven'}.get(verdict, verdict)
            if verdict not in (DONE_REVIEW, 'fail', 'unproven'):
                raise ValueError(
                    'an output review grades %r as %s, failed or unverified; got %r'
                    % (cid, DONE_REVIEW, row.get('verdict')))
            rows.append({'criterion_id': cid, 'verdict': verdict,
                         'source_tool_call_id': str(row.get('source_tool_call_id') or ''),
                         'evidence': str(row.get('evidence') or '')[:600]})
        reviewer = str(payload.get('reviewer') or '').strip()
        if not reviewer:
            raise ValueError(
                'an output review needs the reviewer identity, so the grade is attributable '
                'to a reviewer rather than to the run that produced the artifact')
        record = {'reviewer': reviewer, 'criteria': rows,
                  'summary': str(payload.get('summary') or '')[:2000],
                  'reviewed_at': _now()}
        return self.checkpoint(mission_id, 'workflow_output_review', record)


def summarize_result(result):
    """Compact observed result into (summary text, source handles). No verdict."""
    handles = {}
    if isinstance(result, dict):
        for key in ("path", "url", "file", "handle", "id", "tool_call_id", "session_id"):
            value = result.get(key)
            if isinstance(value, (str, int)) and str(value):
                handles[key] = str(value)[:200]
        for key in ("status", "ok", "verified", "exit_code", "error", "verified_note"):
            if key in result:
                handles[key] = _scrub(result[key], set())
        text = json.dumps({k: v for k, v in result.items() if k not in handles},
                          ensure_ascii=False, default=str)
    else:
        text = str(result)
    if len(text) > 500:
        text = text[:500] + "..."
    return text, handles

DONE_REVIEW = 'done-review'


def output_review(state):
    """The output reviewer's grade of every criterion, or {} when it has not run.

    One writer, one place. Tier membership and the pass condition live in the plan the main
    model and the input reviewer built; this reader only takes the grade the output reviewer
    wrote against them. Main's own `verification.checks` deliberately does not appear here: a
    run that grades its own artifact records a verdict and calls it done, and that is the one
    failure this split exists to make impossible.
    """
    flow = (state or {}).get('pyramid') or {}
    review = flow.get('output_review') or {}
    return review if isinstance(review, dict) else {}


def _grade_index(review):
    """criterion id -> normalised verdict, from the output reviewer's record.

    Keys are tolerated the way the rest of the state tolerates them: a reviewer that writes
    `criterion` or `id` instead of `criterion_id` still graded a criterion, and dropping it
    over a field name would report an ungraded tier on a graded artifact.
    """
    index = {}
    for row in (review or {}).get('criteria') or []:
        if not isinstance(row, dict):
            continue
        cid = ''
        for key in ('criterion_id', 'criterion', 'criteria_id', 'id'):
            val = row.get(key)
            if isinstance(val, str) and val:
                cid = val
                break
        if not cid:
            continue
        verdict = str(row.get('verdict') or '').strip().lower().replace('_', '-')
        graded = verdict in (DONE_REVIEW, 'pass', 'met', 'done')
        # Last verdict wins, not the first: a reviewer that records fail, the run fixes the
        # artifact, and the reviewer regrades done-review has to be believed. `setdefault` kept
        # the stale fail and reported a fixed criterion as ungraded.
        index[cid] = DONE_REVIEW if graded else (verdict or 'ungraded')
    return index


def goal_progress(state, page=None):
    """The internal goal, stated every turn: pages, then tier 1, then as much depth as holds.

    Three parts, in the order that decides what to do next:

      1. pages - how many of the workflow's pages the run has opened. Distinct pages, so
         re-reading one is not progress. Not a count for its own sake: the guidance on a page
         is the requirement, and a run that skips pages guesses it instead.
      2. tier 1 - every criterion the user's own words made mandatory. The goal is met only
         when the output reviewer has graded every one of them `done-review`.
      3. tiers 2 and 3 - depth. Tier 2 is what the artifact can honestly carry; tier 3 is an
         extension the user has to approve first, so an unapproved tier-3 item is never owed.

    The grade is the reviewer's, never main's self-report. A run whose tier-1 items are
    ungraded has not finished, however finished the artifact looks from inside - and a run
    whose tier 1 is graded may stop, with tiers 2 and 3 named as the reason to keep going
    rather than as a condition it failed.
    """
    flow = (state or {}).get('pyramid') or {}
    selection = flow.get('selection') or {}
    plan = (state or {}).get('plan') or {}
    criteria = [c for c in (plan.get('criteria') or []) if isinstance(c, dict)]

    # Pages: the ids the selection declared. A catalogue that stamps dicts and one that stamps
    # plain strings both arrive here, and reading only one shape silently dropped this leg.
    steps = []
    for step in (selection.get('steps') or []):
        pid = step.get('page_id') if isinstance(step, dict) else step
        if isinstance(pid, str) and pid:
            steps.append(pid)
    seen = []
    for done in (flow.get('completed_pages') or []):
        pid = done.get('page_id') if isinstance(done, dict) else done
        if isinstance(pid, str) and pid:
            seen.append(pid)
    for pid in (flow.get('current_page'), page, flow.get('read_page')):
        if isinstance(pid, str) and pid:
            seen.append(pid)
    opened = [p for p in dict.fromkeys(seen) if p in steps] if steps else list(dict.fromkeys(seen))
    total_pages = len(steps) or None
    # The page leg is "every page of the workflow opened", per the contract asserted in
    # tests/test_internal_goal.py: the cursor only lands on a page the walk has delivered, so
    # `opened` is the right set. Requiring an advance past the final page would leave
    # pages_done False after a complete walk.
    pages_done = bool(total_pages) and len(opened) >= total_pages

    # Advances that named no observed tool call: the page was delivered, the cursor moved past
    # it, and nothing on it was acted on. Counted from completed_pages, which is where each
    # advance is written down; `history` is not populated by this flow at all, so reading it
    # there would have reported zero forever and looked like the problem did not exist.
    pages_advanced_unacted = 0
    for entry in (flow.get('completed_pages') or []):
        if isinstance(entry, dict) and not (entry.get('source_tool_call_ids') or []):
            pages_advanced_unacted += 1

    review = output_review(state)
    graded = _grade_index(review)

    def is_done(item):
        return graded.get(str(item.get('id'))) == DONE_REVIEW

    def tier_of(item):
        return str(item.get('tier') or '').strip()

    t1 = [c for c in criteria if tier_of(c) == '1']
    t2 = [c for c in criteria if tier_of(c) == '2']
    t3 = [c for c in criteria if tier_of(c) == '3']

    # Grades are keyed by criterion id, so two plan rows sharing an id were both satisfied by a
    # single grade - and tier1_complete could be true while a distinct requirement was never
    # graded. Count each id once.
    def _by_id(items):
        unique, ids = [], set()
        for item in items:
            cid = str(item.get('id'))
            if cid in ids:
                continue
            ids.add(cid)
            unique.append(item)
        return unique

    t1, t2, t3 = _by_id(t1), _by_id(t2), _by_id(t3)
    t1_done = [c for c in t1 if is_done(c)]
    t2_done = [c for c in t2 if is_done(c)]
    t3_done = [c for c in t3 if is_done(c)]

    # Tier 1 is the goal. Tier 2 never blocks it: a criterion the artifact cannot honestly
    # carry is still on the list, and a goal that demanded it would trade an honest artifact
    # for a filled checklist. Tier 3 is the user's call, so it is never owed.
    tier1_complete = bool(t1) and len(t1_done) == len(t1)
    goal_met = pages_done and tier1_complete
    out = {
        'index': (steps.index(page) + 1) if page in steps else None,
        'total': total_pages,
        'remaining': steps[steps.index(page) + 1:] if page in steps else [],
        'pages_read': len(opened), 'pages_total': total_pages, 'pages_done': pages_done,
        'open_now': page or (flow.get('current_page') or ''),
        # Whether the page the cursor stands on has already been read. next() delivers the
        # following page's body in the same response and now records the read, so the notice
        # must stop ordering a page() call for text the model is already holding - round34
        # spent a whole extra round-trip per page obeying that order (authority read at
        # 04:53:29, body delivered again at 04:55:40, advance at 04:55:48).
        'open_read': bool(page) and str(page) in opened,
        'tier1': len(t1), 'tier1_met': len(t1_done),
        'tier1_open': [str(c.get('id')) for c in t1 if not is_done(c)][:8],
        'tier1_complete': tier1_complete,
        # How many advances were made without naming a single observed tool call. The page was
        # marked read and nothing on it was acted on. Not a gate - refusing would halt
        # authorized work to enforce a working style - but it was being recorded and then never
        # read by anything, so 34 of 101 measured advances passed a page with an empty source
        # list and no part of the run said so. Surfaced here so the count in the notice matches
        # the count in the event log.
        'pages_advanced_unacted': pages_advanced_unacted,
        'tier2': len(t2), 'tier2_met': len(t2_done),
        'tier2_open': [str(c.get('id')) for c in t2 if not is_done(c)][:8],
        'tier3': len(t3), 'tier3_met': len(t3_done),
        'criteria': len(criteria),
        'reviewer': str(review.get('reviewer') or ''),
        'reviewed_at': str(review.get('reviewed_at') or ''),
        'goal_met': goal_met,
        'goal': ('met' if goal_met else
                 'pages %d/%s, tier-1 %d/%d graded done-review, tier-2 %d/%d'
                 % (len(opened), total_pages or '?', len(t1_done), len(t1),
                    len(t2_done), len(t2))),
    }
    if goal_met:
        out['trigger'] = (
            'Tier 1 is complete, so you are allowed to stop the task here. Stopping is '
            'permitted, not preferred: tier 2 is what lifts this from adequate to good, and '
            'tier 3 is available if the user approved it. Do as much of tier 2 and 3 as the '
            'artifact can honestly carry - a criterion you cannot prove stays unproven rather '
            'than claimed, because maximising them means proving more, never asserting more.')
    else:
        missing_pages = max(0, (total_pages or 0) - len(opened))
        # Say only what is actually outstanding. Telling a run to go read pages it has already
        # read is the same defect as a page count that never says what is owed: the instruction
        # stops matching the state, so the run stops trusting it.
        unruled = _unruled_exam(state)
        if missing_pages:
            owed = ('%d of %d pages unread - read them before anything else, because a skipped '
                    'page means guessing the requirement it states'
                    % (missing_pages, total_pages))
        elif unruled:
            # Pages first, then the exam: a review cannot rule on criteria until the pages that
            # state the requirements have been read. A test that asserts the unread-pages wording
            # caught this ordering when the branch sat above the page count - the notice is read
            # as a sequence, so its sequence has to be the real one.
            #
            # The walk can pass review-input without recording what that review decided, and the
            # close gate then refuses - correctly, but only at the end, when the budget that would
            # have paid for the review is already spent. Measured: round 67's first arm reached
            # build-write with five pages done and plan.review_loops empty, and round 61's arm
            # finished its walk with no input review recorded at all.
            owed = ('the input review has not ruled on the %d committed criteria, so the plan is '
                    'still the run marking its own paper: record its criteria_review under '
                    'plan.review_loops.input - the criteria it accepts, and what it dropped or '
                    'added - because close refuses until it does'
                    % len(unruled))
        elif out['tier1_open']:
            owed = ('every page is read, so what remains is the grading: tier-1 still ungraded: '
                    + ', '.join(out['tier1_open']))
        else:
            owed = 'no tier-1 criterion has been graded yet'
        out['trigger'] = (
            'You have not completed this task: %s. Get every tier-1 criterion graded %s by the '
            'output reviewer - Tier 1 is the floor, and nothing else counts as done until it is '
            'met.' % (owed, DONE_REVIEW))
        # A nudge that only names the shortfall is re-read as advice and narrated back; the
        # literal call is what a stopped run acts on. It names the page the run stands on,
        # because an advance names where you are, never where you are going.
        # A nudge that only names the shortfall is re-read as advice and narrated back; the
        # literal call is what a stopped run acts on. It names the page the run stands on,
        # because an advance names where you are, never where you are going. The action differs
        # by whether the body is already in hand: telling a run to page() a page next() just
        # delivered made round34 fetch every page twice (authority at 04:53:29, the same bytes
        # again at 04:55:40).
        if page:
            if out.get('open_read'):
                out['trigger'] = (
                    'Next call, exactly: ctt_workflow(action="next", page_id=%r, '
                    'source_tool_call_ids=<ids from '
                    'ctt_task(action="status").state.observations>). %s'
                    % (page, out['trigger']))
            else:
                out['trigger'] = (
                    'Next call, exactly: ctt_workflow(action="page", page_id=%r) then '
                    'ctt_workflow(action="next", page_id=%r, source_tool_call_ids=<ids from '
                    'ctt_task(action="status").state.observations>). %s'
                    % (page, page, out['trigger']))
    return out


def open_page_note(workflow, page, selection_hash='', progress=None):
    """What a tool result says when a workflow page is still open.

    Lives here, not in the shim, because the wording is the lever: this text has twice
    changed what a run does, and a shim change costs a restart. A page is read, not
    skipped - and clearing it is how it gets read.

    ``progress`` carries the internal goal. A bare count told a run where it was and never what
    it still owed, so reading one page and writing the artifact looked finished from inside. The
    note now states what remains, in priority order: pages left to open, tier-1 criteria with no
    verdict yet, then the tier-2 criteria still open. Once the goal is met the note stops naming
    further calls instead of sounding an alarm that is already answered.
    """
    where = ''
    goal_met = False
    if isinstance(progress, dict) and progress:
        index, total = progress.get('index'), progress.get('total')
        goal_met = bool(progress.get('goal_met'))
        bits = []
        if index and total:
            bits.append('page %d of %d' % (index, total))
        remaining = progress.get('remaining') or []
        if remaining:
            bits.append('still to read: ' + ' -> '.join(remaining))
        pages_total = progress.get('pages_total')
        if pages_total:
            unread = max(0, int(pages_total) - int(progress.get('pages_read') or 0))
            if unread:
                bits.append('%d of %d pages not opened yet' % (unread, int(pages_total)))
        t1, t1m = progress.get('tier1', 0), progress.get('tier1_met', 0)
        t2, t2m = progress.get('tier2', 0), progress.get('tier2_met', 0)
        t3, t3m = progress.get('tier3', 0), progress.get('tier3_met', 0)
        if t1:
            bits.append('tier-1 criteria %d of %d graded %s' % (t1m, t1, DONE_REVIEW))
            open1 = progress.get('tier1_open') or []
            if open1:
                bits.append('tier-1 still ungraded: ' + ', '.join(open1))
        if t2:
            bits.append('tier-2 criteria %d of %d graded' % (t2m, t2))
            open2 = progress.get('tier2_open') or []
            if open2:
                bits.append('tier-2 still open: ' + ', '.join(open2))
        if t3:
            bits.append('tier-3 criteria %d of %d graded' % (t3m, t3))
        where = ' ' + '. '.join(b[0].upper() + b[1:] for b in bits) + '.'
        trigger = progress.get('trigger')
        if trigger:
            # A nudge that only names the shortfall reads as advice and gets narrated back; one
            # that opens with the literal call gets acted on. Name the page the run is standing
            # on - an advance names where you are, never where you are going.
            cur = progress.get('open_now') or (flow.get('current_page') if isinstance(flow, dict) else None)
            already = bool(progress.get('open_read'))
            if cur and already:
                # Body in hand: the advance alone finishes this page. No call is emitted here -
                # progress['trigger'] already names it, and printing the same command twice made
                # round34's note 2.7KB of which 200 bytes were the duplicate.
                pass
            elif cur:
                where += (' This page is not read yet, so fetch it before moving on: '
                          'ctt_workflow(action="page", page_id=%r).' % (cur,))
            where += ' ' + trigger
        elif not goal_met:
            where += (' You have not completed this task yet: read the pages this workflow '
                      'still owes you and have the output reviewer grade every tier-1 '
                      'criterion %s. Nothing counts as done while a tier-1 criterion is '
                      'ungraded, however finished the artifact looks.' % DONE_REVIEW)
# The shim supplies 'remaining', not 'next', and derives the next page from either - never
    # claim to be the last page on a guess.
    nxt = None
    if isinstance(progress, dict) and progress:
        nxt = progress.get('next') or (progress.get('remaining') or [None])[0]
    if nxt:
        if progress.get('open_read'):
            move = (" Next page: %r, and this page is already read, so advance: "
                    "ctt_workflow(action=\"next\", page_id=%r, source_tool_call_ids=<ids from "
                    "ctt_task(action=\"status\").state.observations>)."
                    % (nxt, page))
        else:
            move = (" Next page: %r. Clear this one first: ctt_workflow(action=\"page\", page_id=%r), "
                    "then ctt_workflow(action=\"next\", page_id=%r, source_tool_call_ids=<ids copied from "
                    "ctt_task(action=\"status\").state.observations>) - the next page is what follows, so "
                    "an advance names where you are, not where you are going." % (nxt, page, page))
    elif isinstance(progress, dict) and progress:
        if progress.get('open_read'):
            move = (" Last page, already read: ctt_workflow(action=\"next\", page_id=%r, "
                    "source_tool_call_ids=<ids from "
                    "ctt_task(action=\"status\").state.observations>) closes the walk."
                    % (page,))
        else:
            move = (" This is the last page. Nothing follows it: ctt_workflow(action=\"page\", "
                    "page_id=%r) then ctt_workflow(action=\"next\", page_id=%r, source_tool_call_ids=<ids "
                    "copied from ctt_task(action=\"status\").state.observations>) closes the walk."
                    % (page, page))
    else:
        move = (" Clear it, then advance: ctt_workflow(action=\"page\", page_id=%r), then "
                "ctt_workflow(action=\"next\", page_id=%r, source_tool_call_ids=<ids copied from "
                "ctt_task(action=\"status\").state.observations>)."
                % (page, page))
    return (' Workflow %r is open at page %r (selection %s).%s No step is a permission and this page '
            'is read, not skipped.%s Clearing the page is what records what it exists to produce - '
            'the criteria on design-plan, both reviews on the review pages. You can write the '
            'artifact at any point the task needs it, and reading a page after you have written it '
            'is normal: the walk and the artifact move together. What the walk gives you is the '
            'requirements a page states, so the later the read the more of them you already had to '
            'guess. Nothing here blocks you and nothing is withheld for finishing early.'
            ' Write source_tool_call_ids as real ids copied from '
            'ctt_task(action="status").state.observations; a placeholder, or an id this mission never '
            'observed, is rejected and the advance does not happen.'
            ' One thing about the evidence log: when you write a page up in PAGES.md, start its block '
            'with the exact page id and nothing else, so this page gets `## %s` - not the workflow '
            'id, not a guide title, and never a joined form like `creative-asset:authority`. Give a '
            'block only to a page the walk handed you: a file you opened with your own tools is not '
            'a page of the walk and gets no block. The QUOTE has to be a full sentence of at least '
            'fifteen words copied letter for letter out of a section body, after a heading - never '
            'the heading line itself, which is a title and not a sentence. Copy it, do not retype '
            'it - a quote that differs by a single word from the guide is not in the guide. The '
            'few-line summary at the top of a page is the same text you saw in the notice, so '
            'quoting it shows the page was opened, not that it was read. Nothing here is '
            'machine-checked, so a careless quote costs the record, not the run.'
            % (workflow, page, (selection_hash or '')[:12], where, move, page))

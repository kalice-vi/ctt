"""The CTT internal goal: gates first, then a judge that is not the run being judged.

Hermes has this shape in `hermes_cli/goals.py` and a plugin cannot arm it - `plugins_context.py`
exposes no goal or gate registration, `hermes --help` has no goal flag, and the `goals:` config
block holds only `max_turns`. So CTT carries its own, mirroring the mechanism rather than
importing it:

    gates (deterministic shell)  ->  a failing gate short-circuits the judge and its own output
                                     becomes the continuation prompt
    judge (a separate model call) -> one of done | blocked | continue | wait
    judge error                   -> fail-open: continue, with the reason recorded

Two properties matter and both are tested:

**The gate list is text.** `load_gates()` reads a declaration out of a markdown file, so adding or
changing a gate is an edit to markdown and never to this module. The module holds no gate string.

**The run cannot grade itself.** `decide()` takes the judge's verdict as an argument produced by a
different call; the run's own claim is recorded as evidence and can never be the deciding verdict.

Nothing here talks to a model, a file system outside the workspace, or the network. The judge is
injected, which is what makes the failure paths testable at all.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

VERDICTS = ("done", "blocked", "continue", "wait")
DEFAULT_GATE_TIMEOUT = 300
DEFAULT_MAX_CONSECUTIVE_FAILURES = 3
DEFAULT_MAX_TURNS = 40
DEFAULT_MAX_CONSECUTIVE_PARSE_FAILURES = 3
DEFAULT_MAX_CONSECUTIVE_TRANSPORT_FAILURES = 5

# The states a goal can be in. These are Hermes' /goal states, spelled the same way: a goal is
# ACTIVE while it may continue, PAUSED when something outside the work stopped it (the budget ran
# out, the judge is unreachable, the judge ruled it unachievable), DONE when the judge ruled the
# goal achieved, and CLEARED when it was removed. A CTT goal that only knew "met / not met" could
# not tell a run that had finished from one that had quietly stopped being nudged.
STATUSES = ("active", "paused", "done", "cleared")

# `VERDICTS` is what a judge may return. A decision may additionally report that nothing is running
# (`inactive`, `skipped`) or that the goal is parked on a barrier (`waiting`) - those are states of
# the goal, never verdicts about the work, and the judge is not allowed to say them.
DECISION_VERDICTS = VERDICTS + ("waiting", "skipped", "inactive")
GATE_BLOCK_RE = re.compile(r"^```\s*ctt-gates\s*$\n(.*?)^```\s*$", re.M | re.S)
SETTING_BLOCK_RE = re.compile(r"^```\s*ctt-goal-settings\s*$\n(.*?)^```\s*$", re.M | re.S)


@dataclass
class Gate:
    """One deterministic check. `command` is a shell command; exit 0 means it passed."""

    command: str
    timeout_seconds: int = DEFAULT_GATE_TIMEOUT
    name: str = ""

    def to_dict(self) -> dict:
        return {"name": self.name, "command": self.command, "timeout_seconds": self.timeout_seconds}


def load_gates(path: str | Path) -> list[Gate]:
    """Read the gate declarations out of a markdown file.

    The declaration is a fenced block whose lines are `- <name>: <shell command>`; see
    `ctt-goal.md` for the ones this repository declares. `{work}` is substituted with the workspace
    at run time. A file with no block raises rather than
    returning an empty list, because "no gates declared" and "the declaration was not found" must
    not look the same to a caller deciding whether a goal is complete.
    """
    text = Path(path).read_text(encoding="utf-8")
    match = GATE_BLOCK_RE.search(text)
    if not match:
        raise ValueError(
            "no ```ctt-gates block in %s: a goal with no declared gates would close on the judge's "
            "word alone, which is the state the gates exist to prevent" % path)
    gates: list[Gate] = []
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        body = line[1:].strip()
        if not body:
            continue
        name, sep, command = body.partition(":")
        if not sep or not name.strip() or not command.strip():
            raise ValueError(
                "the ```ctt-gates line %r is not `- <name>: <shell command>`. A line without a "
                "name and a command cannot be reported on, and silently running it hides the error."
                % body)
        # `timeout_seconds=60` may follow the command. ctt-goal.md claimed this was possible while
        # no parser read it, which a reviewer caught: a documented option that does not exist is
        # worse than no option, because it is read as true.
        timeout = DEFAULT_GATE_TIMEOUT
        if " | timeout_seconds=" in command:
            command, _, tail = command.partition(" | timeout_seconds=")
            timeout = int(tail.strip())
        gates.append(Gate(name=name.strip(), command=command.strip(), timeout_seconds=timeout))
    if not gates:
        raise ValueError("the ```ctt-gates block in %s declares no gates" % path)
    return gates


def load_settings(path: str | Path) -> dict:
    """Read the scalar settings out of the declaration.

    A block of `key = value` lines. These exist because a threshold that lives only in a Python
    default is not a threshold a reader can change. An absent block yields no overrides rather than
    an error - settings are optional, gates are not.
    """
    text = Path(path).read_text(encoding="utf-8")
    match = SETTING_BLOCK_RE.search(text)
    if not match:
        return {}
    settings: dict = {}
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not key:
            continue
        settings[key] = int(value) if re.fullmatch(r"[+-]?\d+", value) else value
    return settings


def run_gate(gate: Gate, work: str | Path = ".", run: Callable = subprocess.run) -> tuple[bool, int, str]:
    """Run one gate. Returns `(passed, exit_code, output_tail)`.

    The tail is what a failing gate contributes to the continuation prompt, so it is bounded but
    never empty when the command said something.
    """
    # {repo} is the plugin root, which is where the gate scripts live. Without it a declaration has
    # to hard-code an absolute path, and a gate that names a script relatively is resolved against
    # the workspace - so it fails with "can't open file" and looks like a broken check rather than
    # a broken declaration. Found by running the real declaration against a real mission.
    repo_root = Path(__file__).resolve().parent
    # Running the declaration through a shell was the whole class of hole: a substituted value could
    # become a second command, a pipe or a redirect, and quoting only narrowed it.
    #
    # The declaration is split into an argv list FIRST, and only then are {work} and {repo}
    # substituted into it. Splitting after substitution is wrong on Windows: shlex treats the
    # backslash as an escape, so `C:\Users\...\a b` lost its separators and split into five
    # arguments. Parsing first means the path becomes exactly one argument on both platforms.
    argv = shlex.split(gate.command, posix=True)
    if not argv:
        return False, 127, "gate command %r is empty" % gate.command
    for operator in ("|", "||", "&&", ";", ">", ">>", "<", "`"):
        if operator in argv:
            return False, 126, (
                "gate command %r contains the shell operator %r as its own argument. Gates run as an "
                "argv list so a substituted path cannot become a second command."
                % (gate.command, operator))
    argv = [part.replace("{work}", str(work)).replace("{repo}", str(repo_root)) for part in argv]
    command = " ".join(argv)

    # A gate may only run one of the plugin's own shipped scripts, through the interpreter that runs
    # this module. The fifth reader kept #11 failed and was right: refusing a shell is not
    # containment, because a trusted declaration could still name a process that reads ~/.ssh or
    # posts it somewhere. What IS enforceable here, and testable, is that the declaration cannot
    # supply code at all - no `-c`, no interpreter from outside the plugin, no executable other than
    # python, and no script outside this plugin's directory. The declaration then configures gates
    # instead of authoring them, which is the point of the refactor.
    interpreter = Path(argv[0]).name.lower()
    if interpreter not in {"python", "python3", "py", "python.exe", "python3.exe", "py.exe"}:
        return False, 126, (
            "gate command %r starts with %r. A gate may only run through the python interpreter, so "
            "that a declaration configures a gate instead of authoring a process." % (gate.command, argv[0]))
    if any(part in {"-c", "-m"} for part in argv[1:]):
        return False, 126, (
            "gate command %r passes inline code to the interpreter. A gate must name a script file "
            "inside this plugin, so the code it runs is reviewable." % gate.command)
    script = Path(argv[1]) if len(argv) > 1 else None
    if script is None or not script.is_file():
        return False, 126, (
            "gate command %r does not name an existing script file as its first argument." % gate.command)
    try:
        script.resolve().relative_to(repo_root.resolve())
    except ValueError:
        return False, 126, (
            "gate script %s is outside the plugin directory %s. A declaration cannot point a gate at "
            "code the plugin does not ship." % (script, repo_root))
    # The gate runs under scripts/sandboxed_gate.py: an audit hook that refuses reads outside the
    # workspace, the plugin and the standard library, and refuses every route to the network or
    # another process. Refusing a shell was not containment; this is, as far as an in-process
    # boundary can be, and the file says where that boundary stops.
    # Containment, strongest first. The AppContainer is enforced by Windows: no network without a
    # capability, and file access only to the directories granted, which are the workspace and the
    # plugin. If the host cannot create one, the in-process audit hook is the fallback and the tail
    # says so, because a weaker boundary that is not admitted to is worse than a stated one.
    # The AppContainer is available and provable, and it is NOT the default - because it is not
    # reliable. Measured: `check_containment.py` passes, then fails on the very next run with the
    # control probe unable to read its own workspace, and back again. A boundary that runs most of the
    # time is not a boundary; making it the default would trade a security property for an
    # intermittent one and take every gate in a mission down with it.
    #
    # So the default stays the in-process hook, which is deterministic, and the strong mode is one
    # environment variable away for anyone who wants it and can watch it. Criterion 11 stays `failed`
    # until a sandbox here is reliable, and that is recorded rather than papered over.
    mode = os.environ.get("CTT_GATE_CONTAINMENT", "audit").lower()
    env = dict(os.environ)
    env["CTT_GATE_WORK"] = str(work)
    env["CTT_GATE_OUT"] = str(Path(work) / ".ctt-gate-out.txt")
    runner = repo_root / "scripts" / ("sandboxed_gate.py" if mode == "audit" else "appcontainer_gate.py")
    attempt = [argv[0], str(runner)] + argv[1:]
    try:
        proc = run(attempt, shell=False, cwd=str(work), capture_output=True, text=True,
                   timeout=gate.timeout_seconds, env=env)
        combined = ((proc.stdout or "") + (proc.stderr or "")).strip()
        _downgraded = False
    except subprocess.TimeoutExpired:
        return False, 124, "gate timed out after %ds: %s" % (gate.timeout_seconds, command)
    except OSError as exc:                                   # a shell that will not start
        return False, 127, "gate could not start: %s" % exc
    output = ((proc.stdout or "") + (proc.stderr or "")).strip()
    if _downgraded:
        output = ("containment: the AppContainer was unavailable, so this gate ran under the weaker "
                  "in-process hook. " + output).strip()
    # The tail, not the head. An independent reader caught the mismatch: the docstring says the tail
    # is kept because a gate puts its diagnosis last, and the code took the first 3,000 characters -
    # so a long gate output lost exactly the line that said what was wrong.
    if len(output) > 3000:
        return proc.returncode == 0, proc.returncode, "... (truncated) ..." + output[-3000:]
    return proc.returncode == 0, proc.returncode, output


def _decision(status, should_continue: bool, continuation, verdict: str, reason: str,
              message: str) -> dict:
    """One shape for every decision, so a caller never has to ask which keys this one carries."""
    return {"status": status, "should_continue": should_continue, "continuation": continuation,
            "verdict": verdict, "reason": reason, "message": message}


def _judge_transport_error(exc: BaseException) -> bool:
    """A judge that could not be reached is a config problem; a judge that answered nonsense is a
    model problem. They pause with different repairs, so they are counted apart."""
    text = str(exc).lower()
    return any(word in text for word in ("timeout", "timed out", "connection", "unreachable",
                                         "refused", "dns", "401", "403", "402", "429", "500",
                                         "502", "503", "504", "ssl"))


@dataclass
class GoalState:
    """Everything the goal knows, and everything a reader needs to audit a verdict."""

    goal: str
    work: str
    criteria: list[dict] = field(default_factory=list)
    gates: list[Gate] = field(default_factory=list)
    max_consecutive_failures: int = DEFAULT_MAX_CONSECUTIVE_FAILURES
    verdict: Optional[str] = None
    verdict_source: str = ""
    judge_model: str = ""
    consecutive_failures: int = 0
    paused_reason: str = ""
    # Lifecycle. `verdict` says what was decided about the work; `status` says whether the goal is
    # still being worked, and the two are not the same question - a run can be paused with a
    # `continue` verdict, which is exactly what a turn budget produces.
    status: str = "active"
    turns_used: int = 0
    max_turns: int = DEFAULT_MAX_TURNS
    last_verdict: Optional[str] = None
    last_reason: str = ""
    skipped_reason: str = ""
    # Judge failures are counted in two piles: an unparseable reply means the judge model is wrong,
    # a transport error means the config is wrong, and they need different repairs. Hermes splits
    # them for the same reason.
    consecutive_parse_failures: int = 0
    consecutive_transport_failures: int = 0
    # Wait barrier. A parked goal is one that is *not* being nudged: the work it depends on is still
    # running, so poking the model would spend a turn to ask it to wait.
    waiting_on_pid: Optional[int] = None
    waiting_on_session: str = ""
    waiting_until: float = 0.0
    waiting_on_delegations: int = 0
    # CTT's handles (`proc_*`, `call_*`) carry no pid, so the observable barrier is the host's count
    # of live background handles: the host removes a handle when its completion notice arrives, so
    # "still listed" IS "still running". Named apart from Hermes' pid/session barrier because it is
    # a different observation, and pretending otherwise would make the parity claim false.
    waiting_on_handles: int = 0
    waiting_reason: str = ""
    waiting_since: float = 0.0
    history: list[dict] = field(default_factory=list)

    def waiting_dict(self) -> dict:
        """The barrier as a reader sees it - empty dict when nothing is parked."""
        return {"on_pid": self.waiting_on_pid, "on_session": self.waiting_on_session,
                "until": self.waiting_until, "on_delegations": self.waiting_on_delegations,
                "on_handles": self.waiting_on_handles,
                "reason": self.waiting_reason, "since": self.waiting_since}

    def to_dict(self) -> dict:
        return {"goal": self.goal, "work": self.work,
                "criteria_ids": [c.get("id") for c in self.criteria],
                "gates": [g.to_dict() for g in self.gates],
                "verdict": self.verdict, "verdict_source": self.verdict_source,
                "judge_model": self.judge_model,
                "consecutive_failures": self.consecutive_failures,
                "paused_reason": self.paused_reason,
                "status": self.status, "turns_used": self.turns_used, "max_turns": self.max_turns,
                "last_verdict": self.last_verdict, "last_reason": self.last_reason,
                "consecutive_parse_failures": self.consecutive_parse_failures,
                "consecutive_transport_failures": self.consecutive_transport_failures,
                "waiting": self.waiting_dict(),
                "history": self.history}

    def save(self, path: str | Path) -> Path:
        """Write the state where a reader can find it after the process is gone.

        A pause held only in memory is not a pause anyone can audit, because the run that noticed
        it is the run that ends.
        """
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.to_dict(), indent=1, default=str), encoding="utf-8")
        return out

    # ---- surviving the process -----------------------------------------------------------
    #
    # Hermes keeps GoalState per session (`load_goal`/`save_goal`) so a restart resumes the same
    # goal rather than a fresh one. CTT held it in a module dict, which meant every restart reset
    # the turn budget to zero and erased `paused` - a goal paused on its budget came back willing
    # to spend twenty more turns, and nothing in the record showed that it had ever paused. These
    # two methods are the CTT equivalent of that pair.
    def snapshot(self) -> dict:
        """The fields that must survive a restart. A projection of it lands in mission state."""
        return {"status": self.status, "turns_used": self.turns_used, "max_turns": self.max_turns,
                "last_verdict": self.last_verdict, "last_reason": self.last_reason,
                "paused_reason": self.paused_reason, "verdict": self.verdict,
                "verdict_source": self.verdict_source, "judge_model": self.judge_model,
                "consecutive_failures": self.consecutive_failures,
                "consecutive_parse_failures": self.consecutive_parse_failures,
                "consecutive_transport_failures": self.consecutive_transport_failures,
                "waiting": self.waiting_dict()}

    def restore(self, saved: dict | None) -> bool:
        """Take back a snapshot. Returns False when there is nothing usable to restore.

        The gates and criteria are NOT restored from here: they come from the declaration and the
        plan, which are on disk and may have changed. What is restored is the lifecycle - what the
        goal had already spent, what it had already decided, and what it was waiting for.
        """
        if not isinstance(saved, dict) or not saved:
            return False
        if str(saved.get("status") or "") not in STATUSES:
            return False
        self.status = str(saved["status"])
        for field_name in ("turns_used", "max_turns", "consecutive_failures",
                           "consecutive_parse_failures", "consecutive_transport_failures"):
            value = saved.get(field_name)
            if isinstance(value, int) and value >= 0:
                setattr(self, field_name, value)
        for field_name in ("last_verdict", "last_reason", "paused_reason", "verdict",
                           "verdict_source", "judge_model"):
            if isinstance(saved.get(field_name), str):
                setattr(self, field_name, saved[field_name])
        barrier = saved.get("waiting") if isinstance(saved.get("waiting"), dict) else {}
        self.waiting_on_pid = barrier.get("on_pid") if isinstance(barrier.get("on_pid"), int) else None
        self.waiting_on_session = str(barrier.get("on_session") or "")
        self.waiting_until = float(barrier.get("until") or 0.0)
        self.waiting_on_delegations = int(barrier.get("on_delegations") or 0)
        self.waiting_on_handles = int(barrier.get("on_handles") or 0)
        self.waiting_reason = str(barrier.get("reason") or "")
        self.waiting_since = float(barrier.get("since") or 0.0)
        return True





class Goal:
    """Gates before the judge, and a verdict the run does not write."""

    def __init__(self, state: GoalState):
        self.state = state

    # ---- gate phase ---------------------------------------------------------------------
    def check_gates(self) -> Optional[dict]:
        """Run every gate in order. Return a continuation decision on the first failure.

        A failing gate short-circuits the judge: the judge is not called, and the gate's own output
        is what the run is pushed with. That ordering is the whole point - a judge asked about a
        red gate is a judge being asked to overrule a measurement.
        """
        for gate in self.state.gates:
            passed, code, tail = run_gate(gate, self.state.work)
            self.state.history.append({"phase": "gate", "gate": gate.name or gate.command,
                                       "passed": passed, "exit_code": code, "at": time.time()})
            if not passed:
                return {"verdict": "continue", "reason": "gate %r failed" % (gate.name or gate.command),
                        "continuation": tail or ("gate %r exited %d with no output"
                                                 % (gate.name or gate.command, code)),
                        "judge_called": False}
        return None

    # ---- judge phase --------------------------------------------------------------------
    def decide(self, judge: Callable[[GoalState], dict]) -> dict:
        """Gates, then the judge. Never raises because the judge failed.

        `judge` is a separate call - a model other than the run. Its result must carry a `verdict`
        from VERDICTS; anything else, an exception, or a timeout is a failure of the judge, not of
        the work, and is handled by the configured consecutive-failure threshold.
        """
        blocked = self.check_gates()
        if blocked is not None:
            self.state.consecutive_failures = 0
            # A red gate clears any earlier claim of completion.
            #
            # An independent reader found this: a goal that passed its gates and was judged `done`
            # kept `state.verdict == "done"` through a later call whose gate was red - the return
            # value said `continue`, but the persisted state and `to_dict()` still said the work was
            # finished, so any consumer reading the state rather than the return got the opposite of
            # the truth. The distinction this whole module is built on is that a red gate withholds
            # the claim; a claim that outlives its gate is worse than no claim.
            was = self.state.verdict
            if was in ("done", "complete", "completed"):
                self.state.history.append({
                    "phase": "gate", "withdrew": was,
                    "reason": "a gate failed after this verdict was recorded", "at": time.time()})
            self.state.verdict = "continue"
            self.state.verdict_source = "gate"
            return blocked

        try:
            result = judge(self.state) or {}
            verdict = str(result.get("verdict", "")).lower()
            if verdict not in VERDICTS:
                raise ValueError("judge returned %r, not one of %s" % (result.get("verdict"), VERDICTS))
        except Exception as exc:                                  # fail-open, with the reason kept
            self.state.consecutive_failures += 1
            self.state.history.append({"phase": "judge", "error": str(exc), "at": time.time()})
            if self.state.consecutive_failures >= self.state.max_consecutive_failures:
                self.state.paused_reason = (
                    "judge unusable %d times in a row: %s. The goal is paused rather than stopped - "
                    "set auxiliary.ctt_goal_judge in the config or fix the judge, then resume."
                    % (self.state.consecutive_failures, exc))
                return {"verdict": "blocked", "reason": self.state.paused_reason, "judge_called": True}
            return {"verdict": "continue", "judge_called": True,
                    "reason": "judge failed (%s); continuing, failure %d of %d"
                              % (exc, self.state.consecutive_failures,
                                 self.state.max_consecutive_failures),
                    "continuation": "the judge could not be consulted; take the next concrete step "
                                    "toward the goal and do not claim completion"}

        self.state.consecutive_failures = 0
        self.state.verdict = verdict
        self.state.verdict_source = "judge"
        self.state.judge_model = str(result.get("model", ""))
        self.state.history.append({"phase": "judge", "verdict": verdict,
                                   "reason": str(result.get("reason", ""))[:500], "at": time.time()})
        return {"verdict": verdict, "reason": str(result.get("reason", "")), "judge_called": True,
                "continuation": str(result.get("continuation", "")) if verdict == "continue" else ""}

    # ---- lifecycle: the states Hermes' /goal reports, and when each one is entered ------
    def is_waiting(self, *, background: list | None = None, active_delegations: int = 0,
                   active_handles: int | None = None) -> bool:
        """True while a barrier is set and unsatisfied. Satisfied barriers are cleared here.
        Lazy auto-clear, like Hermes: the barrier is dropped the moment the thing it named is gone,
        so nothing has to run a timer to notice. A delegation barrier lifts as soon as the batch
        count drops - the batch returning IS the event, and waiting for a clock to agree wastes
        turns that the work has already earned back.
        """
        s = self.state
        if s.waiting_on_handles or s.waiting_on_delegations:
            if active_handles is not None:
                s.waiting_on_handles = max(0, int(active_handles))
            s.waiting_on_delegations = max(0, int(active_delegations))
            if not (s.waiting_on_delegations or s.waiting_on_handles) and not s.waiting_until:
                self._unpark("the work it waited on returned")
                return False
        if s.waiting_until and time.time() >= s.waiting_until:
            self._unpark("deadline passed")
            return False
        if s.waiting_on_pid is not None and background is not None:
            alive = any(int(p.get("pid", -1)) == int(s.waiting_on_pid) for p in background)
            if not alive:
                self._unpark("process exited")
                return False
        return bool(s.waiting_on_delegations or s.waiting_on_handles or s.waiting_until
                    or s.waiting_on_pid is not None or s.waiting_on_session)

    def _unpark(self, why: str) -> None:
        s = self.state
        s.history.append({"phase": "unwait", "why": why, "at": time.time()})
        s.waiting_on_pid, s.waiting_on_session, s.waiting_until = None, "", 0.0
        s.waiting_on_delegations, s.waiting_on_handles, s.waiting_reason = 0, 0, ""

    def park(self, reason: str, *, pid: int | None = None, session: str = "", until: float = 0.0,
             delegations: int = 0, handles: int = 0) -> None:
        """Set the barrier. Parked is not paused: the goal is still active and will resume itself."""
        s = self.state
        s.waiting_reason, s.waiting_since = reason, time.time()
        s.waiting_on_pid, s.waiting_on_session, s.waiting_until = pid, session, until
        s.waiting_on_delegations = max(delegations, s.waiting_on_delegations)
        s.waiting_on_handles = max(handles, s.waiting_on_handles)
        s.history.append({"phase": "wait", "on": reason, "at": time.time()})

    def _waiting_decision(self) -> dict:
        s = self.state
        if s.waiting_on_session:
            tgt = "session %s" % s.waiting_on_session
        elif s.waiting_on_pid is not None:
            tgt = "pid %s" % s.waiting_on_pid
        elif s.waiting_until:
            tgt = "%ds remaining" % max(0, int(s.waiting_until - time.time()))
        elif s.waiting_on_delegations:
            tgt = "%d delegation(s)" % s.waiting_on_delegations
        else:
            tgt = "%d live handle(s)" % s.waiting_on_handles
        reason = s.waiting_reason or tgt
        return _decision("active", False, None, "waiting", reason,
                         "\u23f3 Goal parked - waiting on %s: %s" % (tgt, reason))

    def _pause_decision(self, paused_reason: str, verdict: str, reason: str, message: str) -> dict:
        s = self.state
        s.status, s.paused_reason = "paused", paused_reason
        s.last_verdict, s.last_reason = verdict, reason
        s.history.append({"phase": "pause", "reason": paused_reason, "at": time.time()})
        return _decision("paused", False, None, verdict, reason, message)

    def _budget_pause(self, verdict: str, reason: str, note: str = "") -> dict:
        s = self.state
        return self._pause_decision(
            "turn budget exhausted (%d/%d)" % (s.turns_used, s.max_turns), verdict, reason,
            "\u23f8 Goal paused - %d/%d turns used%s." % (s.turns_used, s.max_turns, note))

    def resume(self, reason: str = "") -> None:
        s = self.state
        s.status, s.paused_reason, s.turns_used = "active", "", 0
        self._unpark("resumed")
        s.history.append({"phase": "resume", "reason": reason, "at": time.time()})

    def clear(self) -> None:
        s = self.state
        s.status = "cleared"
        s.history.append({"phase": "clear", "at": time.time()})

    def mark_done(self, reason: str) -> None:
        s = self.state
        s.status, s.last_verdict, s.last_reason = "done", "done", reason
        s.history.append({"phase": "done", "reason": reason, "at": time.time()})

    def evaluate_after_turn(self, judge: Callable[[GoalState], dict], *,
                            background: list | None = None, active_delegations: int = 0,
                            active_handles: int | None = None) -> dict:
        """The whole decision, in Hermes' order. Same steps, same order, same outcome names.

        Order matters and is not arbitrary:
          1. an inactive goal decides nothing;
          2. a parked goal quiesces WITHOUT burning a turn - the work it waits on is the progress;
          3. the turn is counted (a continuation costs the same as a user prompt);
          4. gates run BEFORE the judge, because a red gate is deterministic evidence that the goal
             is not done, and a judge asked about a red gate is a judge asked to overrule a
             measurement;
          5. blocked is NOT done: the judge ruling the goal unachievable pauses it so the reason is
             visible and can be re-scoped, instead of burning turns or waving it through;
          6. unusable judges pause by their own kind (transport vs parse);
          7. the budget pauses;
          8. only then does the goal continue.
        """
        s = self.state
        if s.status != "active":
            return _decision(s.status, False, None, "inactive",
                             "goal is %s" % s.status, "")
        if self.is_waiting(background=background, active_delegations=active_delegations,
                           active_handles=active_handles):
            return self._waiting_decision()

        s.turns_used += 1
        red = self.check_gates()
        if red is not None:
            s.last_verdict, s.last_reason = "continue", red.get("reason", "")
            if s.turns_used >= s.max_turns:
                return self._budget_pause("continue", red.get("reason", ""),
                                          note=" (a gate is still failing)")
            return {"verdict": "continue", "status": "active", "should_continue": True,
                    "continuation": red.get("continuation", ""), "judge_called": False,
                    "reason": red.get("reason", ""), "message": "gate failed: %s"
                              % red.get("reason", "")}

        try:
            result = judge(s) or {}
            verdict = str(result.get("verdict", "")).lower()
            transport_failed = False
            if verdict not in VERDICTS:
                raise ValueError("judge returned %r, not one of %s" % (result.get("verdict"),
                                                                       list(VERDICTS)))
        except Exception as exc:
            verdict, transport_failed = "", _judge_transport_error(exc)
            reason = str(exc)
            s.consecutive_parse_failures = 0 if transport_failed else s.consecutive_parse_failures + 1
            s.consecutive_transport_failures = s.consecutive_transport_failures + 1 if transport_failed else 0
            s.last_verdict, s.last_reason = "continue", reason
            s.history.append({"phase": "judge", "error": reason, "transport": transport_failed,
                              "at": time.time()})
            if s.consecutive_transport_failures >= DEFAULT_MAX_CONSECUTIVE_TRANSPORT_FAILURES:
                return self._pause_decision(
                    "judge unreachable %d turns in a row: %s" % (s.consecutive_transport_failures, reason),
                    "continue", reason,
                    "\u23f8 Goal paused - the judge returned transport errors %d turns running. "
                    "Point the CTT judge at a reachable model, then resume."
                    % s.consecutive_transport_failures)
            if s.consecutive_parse_failures >= DEFAULT_MAX_CONSECUTIVE_PARSE_FAILURES:
                return self._pause_decision(
                    "judge unusable %d turns in a row: %s" % (s.consecutive_parse_failures, reason),
                    "continue", reason,
                    "\u23f8 Goal paused - the judge is not returning a usable verdict. "
                    "Point the CTT judge at a stricter model, then resume.")
            if s.turns_used >= s.max_turns:
                return self._budget_pause("continue", reason)
            return _decision("active", True, "", "continue", reason,
                             "judge failed (%s); continuing, attempt %d of %d"
                             % (reason, s.consecutive_parse_failures
                                or s.consecutive_transport_failures,
                                s.max_consecutive_failures))

        s.consecutive_failures = 0
        s.consecutive_parse_failures = s.consecutive_transport_failures = 0
        s.last_verdict, s.last_reason = verdict, str(result.get("reason", ""))
        s.history.append({"phase": "judge", "verdict": verdict, "reason": s.last_reason[:500],
                          "at": time.time()})

        if verdict == "wait":
            park = result.get("wait") or {}
            if park:
                self.park(str(result.get("reason", "judge called for a wait")),
                          pid=park.get("pid"), session=str(park.get("session_id") or ""),
                          until=float(park.get("until") or 0.0),
                          delegations=int(park.get("delegations") or active_delegations))
                return self._waiting_decision()
        if verdict == "blocked":
            return self._pause_decision(
                "judged unachievable: %s" % s.last_reason, "blocked", s.last_reason,
                "\U0001f6ab Goal judged unachievable - paused: %s. Re-scope the goal or resume with "
                "a sharper statement." % s.last_reason)
        if verdict == "done":
            self.mark_done(s.last_reason)
            return _decision("done", False, None, "done", s.last_reason,
                             "\u2713 Goal achieved: %s" % s.last_reason)
        if s.turns_used >= s.max_turns:
            return self._budget_pause("continue", s.last_reason)
        return _decision("active", True, str(result.get("continuation", "")), "continue",
                         s.last_reason,
                         "\u21bb Continuing toward goal (%d/%d): %s"
                         % (s.turns_used, s.max_turns, s.last_reason))

    # ---- what the run may and may not say ------------------------------------------------
    def claim_complete(self, claimed_by: str) -> dict:
        """Record the run's own claim. It is evidence and never the deciding verdict.

        A goal that let this decide would be the author grading the paper, which is the defect the
        whole mechanism exists to remove.
        """
        self.state.history.append({"phase": "claim", "claimed_by": claimed_by, "at": time.time()})
        return {"recorded": True, "deciding": False,
                "note": "the run's claim is evidence; only the judge's verdict decides completion"}

    def save(self, path: str | Path) -> Path:
        """The goal writes its own state; a caller holding a Goal should not reach into it."""
        return self.state.save(path)

    def to_dict(self) -> dict:
        """One source for the serialized shape: the state owns it, the goal delegates."""
        return self.state.to_dict()


def arm(goal: str, work: str | Path, criteria: list[dict], declaration: str | Path,
        max_consecutive_failures: int | None = None) -> Goal:
    """Activate the goal at mission entry.

    Called when a CTT mission starts - not by a command the user has to remember - which is what
    "the internal goal activates while a mission runs" has to mean if it is to mean anything.
    """
    settings = load_settings(declaration)
    threshold = max_consecutive_failures
    if threshold is None:
        threshold = int(settings.get("max_consecutive_failures",
                                     DEFAULT_MAX_CONSECUTIVE_FAILURES))
    return Goal(GoalState(goal=goal, work=str(work), criteria=list(criteria),
                          gates=load_gates(declaration),
                          max_consecutive_failures=threshold))


if __name__ == "__main__":                                    # a small, honest smoke test
    import sys
    work = sys.argv[1] if len(sys.argv) > 1 else "."
    decl = sys.argv[2] if len(sys.argv) > 2 else "ctt-goal.md"
    g = arm("smoke", work, [], decl)
    print(json.dumps({"gates": [x.to_dict() for x in g.state.gates]}, indent=1))
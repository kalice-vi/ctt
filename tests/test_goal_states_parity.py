"""The goal's states, checked against the ones Hermes' /goal reports.

Written because CTT's goal used to answer one question - met or not met - and a run that had been
parked, paused on a budget, or ruled unachievable by its own judge all looked the same as a run
that was still working.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ctt_goal import (DEFAULT_MAX_CONSECUTIVE_PARSE_FAILURES, Gate,               # noqa: E402
                      DEFAULT_MAX_CONSECUTIVE_TRANSPORT_FAILURES, DECISION_VERDICTS,
                      STATUSES, VERDICTS, Goal, GoalState)


def _goal(**kw):
    state = GoalState(goal="g", work=".", **kw)
    return Goal(state)


def test_status_vocabulary_is_hermes():
    assert set(STATUSES) == {"active", "paused", "done", "cleared"}
    assert "waiting" in DECISION_VERDICTS and "inactive" in DECISION_VERDICTS
    # a judge may not report a state of the goal, only a verdict about the work
    assert not (set(VERDICTS) & {"waiting", "skipped", "inactive"})


def test_inactive_goal_decides_nothing_and_does_not_burn_a_turn():
    g = _goal()
    g.state.status = "cleared"
    d = g.evaluate_after_turn(lambda s: {"verdict": "continue"})
    assert d["should_continue"] is False and d["status"] == "cleared"
    assert g.state.turns_used == 0


def test_parked_goal_quiesces_without_burning_a_turn():
    g = _goal()
    g.park("waiting on 3 delegations", delegations=3)
    first = g.evaluate_after_turn(lambda s: {"verdict": "continue"}, active_delegations=3)
    second = g.evaluate_after_turn(lambda s: {"verdict": "continue"}, active_delegations=3)
    assert first["verdict"] == "waiting" and second["verdict"] == "waiting"
    assert g.state.turns_used == 0, "a parked goal must not spend turns being told to wait"
    # the batch returning is the event; the barrier lifts on its own
    resumed = g.evaluate_after_turn(lambda s: {"verdict": "continue"}, active_delegations=0)
    assert resumed["should_continue"] is True and g.state.turns_used == 1


def test_a_live_background_handle_parks_without_spending_a_turn():
    """A nudge spends a turn asking the model to wait for something it cannot hurry."""
    g = _goal()
    g.park("2 live background handle(s)", handles=2)
    for _ in range(3):
        d = g.evaluate_after_turn(lambda s: {"verdict": "continue"}, active_handles=2)
        assert d["verdict"] == "waiting" and d["status"] == "active"
    assert g.state.turns_used == 0
    d = g.evaluate_after_turn(lambda s: {"verdict": "continue"}, active_handles=0)
    assert d["should_continue"] is True and g.state.turns_used == 1
    assert g.to_dict()["waiting"]["on_handles"] == 0


def test_gates_run_before_the_judge_and_short_circuit_it():
    """A red gate is a measurement, and a judge asked about it is a judge asked to overrule one."""
    calls = []
    g = _goal()

    def judge(state):
        calls.append(1)
        return {"verdict": "done"}

    probe = "tests/_gate_probe.py"
    g.state.gates = [Gate(name="green", command="python {repo}/%s 0" % probe),
                     Gate(name="red", command="python {repo}/%s 1" % probe)]
    d = g.evaluate_after_turn(judge)
    assert calls == [], "the judge must not be consulted about a red gate"
    assert d["should_continue"] is True and d["judge_called"] is False
    assert "red" in d["reason"]

    # and with every gate green the judge is consulted exactly once
    g.state.gates = [Gate(name="green", command="python {repo}/%s 0" % probe)]
    g.state.turns_used = 0
    d2 = g.evaluate_after_turn(judge)
    assert calls == [1] and d2["status"] == "done"


def test_blocked_is_not_done():
    g = _goal()
    d = g.evaluate_after_turn(lambda s: {"verdict": "blocked", "reason": "impossible as stated"})
    assert d["status"] == "paused" and d["should_continue"] is False
    assert g.state.status == "paused" and g.state.verdict != "done"


def test_done_stops_and_is_recorded():
    g = _goal()
    d = g.evaluate_after_turn(lambda s: {"verdict": "done", "reason": "gate green and judged"})
    assert d["status"] == "done" and d["should_continue"] is False
    assert g.state.status == "done"


def test_unusable_judges_pause_by_kind():
    g = _goal()
    for _ in range(DEFAULT_MAX_CONSECUTIVE_PARSE_FAILURES):
        d = g.evaluate_after_turn(lambda s: {"verdict": "maybe"})
    assert d["status"] == "paused" and "judge" in g.state.paused_reason

    g2 = _goal()
    for _ in range(DEFAULT_MAX_CONSECUTIVE_TRANSPORT_FAILURES):
        def boom(state):
            raise TimeoutError("connection timed out")
        d2 = g2.evaluate_after_turn(boom)
    assert d2["status"] == "paused" and "unreachable" in g2.state.paused_reason
    assert g2.state.consecutive_transport_failures >= DEFAULT_MAX_CONSECUTIVE_TRANSPORT_FAILURES


def test_budget_pauses_and_resume_clears_it():
    g = _goal()
    g.state.max_turns = 2
    g.evaluate_after_turn(lambda s: {"verdict": "continue", "reason": "more to do"})
    d = g.evaluate_after_turn(lambda s: {"verdict": "continue", "reason": "more to do"})
    assert d["status"] == "paused" and "budget" in g.state.paused_reason
    g.resume("user asked")
    assert g.state.status == "active" and g.state.turns_used == 0


def test_continue_increments_turns_and_carries_a_continuation():
    g = _goal()
    d = g.evaluate_after_turn(lambda s: {"verdict": "continue", "reason": "two pages left",
                                         "continuation": "read review-process"})
    assert d["status"] == "active" and d["should_continue"] is True
    assert g.state.turns_used == 1 and d["continuation"] == "read review-process"
    assert "1/20" in d["message"]


def test_a_paused_goal_survives_a_restart_with_its_budget_spent():
    """The audit that found this: CTT held the goal in a module dict, so every restart reset the
    turn budget and erased `paused`. A goal that had stopped on purpose came back with twenty fresh
    turns and no record that it had ever stopped - which is the one state a budget exists to make
    final."""
    first = _goal()
    first.state.max_turns = 2
    first.evaluate_after_turn(lambda s: {"verdict": "continue", "reason": "more to do"})
    decision = first.evaluate_after_turn(lambda s: {"verdict": "continue", "reason": "more to do"})
    assert decision["status"] == "paused" and first.state.turns_used == 2

    # A new process builds a fresh goal from the declaration, then takes its own record back.
    second = _goal()
    assert second.state.status == "active" and second.state.turns_used == 0
    assert second.state.restore(first.state.snapshot()) is True
    assert second.state.status == "paused", "a restart must not quietly un-pause a paused goal"
    assert second.state.turns_used == 2
    assert "budget" in second.state.paused_reason
    # and it stays paused: the next evaluation decides nothing rather than spending a turn
    third = second.evaluate_after_turn(lambda s: {"verdict": "continue"})
    assert third["status"] == "paused" and second.state.turns_used == 2


def test_restore_refuses_a_snapshot_that_is_not_a_goal_state():
    g = _goal()
    for junk in (None, {}, {"status": "invented"}, {"status": None}, [], "paused"):
        assert g.state.restore(junk) is False
    assert g.state.status == "active" and g.state.turns_used == 0


def test_a_parked_barrier_survives_a_restart_and_still_lifts_itself():
    g = _goal()
    g.park("waiting on 2 live handle(s)", handles=2)
    snapshot = g.state.snapshot()
    restarted = _goal()
    assert restarted.state.restore(snapshot) is True
    decision = restarted.evaluate_after_turn(lambda s: {"verdict": "continue"}, active_handles=2)
    assert decision["verdict"] == "waiting" and restarted.state.turns_used == 0
    lifted = restarted.evaluate_after_turn(lambda s: {"verdict": "continue"}, active_handles=0)
    assert lifted["should_continue"] is True and restarted.state.turns_used == 1


def test_serialized_state_carries_every_state_a_reader_needs():
    g = _goal()
    g.park("waiting on pid 42", pid=42)
    d = g.to_dict()
    for key in ("status", "turns_used", "max_turns", "last_verdict", "last_reason",
                "consecutive_parse_failures", "consecutive_transport_failures", "waiting"):
        assert key in d, key
    assert d["waiting"]["on_pid"] == 42

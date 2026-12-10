"""The turn ceiling the tick hands out is the goal's own, not a copy of it.

The tick in `ctt_runtime` wrote `lifecycle['max_turns'] = 20` under the comment
"ctt_goal.DEFAULT_MAX_TURNS, restated where the tick runs". Raising the goal's ceiling then changed
nothing the run could see - round 137 recorded `max_turns 20` after the default had moved to 40 -
because the second copy stayed put. This test moves the goal's value and asks the tick which one it
gives out, so a copy that agrees today but diverges tomorrow fails here instead of in a benchmark.
"""

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _registry_class():
    return importlib.import_module("ctt_runtime").Registry


def _armed_state():
    return {"plan": {"internal_goal": {"armed": True}}, "goal_lifecycle": {}}


def test_the_tick_gives_out_the_goals_ceiling(monkeypatch):
    klass = _registry_class()
    goal = importlib.import_module("ctt_goal")

    monkeypatch.setattr(goal, "DEFAULT_MAX_TURNS", 7)
    instance = klass.__new__(klass)

    out = klass._goal_tick(instance, _armed_state(), "tool_observed")

    assert out["goal_lifecycle"]["max_turns"] == 7, (
        "the tick handed out %r while the goal's own ceiling was 7 - a restated constant"
        % out["goal_lifecycle"]["max_turns"])


def test_the_tick_still_counts_one_turn(monkeypatch):
    klass = _registry_class()
    instance = klass.__new__(klass)
    out = klass._goal_tick(instance, _armed_state(), "tool_observed")
    assert out["goal_lifecycle"]["turns_used"] == 1


def test_bookkeeping_events_are_not_turns():
    klass = _registry_class()
    instance = klass.__new__(klass)
    assert klass._goal_tick(instance, _armed_state(), "state_update") == _armed_state()

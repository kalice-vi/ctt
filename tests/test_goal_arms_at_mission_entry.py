"""The goal arms because the mission entered, not because someone remembered.

Criterion `10-hermes-boundary-and-auto-activation` says two things: the plugin activates its goal
at mission entry, and it does not reach into a Hermes goal facility to do it. The first is checked
here; the second is checked by reading what this module is allowed to import.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import ctt_host  # noqa: E402


class RecordingRegistry:
    def __init__(self):
        self.calls: list[dict] = []

    def checkpoint(self, mission_id, event_key, payload, evidence=""):
        self.calls.append({"mission_id": mission_id, "event_key": event_key, "payload": payload})
        return {"mission_id": mission_id, "checkpoint_version": len(self.calls)}


@pytest.fixture()
def registry(monkeypatch, tmp_path):
    recording = RecordingRegistry()
    monkeypatch.setattr(ctt_host, "registry", lambda: recording)
    monkeypatch.setattr(ctt_host, "root", lambda: tmp_path)
    return recording


def test_entering_a_mission_arms_the_goal(registry):
    """The live path: no opt-in, no action name, no flag - entering is enough."""
    ctt_host._arm_goal({"mission_id": "m-1", "goal": "a goal", "plan": {"criteria": [{"id": "c1"}]}})

    assert registry.calls, "a mission entry recorded no goal"
    arm = registry.calls[-1]
    assert arm["event_key"] == "goal_armed"
    goal = arm["payload"]["plan"]["internal_goal"]
    assert goal["armed"] is True
    assert goal["declaration"] == "ctt-goal.md"
    assert goal["gates"] == ["pages", "tier1", "tiers", "reviewers", "prereg"]


def test_the_gates_come_from_the_declaration_not_from_code(registry):
    """If this list were compiled into the host, criterion 2 would be false in the host instead."""
    ctt_host._arm_goal({"mission_id": "m-2", "goal": "g", "plan": {}})
    armed = registry.calls[-1]["payload"]["plan"]["internal_goal"]["gates"]

    declared = (REPO / "ctt-goal.md").read_text(encoding="utf-8")
    for name in armed:
        assert ("- %s:" % name) in declared


def test_a_goal_that_cannot_arm_is_recorded_and_the_mission_continues(monkeypatch, registry):
    """Silently continuing with no goal is the state the whole mechanism exists to remove."""

    class Broken:
        @staticmethod
        def arm(**kwargs):
            raise ValueError("no ```ctt-gates block in ctt-goal.md")

    monkeypatch.setattr(ctt_host, "load_hot", lambda name: Broken)

    out = ctt_host._arm_goal({"mission_id": "m-3", "goal": "g", "plan": {}})

    assert out is not None, "a failed arm stopped the mission"
    failed = registry.calls[-1]
    assert failed["event_key"] == "goal_arm_failed"
    goal = failed["payload"]["plan"]["internal_goal"]
    assert goal["armed"] is False
    assert "no ```ctt-gates block" in goal["error"]


def test_the_goal_is_armed_at_the_pyramid_enable_site():
    """Static, and it is the part a live test cannot pin: where the call sits.

    A goal armed by a tool the model must remember to call is a goal skipped on exactly the runs
    that needed it, so the call has to be on the entry path itself. It also must not sit inside the
    branch that CREATES the mission - that version armed only missions `pre` made itself, and the
    two behavioural tests below are what caught it.
    """
    source = (REPO / "ctt_host.py").read_text(encoding="utf-8")
    enable = source.index("enable_pyramid(state['mission_id'])")
    window = source[enable:enable + 1200]

    assert "_arm_goal(state)" in window
    # Gated on what the mission has recorded, not on which path created it.
    assert "if not (state.get('plan') or {}).get('internal_goal'):" in window


def test_arming_does_not_depend_on_which_path_created_the_mission():
    """The measured failure, with the real registry: a mission begun by the tool - or carried over
    from an earlier turn - reached `pre` with `current` truthy, so the arm call inside the creation
    branch never ran. 566 live missions in an arm's database, zero `goal_armed` events."""
    import os
    import tempfile
    from unittest.mock import patch

    from test_goal_lifecycle_restart import HostContext

    tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
    try:
        with patch.dict(os.environ, {'HERMES_HOME': tmp.name}):
            ctt_host._GOALS.clear()
            registry = ctt_host.registry()
            # Exactly what ctt_task(action="begin") does: create, record intake, enable pyramid.
            state = registry.ensure('s', 'draw a pelican on a bicycle', 'k-begin')
            registry.record_intake(state['mission_id'], 'draw a pelican on a bicycle')
            registry.enable_pyramid(state['mission_id'])
            assert (registry.get(state['mission_id']).get('plan')
                    or {}).get('internal_goal'), 'enable_pyramid should arm on its own'

            ctx = HostContext()
            ctt_host.register(ctx)
            ctx.hooks['pre_llm_call'](session_id='s', user_message='draw a pelican on a bicycle',
                                      conversation_history=[], is_first_turn=False,
                                      turn_id='t2', task_id='host-s')

            after = registry.get(state['mission_id'])
            goal = (after.get('plan') or {}).get('internal_goal') or {}
            assert goal.get('armed') is True, 'the goal still depends on who created the mission'
            assert 'tier1' in (goal.get('gates') or [])
            assert 'goal_armed' in [e['kind'] for e in registry.journal(state['mission_id'])]
    finally:
        tmp.cleanup()


def test_arming_happens_once_not_on_every_turn():
    """A goal that re-armed each turn would rewrite its own record forever, and each write is an
    event a reader has to wade through."""
    import os
    import tempfile
    from unittest.mock import patch

    from test_goal_lifecycle_restart import HostContext

    tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
    try:
        with patch.dict(os.environ, {'HERMES_HOME': tmp.name}):
            ctt_host._GOALS.clear()
            ctx = HostContext()
            ctt_host.register(ctx)
            for turn in ('t1', 't2', 't3'):
                ctx.hooks['pre_llm_call'](session_id='s', user_message='draw a pelican on a bicycle',
                                          conversation_history=[], is_first_turn=(turn == 't1'),
                                          turn_id=turn, task_id='host-s')
            mid = ctt_host.registry().resolve(session_id='s')['mission_id']
            armed = [e for e in ctt_host.registry().journal(mid) if e['kind'] == 'goal_armed']
            assert len(armed) == 1, 'the goal armed %d times over three turns' % len(armed)
    finally:
        tmp.cleanup()


def test_a_tool_call_arms_the_goal_when_pre_never_ran():
    """The benchmark runs `hermes -z`, where `pre_llm_call` never fires - measured, 0 trace lines
    over a 240 s arm. The mission is therefore created by the first tool call, and a goal armed
    only in `pre` does not exist at all. Tool hooks do fire, so arming happens there too."""
    import os
    import tempfile
    from unittest.mock import patch

    from test_goal_lifecycle_restart import HostContext

    tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
    try:
        with patch.dict(os.environ, {'HERMES_HOME': tmp.name}):
            ctt_host._GOALS.clear()
            ctx = HostContext()
            ctt_host.register(ctx)
            # In a oneshot arm the mission is created by CTT's own first tool call - the service
            # calls ensure() - so stand that up the same way here, then let an ordinary tool call
            # do the arming.
            registry = ctt_host.registry()
            created = registry.ensure('s', 'draw a pelican on a bicycle', 'k-tool')
            assert created, 'no mission to arm'
            ctx.hooks['post_tool_call'](session_id='s', task_id='host-s', tool_name='terminal',
                                        args={'command': 'echo hi'},
                                        result={'output': 'hi', 'exit_code': 0},
                                        tool_call_id='call-1')
            state = ctt_host.registry().resolve(session_id='s')
            assert state, 'the tool call did not create a mission'
            goal = (ctt_host.registry().get(state['mission_id']).get('plan')
                    or {}).get('internal_goal') or {}
            assert goal.get('armed') is True, 'a tool call did not arm the goal'
            assert 'goal_armed' in [e['kind']
                                    for e in ctt_host.registry().journal(state['mission_id'])]
    finally:
        tmp.cleanup()


def test_a_reader_session_does_not_arm_a_goal():
    """A delegated reader answers a question; a goal that nudges it toward a walk of its own is
    the failure the reader boundary exists to prevent."""
    import os
    import tempfile
    from unittest.mock import patch

    from test_goal_lifecycle_restart import HostContext

    tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
    try:
        with patch.dict(os.environ, {'HERMES_HOME': tmp.name}):
            ctt_host._GOALS.clear()
            ctx = HostContext()
            ctt_host.register(ctx)
            registry = ctt_host.registry()
            state = registry.ensure('r', 'review the plan', 'reader-1')
            registry.checkpoint(state['mission_id'], 'delegate_reader',
                                {'reader': True, 'parent_session_id': 'p'},
                                event_key='delegate-reader-v1')
            ctx.hooks['post_tool_call'](session_id='r', task_id=None, tool_name='read_file',
                                        args={'path': 'x'}, result={'content': 'y'},
                                        tool_call_id='call-r')
            goal = (registry.get(state['mission_id']).get('plan') or {}).get('internal_goal')
            assert not goal, 'a delegated reader was armed a goal of its own'
    finally:
        tmp.cleanup()


def test_the_workflow_tool_arms_the_goal_with_no_hook_involved():
    """The arm that actually runs in a benchmark arm: the tool. Hooks are unreliable in oneshot
    sessions (`pre_llm_call` measured at zero calls), but `ctt_workflow` is called by the model,
    so arming there needs no hook to fire at all."""
    import os
    import tempfile
    from unittest.mock import patch

    from test_goal_lifecycle_restart import HostContext

    tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
    try:
        with patch.dict(os.environ, {'HERMES_HOME': tmp.name}):
            ctt_host._GOALS.clear()
            ctx = HostContext()
            ctt_host.register(ctx)
            registry = ctt_host.registry()
            state = registry.ensure('s', 'draw a pelican on a bicycle', 'k-tool')
            registry.record_intake(state['mission_id'], 'draw a pelican on a bicycle')
            registry.enable_pyramid(state['mission_id'])

            # No pre_llm_call, no tool hooks: just the tool the model calls, with the session the
            # mission belongs to (the host passes it the same way).
            ctx.tools['ctt_workflow']({}, session_id='s')
            goal = (registry.get(state['mission_id']).get('plan') or {}).get('internal_goal') or {}
            assert goal.get('armed') is True, 'the workflow tool did not arm the goal'
            assert 'goal_armed' in [e['kind'] for e in registry.journal(state['mission_id'])]
    finally:
        tmp.cleanup()


def test_stop_time_arms_the_goal_when_nothing_else_did():
    """`pre_verify` fires in every arm measured; `pre_llm_call` fires in none. The goal has to be
    armed where the driving happens, the same place Hermes evaluates after a turn."""
    import os
    import tempfile
    from unittest.mock import patch

    from test_goal_lifecycle_restart import HostContext

    tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
    try:
        with patch.dict(os.environ, {'HERMES_HOME': tmp.name}):
            ctt_host._GOALS.clear()
            ctx = HostContext()
            ctt_host.register(ctx)
            registry = ctt_host.registry()
            state = registry.ensure('s', 'draw a pelican on a bicycle', 'k-verify')
            registry.record_intake(state['mission_id'], 'draw a pelican on a bicycle')
            registry.enable_pyramid(state['mission_id'])

            ctx.hooks['pre_verify'](session_id='s', coding=False, attempt=0, changed_paths=[])
            goal = (registry.get(state['mission_id']).get('plan') or {}).get('internal_goal') or {}
            assert goal.get('armed') is True, 'stop time did not arm the goal'
            assert 'goal_armed' in [e['kind'] for e in registry.journal(state['mission_id'])]
    finally:
        tmp.cleanup()


def test_the_plugin_does_not_register_a_hermes_goal():
    """The boundary the user drew: mirror the mechanism, do not use Hermes's goal directly."""
    source = (REPO / "ctt_host.py").read_text(encoding="utf-8") + \
             (REPO / "ctt_goal.py").read_text(encoding="utf-8")

    for forbidden in ("hermes_cli.goals", "from hermes_cli import goals", "register_goal",
                      "goal_command", "import goals"):
        assert forbidden not in source, "the plugin reaches into a Hermes goal facility: %s" % forbidden
    # `_arm_goal` is this plugin's own function; the substring check above must not confuse the
    # two, which the first version of this test did - it failed on its own helper's name.
    assert "def _arm_goal(" in source

def test_the_declaration_is_not_workspace_controlled(tmp_path, monkeypatch):
    """A gate is a shell command. If the run could choose the declaration, it could choose the gate.

    `run_gate` executes with `shell=True`, so the only thing standing between the goal and a gate
    that pipes the workspace somewhere is where the declaration comes from. It comes from the
    plugin's own directory, and this test is what keeps it there.
    """
    seen = {}

    class Recorder:
        @staticmethod
        def arm(**kwargs):
            seen.update(kwargs)

            class _State:
                gates = []
                max_consecutive_failures = 3

            return type("G", (), {"state": _State()})()

    monkeypatch.setattr(ctt_host, "load_hot", lambda name: Recorder)
    monkeypatch.setattr(ctt_host, "registry", lambda: type("R", (), {
        "checkpoint": lambda self, *a, **k: {"ok": True}})())
    monkeypatch.setattr(ctt_host, "root", lambda: tmp_path)

    ctt_host._arm_goal({"mission_id": "m-9", "goal": "g", "plan": {}})

    declaration = Path(seen["declaration"]).resolve()
    assert declaration.parent == Path(ctt_host.__file__).resolve().parent, \
        "the gate declaration is not the plugin's own file"
    assert str(tmp_path.resolve()) not in str(declaration), \
        "the gate declaration can be supplied by the run's workspace"


class TestGoalMovesEveryTurn:
    """A goal that only moves at stop time never moves in a run that ends on its budget.

    Every benchmark arm ends on `timeout` - Hermes never reaches `pre_verify` - so a lifecycle
    advanced only from the stop-time hook reads `turns_used: null` for the whole run. The tick is
    on the turn-signifying events instead, and this pins it.
    """

    def _armed(self):
        import tempfile
        from ctt_runtime import Registry
        registry = Registry(Path(tempfile.mkdtemp()))
        state = registry.ensure('s', 'draw a pelican', 'k-tick')
        registry.record_intake(state['mission_id'], 'draw a pelican')
        registry.enable_pyramid(state['mission_id'])
        return registry, state['mission_id']

    def test_the_turn_count_grows_with_observed_turns(self):
        registry, mid = self._armed()
        assert (registry.get(mid).get('goal_lifecycle') or {}).get('turns_used') is None
        for i in range(3):
            registry.checkpoint(mid, 'tool_observed',
                                {'tool_call_id': 'c-%d' % i, 'tool_name': 'terminal'},
                                event_key='obs-%d' % i)
        lifecycle = registry.get(mid).get('goal_lifecycle') or {}
        assert lifecycle.get('turns_used') == 3
        assert lifecycle.get('status') == 'active'
        assert lifecycle.get('last_verdict') == 'continue'
        assert lifecycle.get('max_turns') == 20
        assert 'pages_read' in (lifecycle.get('progress') or {})

    def test_bookkeeping_events_are_not_turns(self):
        registry, mid = self._armed()
        registry.checkpoint(mid, 'intake_features', {'features': {}}, event_key='f-1')
        registry.checkpoint(mid, 'context_selection', {'selection': 'x'}, event_key='c-1')
        assert (registry.get(mid).get('goal_lifecycle') or {}).get('turns_used') is None

    def test_a_mission_without_a_goal_does_not_get_a_lifecycle(self):
        import tempfile
        from ctt_runtime import Registry
        registry = Registry(Path(tempfile.mkdtemp()))
        state = registry.ensure('s', 'draw a pelican', 'k-nogoal')
        registry.checkpoint(state['mission_id'], 'tool_observed',
                            {'tool_call_id': 'c-1', 'tool_name': 'terminal'},
                            event_key='obs-1')
        assert registry.get(state['mission_id']).get('goal_lifecycle') is None


    def test_a_plan_revision_does_not_disarm_the_goal(self):
        """The plan is revised constantly; whether the goal runs is not part of the plan's bar.

        A live run ended with `turns_used: 12` and `armed: false` because `_plan_state` drops any
        key a revision did not repeat. The goal was working and then stopped being one without a
        single event saying so.
        """
        registry, mid = self._armed()
        registry.checkpoint(mid, 'state_update', {'plan': {
            'frame': ['pelican'], 'core': 'draw a pelican', 'criteria': [],
        }}, event_key='rev-1')
        state = registry.get(mid)
        assert ((state.get('plan') or {}).get('internal_goal') or {}).get('armed') is True

    def test_the_goal_keeps_its_turn_count_across_a_revision(self):
        registry, mid = self._armed()
        registry.checkpoint(mid, 'tool_observed',
                            {'tool_call_id': 'c-1', 'tool_name': 'terminal'}, event_key='obs-a')
        registry.checkpoint(mid, 'state_update', {'plan': {
            'frame': ['pelican'], 'core': 'draw a pelican', 'criteria': [],
        }}, event_key='rev-2')
        registry.checkpoint(mid, 'tool_observed',
                            {'tool_call_id': 'c-2', 'tool_name': 'terminal'}, event_key='obs-b')
        assert (registry.get(mid).get('goal_lifecycle') or {}).get('turns_used') == 2

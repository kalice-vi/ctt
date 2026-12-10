"""A walk records only its own pages as read.

`ctt_workflow(action="page")` stamped whatever string it was handed. A skill reference such as
`references/01-gate.md` was accepted as a walk page and written to `read_page`, so a mission
could report having read a page that no workflow row ever contained - mission m-55ab63fa1e69
did exactly that - while its actual pages went unread.

The fix does not refuse the call. Authority belongs to the main model, and refusing would halt
authorized work to enforce bookkeeping. It declines to stamp the cursor, which is enough for
the record to be honest.
"""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import ctt_runtime  # noqa: E402


PLAN_STEPS = [{"page_id": "authority", "node_id": "authority"},
              {"page_id": "build-write", "node_id": "build-write"},
              {"page_id": "review-output", "node_id": "review-output"}]


def apply(state, kind, payload):
    """Run one journal event through the reducer the runtime uses.

    `_apply_event` is a method on Registry, but the branch under test reads nothing off
    `self`, so a bare instance - no bundle, no data root - drives it exactly as a real run
    does. That is also why this test needs no tmp_path and no fixture ceremony.
    """
    reg = ctt_runtime.Registry.__new__(ctt_runtime.Registry)
    return reg._apply_event(kind, payload, state)


def state_with_plan():
    state = {}
    apply(state, "pyramid_enable", {})
    apply(state, "workflow_composition",
          {"plan": {"steps": PLAN_STEPS}, "selection": {"first_page": "authority"}})
    return state


def test_a_real_page_is_recorded_as_read():
    state = state_with_plan()
    state = apply(state, "workflow_page_read", {"page_id": "authority"})
    assert state["pyramid"]["read_page"] == "authority"


def test_a_skill_reference_is_not_recorded_as_a_walk_page():
    state = state_with_plan()
    state = apply(state, "workflow_page_read", {"page_id": "references/01-gate.md"})
    assert state["pyramid"]["read_page"] is None, (
        "a skill reference was stamped as a walk page; the walk then claims a page it never had")


def test_an_unrelated_string_is_not_recorded():
    state = state_with_plan()
    state = apply(state, "workflow_page_read", {"page_id": "whatever-i-felt-like"})
    assert state["pyramid"]["read_page"] is None


def test_the_call_is_not_refused():
    """Declining to stamp is not an error: the caller still gets a state back."""
    state = state_with_plan()
    out = apply(state, "workflow_page_read", {"page_id": "references/01-gate.md"})
    assert isinstance(out, dict)
    assert "pyramid" in out


def test_reading_a_page_twice_is_still_allowed():
    state = state_with_plan()
    state = apply(state, "workflow_page_read", {"page_id": "build-write"})
    state = apply(state, "workflow_page_read", {"page_id": "build-write"})
    assert state["pyramid"]["read_page"] == "build-write"


def test_a_walk_with_no_recorded_plan_accepts_the_page():
    """Composed walks that never stored a plan keep their previous behaviour.

    Refusing to stamp when the page set is unknown would break legitimate runs where the
    plan is held elsewhere, so the guard only applies when the plan is actually present.
    """
    state = {}
    apply(state, "pyramid_enable", {})
    apply(state, "workflow_page_read", {"page_id": "references/01-gate.md"})
    assert state["pyramid"]["read_page"] == "references/01-gate.md"

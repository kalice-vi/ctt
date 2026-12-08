"""The cursor must move on evidence, not on the model remembering to move it.

Four benchmark rounds ended early for the same reason: the run read a page, did inside a
tool call exactly what that page asked for, and then kept working instead of recording the
advance. The page stayed open, the next page was never read, and the walk ended where the
tool loop stopped. r74 read two of fifteen pages and then wrote `index.html` from page two,
having satisfied `authority` and `contract` in the same breath.

These tests pin the correction: when a page's work is observable as a tool call, the runtime
records the advance itself. They also pin what must NOT move - a bookkeeping call, a page
cleared only by reading, a page whose successor is a branch, and a page already recorded.
"""

import json
import os  # noqa: F401  (kept for the docstring's env note)
import pathlib
import sys
import tempfile

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import ctt_workflow_service as svc  # noqa: E402

# The page graph these assertions describe - research straight into a design row, then the
# reviews, then `delivery` and `delivery-emit` - is `app-development-generic`'s. It used to name
# `creative-asset`, which has never carried `research`, `design-visual` or `delivery`, so three of
# the six parametrised cases asserted a cursor move on a page that workflow does not have and the
# whole file failed on setup rather than on the behaviour it exists to check. `design-2d-game` is
# the nearest neighbour and is still wrong for one case: it routes `research` into
# `research-unavailable` first.
WORKFLOW = "app-development-generic"


@pytest.fixture
def service(monkeypatch):
    """A markdown-catalogue service, scoped to this test.

    The catalogue switch is process-wide, so setting it at import time leaked into every
    other test in the session and turned 19 unrelated tests red. monkeypatch scopes it.
    """
    monkeypatch.setenv("CTT_CATALOG", "markdown")
    data_root = pathlib.Path(tempfile.mkdtemp(prefix="ctt-auto-advance-"))
    s = svc.WorkflowService(data_root=data_root, bundle_root=REPO)
    assert s.catalog_source == "markdown", "these tests describe the markdown catalogue"
    yield s
    s.r = None


class RecordingRuntime:
    """Accepts the advance the service wants to write and reports the resulting cursor."""

    def __init__(self):
        self.base = None
        self.calls = []

    def checkpoint(self, mission_id, kind, payload, event_key=""):
        self.calls.append((kind, payload))
        flow = self.base["pyramid"]
        recorded = list(flow["completed_pages"]) + [dict(payload)]
        return {"mission_id": mission_id,
                "pyramid": dict(flow, completed_pages=recorded,
                                current_page=payload.get("next_page"))}


def state_on(service, page_id, completed=None, plan=None):
    cat = service.catalog
    pages = [s["page_id"] for s in cat._workflow(WORKFLOW)["steps"]]
    return {
        "mission_id": "m-auto-advance-test",
        "plan": dict(plan or {}),
        "pyramid": {
            "required": True,
            "version": 1,
            "selection": {"workflow_id": WORKFLOW, "first_page": pages[0],
                          "content_hash": cat.page(WORKFLOW, None)["content_hash"]},
            "current_page": page_id,
            "read_page": page_id,
            "completed_pages": completed or [],
        },
    }


def observe(service, page_id, tool, completed=None, plan=None):
    runtime = RecordingRuntime()
    state = state_on(service, page_id, completed, plan)
    runtime.base = state
    service.r = runtime
    return service.observe_evidence(state, tool, "call-under-test"), runtime


@pytest.mark.parametrize("page,tool,expected_next", [
    ("research", "web_search", "design-plan"),
    ("design-plan", "write_file", "design-visual"),
    ("build-write", "write_file", "build-verify"),
    # review-visual sits immediately before review-output: its capture is the first input to
    # the artifact review, so it must not run after it.
    ("review-visual", "terminal", "review-output"),
    ("delivery", "ctt_task", "delivery-emit"),
])
def test_work_observed_moves_the_cursor(service, page, tool, expected_next):
    """A page whose work the runtime watched happen does not stay open."""
    advanced, runtime = observe(service, page, tool)
    assert advanced is not None, "%s should advance after %s" % (page, tool)
    assert advanced["pyramid"]["current_page"] == expected_next
    assert [c[0] for c in runtime.calls] == ["workflow_advance"]

    record = advanced["pyramid"]["completed_pages"][-1]
    assert record["page_id"] == page
    assert record["next_page"] == expected_next
    assert record["auto"] == "evidence"
    assert record["source_tool_call_ids"] == ["call-under-test"], (
        "the advance must cite the call that earned it, or it is just an assertion")


@pytest.mark.parametrize("page,loop_key,expected_next", [
    ("review-input", "input", "build-write"),
    ("review-output", "output", "review-process"),
    ("review-process", "*", "delivery"),
])
def test_delegating_a_reviewer_does_not_clear_the_review_page(service, page, loop_key, expected_next):
    """Spawning the reviewer is the beginning of the page's work, not its evidence.

    `delegate_task` used to discharge these pages outright, so the review they exist to obtain
    was never written down and the walk moved on. Mission m-55ab63fa1e69 shows both, one page
    apart: review-input and review-output are in completed_pages while plan.review_loops holds
    only `input` and plan.reviewer is null. Bench round 56 did the same at scale, reaching
    delivery-emit with only `output` recorded.
    """
    advanced, runtime = observe(service, page, "delegate_task")
    assert advanced is None, "%s cleared on the spawn, with no review recorded" % page
    assert runtime.calls == []


@pytest.mark.parametrize("page,loop_key,expected_next", [
    ("review-input", "input", "build-write"),
    ("review-output", "output", "review-process"),
    ("review-process", "*", "delivery"),
])
def test_the_review_page_clears_once_its_loop_is_recorded(service, page, loop_key, expected_next):
    """With the loop written down, the same observed call moves the cursor."""
    key = "process" if loop_key == "*" else loop_key
    plan = {"review_loops": {key: {
        "planned": 1, "ran": 1, "why_stopped": "converged",
        "loops": [{"n": 1, "reviewer": "sa-0-test", "independent": True, "verdict": "FAIL"}]}}}
    advanced, runtime = observe(service, page, "delegate_task", plan=plan)
    assert advanced is not None, "a recorded review still did not clear %s" % page
    assert advanced["pyramid"]["current_page"] == expected_next


@pytest.mark.parametrize("page,tool", [
    ("research", "vision_analyze"),
    ("review-visual", "read_file"),
    ("build-verify", "terminal"),
    ("design-plan", "ctt_task"),
])
def test_a_call_that_is_not_this_pages_evidence_does_not_move(service, page, tool):
    """`ctt_task` is status, inspect and begin as well as checkpoint.

    Counting it would advance a page on a bookkeeping call that produced nothing, so it is
    evidence only on the pages whose whole job is to record something.
    """
    advanced, runtime = observe(service, page, tool)
    assert advanced is None, "%s must not advance on %s" % (page, tool)
    assert runtime.calls == []


@pytest.mark.parametrize("page", ["authority", "contract", "policy",
                                  "design-visual", "design-projection", "marketing"])
def test_reading_only_pages_never_auto_advance(service, page):
    """No tool call discharges a page cleared by reading; the model must record those."""
    assert service.PAGE_EVIDENCE[page] == (), (
        "%s is cleared by reading - inventing evidence for it is worse than leaving it open"
        % page)
    advanced, _ = observe(service, page, "write_file")
    assert advanced is None


def test_a_page_already_recorded_is_not_recorded_twice(service):
    """Advancing twice would skip the page in between."""
    advanced, runtime = observe(service, "research", "web_search",
                                completed=[{"page_id": "research", "next_page": "design-plan"}])
    assert advanced is None
    assert runtime.calls == []


def test_the_last_page_records_that_the_walk_is_complete(service):
    """A bare null cursor reads the same as a lost cursor; the record must say which."""
    advanced, _ = observe(service, "workflow-audit", "ctt_task", completed=[])
    assert advanced is not None
    record = advanced["pyramid"]["completed_pages"][-1]
    assert record["walk_complete"] is True
    assert record["next_page"] is None

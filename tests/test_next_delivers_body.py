"""next() must hand over the following page's body, and must not record a read doing it.

The old suite never noticed because it only checked that the CURSOR moved. It moves either
way. What would regress silently is this: a next() that both advanced and wrote
workflow_page_read would look correct - the following body would be present, walks would
appear to complete - while a model could traverse an entire workflow without any page body
ever reaching it, because every advance would stamp the page it had just jumped to as
already read. That is the self-certifying cursor this change exists to remove.
"""

import pathlib
import sys
import tempfile

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import ctt_workflow_service as svc  # noqa: E402

WORKFLOW = "creative-asset"


class RecordingRuntime:
    """Accepts advances and reports the resulting cursor; records what was written."""

    def __init__(self):
        self.base = None
        self.calls = []

    def checkpoint(self, mission_id, kind, payload, event_key=""):
        self.calls.append((kind, payload))
        flow = self.base["pyramid"]
        recorded = list(flow["completed_pages"]) + [dict(payload)]
        read_page = flow.get("read_page")
        if kind == "workflow_page_read":
            read_page = payload.get("page_id")
        return {"mission_id": mission_id,
                "pyramid": dict(flow, completed_pages=recorded,
                                current_page=payload.get("next_page", flow.get("current_page")),
                                read_page=read_page)}


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setenv("CTT_CATALOG", "markdown")
    root = pathlib.Path(tempfile.mkdtemp(prefix="ctt-next-body-"))
    s = svc.WorkflowService(data_root=root, bundle_root=REPO)
    assert s.catalog_source == "markdown", "these tests describe the markdown catalogue"
    yield s
    s.r = None


def state_on(service, page_id):
    cat = service.catalog
    pages = [s["page_id"] for s in cat._workflow(WORKFLOW)["steps"]]
    return {
        "mission_id": "m-next-body-test",
        "pyramid": {
            "required": True,
            "version": 1,
            "selection": {"workflow_id": WORKFLOW, "first_page": pages[0],
                          "content_hash": cat.page(WORKFLOW, None)["content_hash"]},
            "current_page": page_id,
            "read_page": page_id,
            "completed_pages": [],
        },
    }


def advance(service, page_id):
    runtime = RecordingRuntime()
    state = state_on(service, page_id)
    runtime.base = state
    service.r = runtime
    return service.next(state, {}), runtime


def test_advance_carries_following_page_body(service):
    out, _ = advance(service, "authority")

    assert "following_page" in out, (
        "next() must deliver the following page body in the same response; a second page() "
        "call is exactly the round-trip the model kept skipping")
    follow = out["following_page"]
    assert follow["node"]["guide"].strip(), "the delivered body must not be empty"
    assert follow["node"]["node_id"] == out["current_page"], (
        "the body delivered with the advance must be the page the cursor moved to")


def test_advance_does_not_record_a_read(service):
    out, runtime = advance(service, "authority")

    kinds = [c[0] for c in runtime.calls]
    assert kinds == ["workflow_advance"], (
        "next() wrote %r; it must write only the advance. A workflow_page_read here marks "
        "the following page read in the call that moved the cursor, so a walk could finish "
        "with no body ever delivered" % (kinds,))
    assert out["state"]["pyramid"]["read_page"] == "authority", (
        "the read pointer must stay on the page actually read, not jump to the next one")


def test_advance_without_body_still_advances(service, monkeypatch):
    """If the following body cannot be assembled the advance must still stand.

    Delivery failing must never cost the model its progress - the no-halt rule applies to
    this code too, not only to gates. Break the formatter, not the selection: corrupting
    content_hash trips the pre-existing frozen-selection guard first, which is correct
    behaviour and would test the wrong thing.
    """
    real_view = service._page_view
    calls = {"n": 0}

    def flaky(*a, **kw):
        calls["n"] += 1
        raise RuntimeError("formatter unavailable")

    runtime = RecordingRuntime()
    state = state_on(service, "authority")
    runtime.base = state
    service.r = runtime
    monkeypatch.setattr(service, "_page_view", flaky)

    out = service.next(state, {})

    assert calls["n"] == 1, "the formatter must have been attempted and failed"
    assert out["current_page"], "the cursor must still move"
    assert [c[0] for c in runtime.calls] == ["workflow_advance"]
    service._page_view = real_view


def test_terminal_advance_reports_no_following_page(service):
    cat = service.catalog
    pages = [s["page_id"] for s in cat._workflow(WORKFLOW)["steps"]]
    last = pages[-1]
    out, _ = advance(service, last)

    if out.get("current_page"):
        pytest.skip("last page branches rather than terminating")
    assert "following_page" not in out, (
        "a completed workflow must not report a following page")

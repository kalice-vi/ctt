"""The no-argument entry call must open the page, not offer a choice already made.

Measured reason this file exists: in round 77 the CTT arm searched for the tool,
described its schema twice, never invoked it, then wrote the artifact directly and
declared NONE_OPENED. The tool advertised twelve actions behind one flat description
with nothing required, so the model had to synthesise the protocol instead of being
handed it. The entry point is now the call with no arguments.

The negative assertions matter more than the positive one. `menu` delivering a page body
must not also record a page read, or the cursor certifies itself and a run that never
opened a page would still show one delivered - the failure this change is meant to
expose rather than hide.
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
    """Returns the pyramid untouched and records every checkpoint kind written."""

    def __init__(self, state):
        self.state = state
        self.calls = []

    def get(self, mission_id):
        return self.state

    def checkpoint(self, mission_id, kind, payload, event_key=""):
        self.calls.append((kind, payload))
        return self.state


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setenv("CTT_CATALOG", "markdown")
    root = pathlib.Path(tempfile.mkdtemp(prefix="ctt-menu-entry-"))
    s = svc.WorkflowService(data_root=root, bundle_root=REPO)
    assert s.catalog_source == "markdown", "these tests describe the markdown catalogue"
    yield s
    s.r = None


def state_selected(service, page_id="authority"):
    cat = service.catalog
    pages = [s["page_id"] for s in cat._workflow(WORKFLOW)["steps"]]
    return {
        "mission_id": "m-menu-entry-test",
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


def state_unselected(service):
    return {"mission_id": "m-menu-entry-test",
            "pyramid": {"required": True, "version": 1}}


def test_no_argument_entry_delivers_the_current_page_body(service):
    """A frozen selection has no choice left, so the entry call must hand over the page."""
    state = state_selected(service)
    service.r = RecordingRuntime(state)
    out = service.menu(state, {})

    assert out.get("resumed_from") == "menu", out
    assert out.get("node"), out
    guide = (out.get("node") or {}).get("guide") or ""
    assert len(guide.split()) > 40, (
        "the entry call returned a stub rather than the page: %r" % guide[:120])


def test_no_argument_entry_does_not_record_a_page_read(service):
    """Delivering the body must not stamp the page read; that is the self-certifying cursor."""
    state = state_selected(service)
    runtime = RecordingRuntime(state)
    service.r = runtime
    service.menu(state, {})

    kinds = [k for k, _ in runtime.calls]
    assert "workflow_page_read" not in kinds, (
        "menu wrote %r; delivering a body on the entry call must not mark the page read, "
        "or a run that only looked would report the page delivered" % (kinds,))


def test_no_argument_entry_still_offers_a_menu_before_selection(service):
    """Before any selection the entry call is genuinely a choice and must stay one."""
    state = state_unselected(service)
    service.r = RecordingRuntime(state)
    out = service.menu(state, {})

    assert "menu" in out, out
    assert out.get("options"), "a gate with no options would strand the run"


def test_explicit_menu_on_a_selection_opens_the_page_not_a_frozen_menu(service):
    """An explicit action="menu" must not return a dead menu or a refusal once selected."""
    state = state_selected(service)
    service.r = RecordingRuntime(state)
    out = service.menu(state, {})

    assert out.get("node"), out
    assert "options" not in out, "a selected workflow must not offer choices again"


def test_entry_call_without_a_cursor_opens_the_first_page(service):
    """A selection with no cursor must open the first page, not an empty menu.

    Measured: the first version of this change only opened a page when current_page was
    already set, so a selection lacking the cursor returned `options: []` - the same dead
    end the entry call existed to remove, reached one layer deeper. current_page is the
    cursor; its absence means the walk has not started or has finished, and neither is a
    reason to hand back a menu with nothing in it.
    """
    state = state_selected(service)
    state["pyramid"]["current_page"] = None
    service.r = RecordingRuntime(state)
    out = service.menu(state, {})

    assert out.get("resumed_from") == "menu", out
    assert "options" not in out, "an empty option list is not a menu, it is a dead end"
    node = out.get("node") or {}
    assert node.get("node_id") == state["pyramid"]["selection"]["first_page"], node.get("node_id")
    assert len((node.get("guide") or "").split()) > 40, "opened the page but delivered no text"

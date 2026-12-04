"""A progress review must be possible mid-walk, and must never permit closing.

One property is easy to get right and worthless on its own: that review(level="progress")
returns instead of raising. The property that matters is the negative one - that a partial
walk with a progress review still cannot be closed, still cannot satisfy final fit, and
still cannot overwrite the final review slot. Those are the ways "make review reachable"
could quietly become "make review meaningless", and none of them would show up in a test
that only asserted the call succeeded.
"""

import pathlib
import sys
import tempfile

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import ctt_workflow_service as svc  # noqa: E402

WORKFLOW = "creative-asset"


class Runtime:
    """A runtime that applies events the way ctt_runtime does, and records them."""

    def __init__(self):
        self.base = None
        self.calls = []

    def checkpoint(self, mission_id, kind, payload, event_key=""):
        self.calls.append((kind, payload))
        flow = dict(self.base["pyramid"])
        if kind == "workflow_progress_review":
            trail = list(flow.get("progress_reviews") or [])
            trail.append(dict(payload))
            trail = trail[-10:]
            flow["progress_reviews"] = trail
        elif kind == "workflow_advance":
            flow["completed_pages"] = list(flow.get("completed_pages") or []) + [dict(payload)]
            flow["current_page"] = payload.get("next_page")
            flow["read_page"] = payload.get("next_page")
        return {"mission_id": mission_id, "pyramid": flow, "verification": self.base.get("verification")}

    def redact(self, text):
        return text

    def review_content_hash(self, mission_id, payload):
        import hashlib
        import json
        blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(blob.encode()).hexdigest()

    def verification_fingerprint(self, state):
        return "fp"

    def workflow_completion_fingerprint(self, state):
        return "complete"


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setenv("CTT_CATALOG", "markdown")
    root = pathlib.Path(tempfile.mkdtemp(prefix="ctt-progress-review-"))
    s = svc.WorkflowService(data_root=root, bundle_root=REPO)
    assert s.catalog_source == "markdown"
    yield s
    s.r = None


def mid_walk_state(service, completed=("authority",), pending="contract"):
    cat = service.catalog
    first = cat.page(WORKFLOW, None)
    return {
        "mission_id": "m-progress-review",
        "verification": {},
        "pyramid": {
            "required": True,
            "version": 1,
            "selection": {"workflow_id": WORKFLOW, "first_page": first["page_id"],
                          "revision": first.get("revision", 1),
                          "content_hash": first["content_hash"]},
            "current_page": pending,
            "read_page": pending,
            "completed_pages": [{"page_id": p} for p in completed],
        },
    }


def with_runtime(service, state):
    r = Runtime()
    r.base = state
    service.r = r
    return r


def test_progress_review_runs_mid_walk(service):
    state = mid_walk_state(service)
    r = with_runtime(service, state)

    out = service.review(state, {"payload": {
        "level": "progress", "action": "continue",
        "rationale": "Authority tiers read; scope still matches the brief.",
        "findings": [], "source_tool_call_ids": ["call-1"],
    }})

    assert out["level"] == "progress"
    assert out["close_eligible"] is False, (
        "a mid-walk review must say of itself that it cannot close the mission")
    assert [c[0] for c in r.calls] == ["workflow_progress_review"], (
        "progress review must not write the final workflow_review event")


def test_progress_review_cannot_use_final_actions(service):
    state = mid_walk_state(service)
    with_runtime(service, state)

    with pytest.raises(ValueError, match="final-review action"):
        service.review(state, {"payload": {
            "level": "progress", "action": "keep",
            "rationale": "looks done", "source_tool_call_ids": ["call-1"],
        }})


def test_progress_review_requires_provenance_on_findings(service):
    state = mid_walk_state(service)
    with_runtime(service, state)

    with pytest.raises(ValueError, match="provenance"):
        service.review(state, {"payload": {
            "level": "progress", "action": "revise",
            "rationale": "The tier-2 criteria are vague.",
            "findings": [{"weakness": "vague", "change": "tighten"}],
            "source_tool_call_ids": ["call-1"],
        }})


def test_progress_review_needs_something_done(service):
    state = mid_walk_state(service, completed=())
    with_runtime(service, state)

    with pytest.raises(ValueError, match="at least one completed page"):
        service.review(state, {"payload": {
            "level": "progress", "action": "continue",
            "rationale": "nothing done yet", "source_tool_call_ids": ["call-1"],
        }})


def test_progress_review_does_not_satisfy_final_review(service):
    """The whole point: easier to reach must not mean able to close.

    After a progress review the mission is still mid-walk, so the final review slot must
    still refuse. If this passes while the previous tests pass, the two levels are genuinely
    separate rather than one gate with a friendlier message.
    """
    state = mid_walk_state(service)
    r = with_runtime(service, state)
    after = service.review(state, {"payload": {
        "level": "progress", "action": "continue",
        "rationale": "half way", "source_tool_call_ids": ["call-1"],
    }})["state"]

    r.base = after
    with pytest.raises(ValueError, match="Complete all workflow pages"):
        service.review(after, {"payload": {
            "action": "keep", "rationale": "done",
            "source_tool_call_ids": ["call-1"],
        }})
    assert after["pyramid"].get("review") is None, (
        "a progress review must leave the final review slot empty")


def test_progress_review_survives_a_full_loop(service):
    """Several progress reviews must not grow without bound in state."""
    state = mid_walk_state(service)
    r = with_runtime(service, state)
    for i in range(14):
        out = service.review(state, {"payload": {
            "level": "progress", "action": "continue",
            "rationale": "loop %d" % i, "source_tool_call_ids": ["call-%d" % i],
        }})
        state = out["state"]
        r.base = state

    assert len(state["pyramid"]["progress_reviews"]) <= 10, (
        "the progress review trail is bounded; an unbounded list here would grow the "
        "mission state on every loop")

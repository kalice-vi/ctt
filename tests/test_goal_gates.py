"""The three completion gates, held to the failures they exist to catch.

Each case here is a real failure observed in a run, not a hypothetical:

- the skill arm that read its own render and called that verification;
- the arms that walked 11 of 16 pages and declared themselves partial;
- the reviewer that returned an empty finding list rather than say what it was missing;
- and the general case, a run that grades its own work and writes the grade up as a review.

The gate that matters most is `reviewers`: it accepts a verdict only when the run can cite a
delegation id the host created, because a run cannot invent a directory in the host's delegation
cache. That is what separates "a separate agent looked at this" from "the author said so".
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "goal_gates.py"
LIVE = Path.home() / "AppData/Local/hermes/cache/delegation/live"

CRITERIA = [
    {"id": "pelican-anatomy", "tier": 1},
    {"id": "operates-bike", "tier": 1},
    {"id": "art-direction", "tier": 2},
]


def _gate(which: str, work: Path) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, str(SCRIPT), which, str(work)],
                          capture_output=True, text=True)
    return proc.returncode, (proc.stdout or proc.stderr).strip()


def _reviewers(delegation_in: str, delegation_out: str, grades=None) -> dict:
    return {
        "input": {"delegation_id": delegation_in, "reviewer": "sa-0-b293995a",
                  "criteria_review": {"reviewer": "independent-input-reviewer", "criteria": CRITERIA}},
        "output": {"delegation_id": delegation_out, "reviewer": "sa-0-ffa9251e",
                   "grades": grades if grades is not None else [
                       {"id": "pelican-anatomy", "verdict": "met",
                        "evidence": "render: long bill and attached pouch visible"},
                       {"id": "operates-bike", "verdict": "met",
                        "evidence": "render: wing meets handlebar, feet on pedals"}]},
    }


@pytest.fixture()
def work(tmp_path: Path) -> Path:
    (tmp_path / "WORKFLOW.json").write_text(
        json.dumps({"pages": ["authority", "policy", "design-plan"]}), encoding="utf-8")
    (tmp_path / "walk.json").write_text(
        json.dumps({"read": [{"page": "authority", "tool_call_ids": ["call_x"]}, {"page": "policy", "tool_call_ids": ["call_x"]}, {"page": "design-plan", "tool_call_ids": ["call_x"]}]}), encoding="utf-8")
    return tmp_path


@pytest.fixture()
def live_delegation() -> str:
    """A delegation id that really exists on this host, or skip.

    The gate deliberately refuses ids it cannot resolve, so a test that needs a passing case needs
    a real one. Skipping keeps this honest instead of stubbing out the check that gives it meaning.
    """
    if not LIVE.is_dir():
        pytest.skip("no delegation cache on this host")
    found = [p.name for p in LIVE.iterdir() if p.is_dir()]
    if not found:
        pytest.skip("no live delegation to cite")
    return sorted(found)[-1]


def test_a_workflow_with_no_pages_written_down_is_refused(work: Path):
    (work / "WORKFLOW.json").write_text("{}", encoding="utf-8")

    rc, message = _gate("pages", work)

    assert rc == 1
    assert "no pages found" in message and "WORKFLOW.json" in message


def test_an_unread_page_is_named(work: Path):
    (work / "walk.json").write_text(json.dumps({"read": [{"page": "authority", "tool_call_ids": ["call_x"]}, {"page": "policy", "tool_call_ids": ["call_x"]}]}), encoding="utf-8")

    rc, message = _gate("pages", work)

    assert rc == 1
    assert "1 of 3 pages unread: design-plan" in message


def test_a_complete_walk_passes(work: Path):
    rc, message = _gate("pages", work)

    assert rc == 0
    assert "all 3 pages read" in message


def test_a_self_review_cannot_pass_as_a_review(work: Path):
    """The failure the whole gate exists for: written-up judgement with no separate agent."""
    (work / "reviewers.json").write_text(
        json.dumps(_reviewers("deleg_deadbeef", "deleg_cafe0000")), encoding="utf-8")

    rc, message = _gate("reviewers", work)

    assert rc == 1
    assert "self-review written as if it were a review" in message


def test_two_real_delegations_pass(work: Path, live_delegation: str):
    (work / "reviewers.json").write_text(
        json.dumps(_reviewers(live_delegation, live_delegation)), encoding="utf-8")

    rc, message = _gate("reviewers", work)

    assert rc == 0
    assert "two separate reviewers" in message


def test_a_tier_one_criterion_with_no_verdict_is_named(work: Path, live_delegation: str):
    (work / "reviewers.json").write_text(json.dumps(_reviewers(
        live_delegation, live_delegation, grades=[{"id": "pelican-anatomy", "verdict": "met"}])),
        encoding="utf-8")

    rc, message = _gate("tier1", work)

    assert rc == 1
    assert "1 of 2 Tier 1 criteria have no verdict: operates-bike" in message


def test_unverified_is_not_a_pass(work: Path, live_delegation: str):
    (work / "reviewers.json").write_text(json.dumps(_reviewers(
        live_delegation, live_delegation,
        grades=[{"id": "pelican-anatomy", "verdict": "met"},
                {"id": "operates-bike", "verdict": "unverified"}])), encoding="utf-8")

    rc, message = _gate("tier1", work)

    assert rc == 1
    assert "unverified is not a pass" in message


def test_tier_two_alone_does_not_satisfy_the_floor(work: Path, live_delegation: str):
    """A plan may not drop its only graded criterion behind a Tier 2 one."""
    only_t2 = {"input": {"delegation_id": live_delegation, "reviewer": "sa-0-x",
                         "criteria_review": {"criteria": [{"id": "art-direction", "tier": 2}]}},
               "output": {"delegation_id": live_delegation, "reviewer": "sa-0-y",
                          "grades": [{"id": "art-direction", "verdict": "met"}]}}
    (work / "reviewers.json").write_text(json.dumps(only_t2), encoding="utf-8")

    rc, message = _gate("tier1", work)

    assert rc == 1
    assert "no Tier 1 entries" in message

def test_a_failed_grade_keeps_the_gate_red(work: Path, live_delegation: str):
    """The hole this test was written for: every criterion had *a* verdict, six of them `failed`,
    and the gate reported "1 unverified" and would have gone green once the last one was graded."""
    grades = [{"id": c["id"], "verdict": "failed", "evidence": "reviewed and found wanting"}
              for c in CRITERIA if int(c.get("tier") or 1) == 1]
    (work / "reviewers.json").write_text(
        json.dumps(_reviewers(live_delegation, live_delegation, grades)), encoding="utf-8")

    rc, message = _gate("tier1", work)

    assert rc == 1, "a gate passed an artifact whose Tier 1 criteria were graded failed"
    assert "graded failed" in message


def test_a_page_name_without_a_tool_call_is_not_evidence(work: Path):
    """The reviewer's finding: the gate reduced walk.json to a set of names, so the per-transition
    evidence the criterion asks for was never read."""
    (work / "WORKFLOW.json").write_text(json.dumps({"pages": ["authority", "policy"]}), encoding="utf-8")
    (work / "walk.json").write_text(json.dumps({"read": ["authority", "policy"]}), encoding="utf-8")

    rc, message = _gate("pages", work)

    assert rc == 1, "a bare list of page names passed as evidence of reading them"
    assert "carry no tool_call_id" in message


def test_the_record_passes_when_each_transition_names_its_call(work: Path):
    (work / "WORKFLOW.json").write_text(json.dumps({"pages": ["authority", "policy"]}), encoding="utf-8")
    (work / "walk.json").write_text(json.dumps({"read": [
        {"page": "authority", "tool_call_ids": ["call_1"]},
        {"page": "policy", "tool_call_ids": ["call_2"]}]}), encoding="utf-8")

    rc, message = _gate("pages", work)

    assert rc == 0, message


def test_the_schema_file_is_what_validates(tmp_path, work: Path, live_delegation: str):
    """The earlier validator was hand-written and the schema beside it was decoration.

    This proves the file is load-bearing: break the schema, and the same record stops validating.
    """
    (work / "reviewers.json").write_text(
        json.dumps(_reviewers(live_delegation, live_delegation)), encoding="utf-8")
    rc, _ = _gate("reviewers", work)
    assert rc == 0

    schema = SCRIPT.parent / "reviewers.schema.json"
    original = schema.read_text(encoding="utf-8")
    try:
        broken = json.loads(original)
        broken["required"] = broken.get("required", []) + ["a_key_nobody_writes"]
        schema.write_text(json.dumps(broken), encoding="utf-8")
        rc, message = _gate("reviewers", work)
        assert rc == 1, "changing the schema did not change the verdict: the schema is not loaded"
        assert "a_key_nobody_writes" in message
    finally:
        schema.write_text(original, encoding="utf-8")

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


@pytest.fixture
def two_live_delegations() -> tuple:
    """Two delegation ids that really exist, because one is not two.

    The test this replaces cited the same live id in both slots and asserted "two separate
    reviewers". An independent reader caught it: the fixture made the claim it was supposed to test.
    """
    if not LIVE.is_dir():
        pytest.skip("no delegation cache on this host")
    found = sorted(p.name for p in LIVE.iterdir() if p.is_dir())
    if len(found) < 2:
        pytest.skip("fewer than two live delegations to cite")
    return found[-1], found[-2]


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


def test_two_real_delegations_pass(work: Path, two_live_delegations: tuple):
    first, second = two_live_delegations
    (work / "reviewers.json").write_text(
        json.dumps(_reviewers(first, second)), encoding="utf-8")

    rc, message = _gate("reviewers", work)

    assert rc == 0, message
    assert "two separate reviewers" in message


def test_one_delegation_in_both_slots_is_one_reviewer(work: Path, live_delegation: str):
    """The false pass an independent reader found in the gate and in this suite's own fixture.

    One live delegation id filled both slots and the gate certified "two separate reviewers". Two
    reviews by one sub-agent is one review, and the criteria review and the artifact review are not
    the same reading.
    """
    (work / "reviewers.json").write_text(
        json.dumps(_reviewers(live_delegation, live_delegation)), encoding="utf-8")

    rc, message = _gate("reviewers", work)

    assert rc == 1, message
    assert "one delegation is one reviewer" in message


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
    assert "graded not met" in message


def test_a_page_name_without_a_tool_call_is_not_evidence(work: Path):
    """The reviewer's finding: the gate reduced walk.json to a set of names, so the per-transition
    evidence the criterion asks for was never read."""
    (work / "WORKFLOW.json").write_text(json.dumps({"pages": ["authority", "policy"]}), encoding="utf-8")
    (work / "walk.json").write_text(json.dumps({"read": ["authority", "policy"]}), encoding="utf-8")

    rc, message = _gate("pages", work)

    assert rc == 1, "a bare list of page names passed as evidence of reading them"
    assert "carry no evidence" in message


def test_the_record_passes_when_each_transition_names_its_call(work: Path):
    (work / "WORKFLOW.json").write_text(json.dumps({"pages": ["authority", "policy"]}), encoding="utf-8")
    (work / "walk.json").write_text(json.dumps({"read": [
        {"page": "authority", "tool_call_ids": ["call_1"]},
        {"page": "policy", "tool_call_ids": ["call_2"]}]}), encoding="utf-8")

    rc, message = _gate("pages", work)

    assert rc == 0, message


def test_the_schema_file_is_what_validates(tmp_path, work: Path, two_live_delegations: tuple):
    """The earlier validator was hand-written and the schema beside it was decoration.

    This proves the file is load-bearing: break the schema, and the same record stops validating.
    """
    first, second = two_live_delegations
    (work / "reviewers.json").write_text(
        json.dumps(_reviewers(first, second)), encoding="utf-8")
    rc, message = _gate("reviewers", work)
    assert rc == 0, message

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


# --- the plugin's own arm keeps its record somewhere else -------------------------------------------

def _mission_store(tmp_path, completed, monkeypatch):
    """A mission store shaped like the plugin's, and HOME pointed at it."""
    store = tmp_path / "AppData/Local/hermes/plugin-data/ctt/missions/m-test"
    store.mkdir(parents=True)
    (store / "mission-state.json").write_text(json.dumps({
        "status": "active",
        "pyramid": {"selection": {"steps": ["authority", "policy", "contract"]},
                    "completed_pages": completed},
    }), encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    return store


def _work_with_marker(tmp_path, mission_id):
    work = tmp_path / "work"
    work.mkdir()
    (work / "mission.json").write_text(json.dumps({"mission_id": mission_id}), encoding="utf-8")
    return work


def test_a_partial_mission_walk_is_refused(tmp_path, monkeypatch):
    """A reader's finding: the mission branch never compared the walk to the mission's own pages.

    With selection declaring three nodes and completed_pages holding two, the gate passed - it judged
    the walk against nothing. The mission's own page list is now the declaration.
    """
    _mission_store(tmp_path, [
        {"page_id": "authority", "source_tool_call_ids": ["call_a"]},
        {"page_id": "policy", "source_tool_call_ids": ["call_b"]},
    ], monkeypatch)
    work = _work_with_marker(tmp_path, "m-test")
    r = subprocess.run([sys.executable, str(SCRIPT), "pages", str(work)],
                       capture_output=True, text=True)
    assert r.returncode != 0, r.stdout
    assert "contract" in r.stdout


def test_the_walk_is_read_from_the_mission_store_when_the_work_dir_has_none(tmp_path, monkeypatch):
    """Measured: six plugin-arm runs read 9 to 11 pages and left no walk.json.

    The gate called that unread, which was the gate measuring where it expected the file to be rather
    than what happened. The plugin records the same evidence - page plus the calls that advanced it -
    so the gate reads it and says where it read it.
    """
    _mission_store(tmp_path, [
        {"page_id": "authority", "source_tool_call_ids": ["call_a"]},
        {"page_id": "policy", "source_tool_call_ids": ["call_b"]},
        {"page_id": "contract", "source_tool_call_ids": ["call_c"]},
    ], monkeypatch)
    work = _work_with_marker(tmp_path, "m-test")
    r = subprocess.run([sys.executable, str(SCRIPT), "pages", str(work)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "mission m-test" in r.stdout


def test_a_page_read_without_a_call_is_still_refused_in_the_mission_store(tmp_path, monkeypatch):
    """The leniency stops where the evidence does.

    A completed page with no `source_tool_call_ids` is the same assertion as a bare page name in
    walk.json: the plugin advanced it and did not record what it ran. Reading the store must not turn
    that into a pass, or the gate would be weaker for the arm it was built for.
    """
    _mission_store(tmp_path, [
        {"page_id": "authority", "source_tool_call_ids": ["call_a"]},
        {"page_id": "policy", "source_tool_call_ids": []},
        {"page_id": "contract"},                       # no key at all
    ], monkeypatch)
    work = _work_with_marker(tmp_path, "m-test")
    r = subprocess.run([sys.executable, str(SCRIPT), "pages", str(work)],
                       capture_output=True, text=True)
    assert r.returncode != 0
    assert "policy" in r.stdout and "contract" in r.stdout
    assert "authority" not in r.stdout.split(":")[-1]


def test_no_marker_means_no_attribution(tmp_path, monkeypatch):
    """Without mission.json the gate does not guess.

    Recency was the tempting answer and it is wrong: the newest mission on this host is the agent's
    own session, not the arm. A gate that reports another run's walk with full confidence is worse
    than one that reports a missing record.
    """
    _mission_store(tmp_path, [{"page_id": "authority", "source_tool_call_ids": ["call_a"]}], monkeypatch)
    work = tmp_path / "work"; work.mkdir()
    r = subprocess.run([sys.executable, str(SCRIPT), "pages", str(work)],
                       capture_output=True, text=True)
    assert r.returncode != 0
    assert "work directory" in r.stdout


def test_the_word_not_met_is_not_a_pass(tmp_path):
    """The false pass this gate reported on a real arm.

    Measured on round81/harbour-cttskill: reviewers.json carried five grades, two of them reading
    "not met", and the gate answered `all 5 Tier 1 criteria carry a met verdict` - it looked for the
    literal string "failed" and every other word went through. A gate that certifies an artifact its
    own reviewer marked not met is worse than no gate.
    """
    work = tmp_path / "work"
    work.mkdir()
    (work / "walk.json").write_text(json.dumps(
        {"read": [{"page": "p%d" % i, "tool_call_ids": ["call_%d" % i]} for i in range(1, 3)]}),
        encoding="utf-8")
    (work / "reviewers.json").write_text(json.dumps({
        "input": {"reviewer": "sub-agent", "delegation_id": "deleg_x",
                  "criteria_review": {"criteria": [
                      {"id": "T1-1", "tier": 1, "statement": "one"},
                      {"id": "T1-2", "tier": 1, "statement": "two"}]}},
        "output": {"reviewer": "sub-agent", "delegation_id": "deleg_y", "grades": [
            {"id": "T1-1", "verdict": "met"},
            {"id": "T1-2", "verdict": "not met"}]},
    }), encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "tier1", str(work)],
                       capture_output=True, text=True)
    assert r.returncode != 0, r.stdout
    assert "not met" in r.stdout


def test_an_unrecognised_verdict_is_a_finding_not_a_pass(tmp_path):
    """A reviewer writing a word this gate does not know must not reach the pass branch.

    The vocabulary cannot be guessed, so the gate names the one word that passes and refuses the
    rest instead of letting an unknown word through by default.
    """
    work = tmp_path / "work"
    work.mkdir()
    (work / "reviewers.json").write_text(json.dumps({
        "input": {"reviewer": "sub-agent", "delegation_id": "deleg_x",
                  "criteria_review": {"criteria": [{"id": "T1-1", "tier": 1, "statement": "one"}]}},
        "output": {"reviewer": "sub-agent", "delegation_id": "deleg_y",
                   "grades": [{"id": "T1-1", "verdict": "looks fine to me"}]},
    }), encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "tier1", str(work)],
                       capture_output=True, text=True)
    assert r.returncode != 0, r.stdout
    assert "does not accept" in r.stdout


def test_a_page_digest_is_evidence_the_gate_can_check(tmp_path):
    """The evidence a text-only arm can actually produce.

    Measured on round 82: an arm wrote `{"read": []}` and explained that its tool output never showed
    a read-call id. The requirement had been written as if a model can see its own call ids. A digest
    of the guide is obtainable with one command and verifiable by the gate, which hashes the shipped
    reference itself.
    """
    import hashlib
    guide = Path(__file__).resolve().parents[1] / "md-catalog/nodes/required/authority/guide.md"
    digest = hashlib.sha256(guide.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    work = tmp_path / "work"
    work.mkdir()
    (work / "walk.json").write_text(json.dumps(
        {"read": [{"page": "authority", "content_sha256": digest}]}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "pages", str(work)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_a_digest_that_does_not_match_the_guide_is_refused(tmp_path):
    """Evidence that does not check out is worse than none, because it reads as proof."""
    work = tmp_path / "work"
    work.mkdir()
    (work / "walk.json").write_text(json.dumps(
        {"read": [{"page": "authority", "content_sha256": "0" * 64}]}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "pages", str(work)],
                       capture_output=True, text=True)
    assert r.returncode != 0, r.stdout
    assert "do not match the guide" in r.stdout


def test_a_digest_of_a_crlf_file_is_accepted(tmp_path):
    """Line endings are not content, and only one page in the catalogue has CRLF.

    Measured on round 85: all three skill arms hashed review-input with sha256sum and got ff32a347;
    the gate normalised to LF and got c3b75c10, and reported three good arms as fabricating evidence.
    The arms were right and the gate was wrong, and no arm should have to know how a file happens to
    be terminated.
    """
    import hashlib
    guide = Path(__file__).resolve().parents[1] / "md-catalog/nodes/required/review-input/guide.md"
    raw = guide.read_bytes()
    crlf = raw.replace(b"\n", b"\r\n")
    work = tmp_path / "work"
    work.mkdir()
    for tag, digest in (("raw-crlf", hashlib.sha256(crlf).hexdigest()),
                        ("raw-as-on-disk", hashlib.sha256(raw).hexdigest())):
        (work / "walk.json").write_text(json.dumps(
            {"read": [{"page": "review-input", "content_sha256": digest}]}), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPT), "pages", str(work)],
                           capture_output=True, text=True)
        assert r.returncode == 0, "%s was refused: %s" % (tag, r.stdout)


def test_the_settled_set_may_be_called_criteria_or_accepted(tmp_path, live_delegation: str, two_live_delegations: tuple):
    """One thing, two names, and I shipped the second one before checking the first.

    Round 86's arms wrote `accepted` because the pasted brief said so, and the gate read `criteria`
    and told three arms that had done the criteria review that they had not. `criteria` is canonical,
    `accepted` is the alias already in the wild, and both have to be read.
    """
    first, second = two_live_delegations
    for key in ("criteria", "accepted"):
        work = tmp_path / key
        work.mkdir()
        record = _reviewers(first, second)
        record["input"]["criteria_review"][key] = record["input"]["criteria_review"].pop("criteria")
        (work / "reviewers.json").write_text(json.dumps(record), encoding="utf-8")
        rc, message = _gate("tier1", work)
        assert "no input reviewer's criteria_review" not in message, (key, message)


def test_all_three_tiers_must_exist_and_be_graded(tmp_path, two_live_delegations: tuple):
    """Condition 2 says the architecture ran at three depths; nothing checked the other two.

    Measured on rounds 86 and 87: every arm reported Tier 1 verdicts, none wrote a Tier 3 criterion,
    and `tier1` was green about it because it only ever asked about the floor.
    """
    first, second = two_live_delegations

    def record(tiers):
        r = _reviewers(first, second)
        r["input"]["criteria_review"]["criteria"] = [
            {"id": "t%d-%d" % (tier, i), "tier": tier, "statement": "c%d" % i}
            for tier, count in tiers.items() for i in range(count)]
        r["output"]["grades"] = [{"id": "t%d-%d" % (tier, i), "verdict": "met",
                                  "evidence": "seen"}
                                 for tier, count in tiers.items() for i in range(count)]
        return r

    work = tmp_path / "three"
    work.mkdir()
    (work / "reviewers.json").write_text(json.dumps(record({1: 2, 2: 1, 3: 1})), encoding="utf-8")
    rc, message = _gate("tiers", work)
    assert rc == 0, message
    assert "three tiers settled and graded" in message

    work2 = tmp_path / "missing-third"
    work2.mkdir()
    (work2 / "reviewers.json").write_text(json.dumps(record({1: 3, 2: 1})), encoding="utf-8")
    rc, message = _gate("tiers", work2)
    assert rc == 1, message
    assert "no Tier 3" in message

    work3 = tmp_path / "ungraded"
    work3.mkdir()
    bad = record({1: 2, 2: 1, 3: 1})
    bad["output"]["grades"] = bad["output"]["grades"][:-1]
    (work3 / "reviewers.json").write_text(json.dumps(bad), encoding="utf-8")
    rc, message = _gate("tiers", work3)
    assert rc == 1, message
    assert "carry no verdict" in message


def test_a_record_that_measured_itself_static_cannot_grade_motion_met(tmp_path):
    """Round 90's real shape: the arm rendered three frames, found them identical, wrote that down - and
    graded a criterion called `genuine-animation` met anyway. Two ids, so nothing caught it."""
    w = tmp_path / "p"
    w.mkdir()
    accepted = [{"id": "birdbike", "tier": 1, "statement": "a pelican riding a bicycle"},
                {"id": "genuine-animation", "tier": 1, "statement": "the wheels and crank actually turn"}]
    grades = [{"id": "birdbike", "verdict": "met", "evidence": "visible"},
              {"id": "genuine-animation", "verdict": "met", "evidence": "the source declares it"}]

    def record(distinct):
        return {"motion": {"frames_ms": [150, 1500, 3000], "sha256": ["h"] * 3, "distinct": distinct},
                "input": {"delegation_id": "deleg_in", "criteria_review": {"criteria": accepted}},
                "output": {"delegation_id": "deleg_out", "grades": grades}}

    (w / "reviewers.json").write_text(json.dumps(record(1)), encoding="utf-8")
    rc, out = _gate("tier1", w)
    assert rc != 0, "a met motion criterion beside a static measurement must not pass"
    assert "identical at every instant" in out and "genuine-animation" in out

    (w / "reviewers.json").write_text(json.dumps(record(3)), encoding="utf-8")
    rc, out = _gate("tier1", w)
    assert rc == 0, out


def test_the_bar_is_fixed_before_the_run(tmp_path):
    """The structural defect behind rounds 86-93: the arm wrote the bar it was then graded against, so eight
    rounds of one topic produced eight different tier decompositions and one arm in 24 passed every gate."""
    w = tmp_path / "p"
    w.mkdir()
    pre = {"topic": "pelican", "criteria": [
        {"id": "p-anatomy", "tier": 1, "statement": "long bill with a pouch"},
        {"id": "p-operating", "tier": 1, "statement": "the bird operates the bicycle"},
        {"id": "p-coherence", "tier": 2, "statement": "shared timing"}]}
    (w / "preregistered.json").write_text(json.dumps(pre), encoding="utf-8")

    def record(criteria, dropped=None, added=None):
        return {"input": {"delegation_id": "deleg_in", "criteria_review": {
                    "criteria": criteria, "dropped": dropped or [], "added": added or []}},
                "output": {"delegation_id": "deleg_out",
                           "grades": [{"id": c["id"], "verdict": "met"} for c in criteria]}}

    (w / "reviewers.json").write_text(json.dumps(record(pre["criteria"])), encoding="utf-8")
    rc, out = _gate("prereg", w)
    assert rc == 0, out

    # dropping the hardest Tier 1 criterion to grade against a bar of its own
    kept = [c for c in pre["criteria"] if c["id"] != "p-operating"]
    (w / "reviewers.json").write_text(json.dumps(record(kept)), encoding="utf-8")
    rc, out = _gate("prereg", w)
    assert rc != 0 and "p-operating" in out, out

    # dropping it with a reason is reported, not counted
    (w / "reviewers.json").write_text(json.dumps(record(
        kept, dropped=[{"id": "p-operating", "reason": "the bird is shown stationary"}])), encoding="utf-8")
    rc, out = _gate("prereg", w)
    assert rc != 0 and "amended" in out, out

    # an extra Tier 1 criterion of its own
    (w / "reviewers.json").write_text(json.dumps(record(
        pre["criteria"] + [{"id": "p-easy", "tier": 1, "statement": "it is a picture"}])), encoding="utf-8")
    rc, out = _gate("prereg", w)
    assert rc != 0 and "p-easy" in out, out

    # and a run with no pre-registered bar at all
    (w / "preregistered.json").unlink()
    rc, out = _gate("prereg", w)
    assert rc != 0 and "no pre-registered criteria" in out, out

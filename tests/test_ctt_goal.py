"""The internal goal, held to the failures it exists to prevent.

Each case below is a defect observed in a real run, not a hypothetical:

- an arm that closed against criteria it wrote for itself, checking only what it could pass;
- a reviewer told to "grade, but do not grade" that returned no findings at all;
- a run that spent its budget discovering the environment because nothing named its inputs;
- and the general case, a run that declared itself finished while no gate had been consulted.

The property that carries the rest is `test_a_failing_gate_never_reaches_the_judge`: if the judge is
consulted while a gate is red, the judge is being asked to overrule a measurement, and every other
guarantee here is downstream of that one.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ctt_goal  # noqa: E402

DECL = """# a goal

```ctt-gates
- first: {first}
- second: {second}
```
"""

PASSES = "python {repo}/scripts/gate_probe.py 0"
FAILS = "python {repo}/scripts/gate_probe.py 1"   # a shipped script that exits non-zero


def _decl(tmp_path: Path, first: int = 0, second: int = 0) -> Path:
    """`exit 0` was the fixture's gate for a long time, which hid a real problem: `exit` is a
    shell builtin, so it only ever worked because the runner used a shell. With shell=False the
    fixture has to name a real program."""
    p = tmp_path / "ctt-goal.md"
    gate = PASSES if first == 0 else FAILS
    p.write_text(DECL.format(first=gate, second=PASSES if not second else FAILS), encoding="utf-8")
    return p


class StubJudge:
    """A judge that records whether it was asked, and answers whatever it was told to."""

    def __init__(self, verdict: str = "done", raises: Exception | None = None):
        self.verdict, self.raises, self.calls = verdict, raises, 0

    def __call__(self, state):
        self.calls += 1
        if self.raises:
            raise self.raises
        return {"verdict": self.verdict, "reason": "stub", "model": "stub-judge-1"}


def test_the_declaration_loads_and_keeps_its_order(tmp_path):
    gates = ctt_goal.load_gates(_decl(tmp_path))

    assert [g.name for g in gates] == ["first", "second"]


def test_a_declaration_with_no_gate_block_is_refused(tmp_path):
    """An empty gate list and a missing declaration must not look the same to a caller."""
    p = tmp_path / "ctt-goal.md"
    p.write_text("# a goal with no block\n", encoding="utf-8")

    with pytest.raises(ValueError) as caught:
        ctt_goal.load_gates(p)

    assert "no ```ctt-gates block" in str(caught.value)


def test_a_failing_gate_never_reaches_the_judge(tmp_path):
    judge = StubJudge("done")
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path, first=1))

    decision = goal.decide(judge)

    assert decision["verdict"] == "continue"
    assert decision["judge_called"] is False
    assert judge.calls == 0, "the judge was consulted while a gate was red"


def test_the_gates_own_output_is_the_continuation(tmp_path):
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path, first=1))

    decision = goal.decide(StubJudge("done"))

    assert decision["continuation"]          # what the run is pushed with is the gate's report
    assert decision["judge_called"] is False


def test_with_every_gate_green_the_judge_decides(tmp_path):
    judge = StubJudge("done")
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path))

    decision = goal.decide(judge)

    assert (decision["verdict"], judge.calls) == ("done", 1)
    assert goal.state.verdict_source == "judge"
    assert goal.state.judge_model == "stub-judge-1"


def test_a_run_cannot_write_the_deciding_verdict(tmp_path):
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path))

    claim = goal.claim_complete(claimed_by="the run itself")

    assert claim["deciding"] is False
    assert goal.state.verdict is None, "the run's own claim became the verdict"


def test_a_judge_error_continues_rather_than_halts(tmp_path):
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path))

    decision = goal.decide(StubJudge(raises=RuntimeError("judge unreachable")))

    assert decision["verdict"] == "continue"
    assert "judge unreachable" in decision["reason"]


def test_an_out_of_vocabulary_verdict_is_treated_as_a_judge_failure(tmp_path):
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path))

    decision = goal.decide(StubJudge("probably-fine"))

    assert decision["verdict"] == "continue"
    assert "probably-fine" in decision["reason"]


def test_the_threshold_pauses_with_a_config_pointer(tmp_path):
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path), max_consecutive_failures=3)
    judge = StubJudge(raises=TimeoutError("no answer"))

    verdicts = [goal.decide(judge)["verdict"] for _ in range(3)]

    assert verdicts == ["continue", "continue", "blocked"]
    assert "auxiliary.ctt_goal_judge" in goal.state.paused_reason


def test_a_success_resets_the_failure_counter(tmp_path):
    """Observed the hard way: the first version of this test used max=2, where the second failure
    already crosses the threshold, so it could not tell a reset from no reset. max=3 makes the
    difference visible - without the reset the fourth call would already have paused."""
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path), max_consecutive_failures=3)
    goal.decide(StubJudge(raises=RuntimeError("one")))     # failures 1
    goal.decide(StubJudge("done"))                          # resets to 0
    goal.decide(StubJudge(raises=RuntimeError("two")))      # failures 1 again
    decision = goal.decide(StubJudge(raises=RuntimeError("three")))  # 2, still below 3

    assert decision["verdict"] == "continue", "the counter did not reset after a success"
    assert goal.state.consecutive_failures == 2


def test_improving_a_gate_is_a_text_edit(tmp_path):
    """The criterion that decides whether this refactor was worth doing."""
    strict = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path, first=1))
    lenient = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path, first=0))

    assert strict.decide(StubJudge("done"))["verdict"] == "continue"
    assert lenient.decide(StubJudge("done"))["verdict"] == "done"


def test_the_module_holds_no_gate_string():
    """A hard-coded gate would pass every other test here and defeat the point."""
    source = (Path(ctt_goal.__file__)).read_text(encoding="utf-8")
    body = source.split('"""', 2)[2]          # skip the module docstring, which names the scripts

    for leak in ("goal_gates.py pages", "goal_gates.py tier1", "goal_gates.py reviewers"):
        assert leak not in body, "a gate string is compiled into the module"


def test_arm_activates_the_goal_from_the_declaration(tmp_path):
    """Activation is not a command the user remembers; it is what entering the mission does."""
    goal = ctt_goal.arm("the mission goal", tmp_path, [{"id": "c1", "tier": 1}], _decl(tmp_path))

    assert goal.state.goal == "the mission goal"
    assert [c["id"] for c in goal.state.criteria] == ["c1"]
    assert len(goal.state.gates) == 2


def test_the_declared_gates_can_run_from_a_workspace_that_is_not_the_repo(tmp_path):
    """The regression that the first unit tests missed.

    Every unit test above uses `exit 0`, so none of them noticed that `run_gate` runs with
    `cwd=work`: a declaration naming `scripts/goal_gates.py` relative to the repository resolves
    against the workspace instead, and every gate fails with "can't open file". The real
    declaration is run here against a workspace that is not the repository.
    """
    decl = Path(ctt_goal.__file__).resolve().parent / "ctt-goal.md"
    goal = ctt_goal.arm("g", tmp_path, [], decl)

    _passed, _code, tail = ctt_goal.run_gate(goal.state.gates[0], tmp_path)

    assert "can't open file" not in tail, "the declaration names the gate script relative to the repo"
    assert "No such file" not in tail


def test_the_pages_gate_reads_a_live_mission_when_no_workflow_json_exists(tmp_path):
    """A gate that is red for the wrong reason teaches a run to ignore it.

    The mission keeps its page list under `pyramid.selection.steps` and its walk under the key
    `transitions`; there is no WORKFLOW.json. The gate has to read that shape, or it can only ever
    measure the arm that invented WORKFLOW.json.
    """
    (tmp_path / "mission-state.json").write_text(
        json.dumps({"pyramid": {"selection": {"steps": ["authority", "contract", "policy"]},
                                "completed_pages": [{"page_id": "authority"},
                                                    {"page_id": "contract"}]}}),
        encoding="utf-8")
    (tmp_path / "walk.json").write_text(
        json.dumps({"transitions": [{"page": "authority", "tool_call_ids": ["call_a"]},
                                    {"page": "contract", "tool_call_ids": ["call_b"]}]}),
        encoding="utf-8")
    gate = [x for x in ctt_goal.load_gates(Path(ctt_goal.__file__).resolve().parent / "ctt-goal.md")
            if x.name == "pages"][0]

    passed, _code, tail = ctt_goal.run_gate(gate, tmp_path)

    assert passed is False
    assert "1 of 3 pages unread" in tail, tail
    assert "policy" in tail


def test_a_later_red_gate_withdraws_an_earlier_done(tmp_path):
    """A claim of completion must not outlive the gate that allowed it.

    An independent reader found the hole: a goal that passed its gates and was judged `done` kept
    `state.verdict == "done"` through a later call whose gate was red. The return value said
    `continue`, but anything reading the persisted state or `to_dict()` was told the work was
    finished. The module's whole premise is that a red gate withholds the claim.
    """
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path, first=1))
    goal.state.verdict = "done"
    goal.state.verdict_source = "judge"

    decision = goal.decide(StubJudge("done"))

    assert decision["verdict"] == "continue"
    assert decision["judge_called"] is False
    assert goal.state.verdict != "done", "a red gate left an earlier `done` standing"
    assert goal.to_dict()["verdict"] != "done"
    assert any(entry.get("withdrew") == "done" for entry in goal.state.history)


def test_a_long_gate_output_keeps_its_tail(tmp_path):
    """The diagnosis is at the end of a gate's output, and the head is not a substitute."""
    p = tmp_path / "ctt-goal.md"
    # A shipped probe, not one written here: the runner refuses a gate script from outside the
    # plugin - a rule added for a good reason - so a fixture needs the plugin's own.
    root = str(Path(__file__).resolve().parents[1]).replace("\\", "/")
    p.write_text(DECL.format(first="python %s/scripts/loud_probe.py" % root, second=PASSES),
                 encoding="utf-8")

    decision = ctt_goal.arm("g", tmp_path, [], p).decide(StubJudge("done"))

    assert "THE DIAGNOSIS IS HERE" in decision["continuation"]

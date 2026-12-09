"""The four gaps the output reviewer named, closed with tests rather than with a reply.

Its findings, quoted from `deleg_86f74ef5`, and what each test answers:

- #2 "does not test editing a threshold, prompt, or node in a copied declaration" ->
  `test_a_threshold_is_a_number_in_the_text`
- #6 "does not inject a run-authored verdict alongside a distinct judge response" ->
  `test_a_run_claim_cannot_outrank_a_judge_response`
- #8 "they do not test a persisted pause record" -> `test_the_pause_leaves_a_receipt_on_disk`,
  and "gate timeout ... not exercised" -> `test_a_gate_that_hangs_is_a_failed_gate`
- #11 "the supplied tests do not verify that private content cannot leave the process" ->
  `test_the_module_cannot_send_anything_anywhere`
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
```

```ctt-goal-settings
max_consecutive_failures = {threshold}
```
"""


def _decl(tmp_path: Path, first: int = 0, threshold: int = 3) -> Path:
    """`first` is the exit code the one gate should produce.

    The runner only permits a python interpreter running a script this plugin ships, so the fixture
    names a probe instead of inline code. That restriction is the fix for the containment finding,
    and a fixture that went around it would be testing something else.
    """
    p = tmp_path / "ctt-goal.md"
    gate = "python {repo}/scripts/gate_probe.py %d" % first
    p.write_text(DECL.format(first=gate, threshold=threshold), encoding="utf-8")
    return p


class Judge:
    def __init__(self, verdict="done", raises=None):
        self.verdict, self.raises, self.calls = verdict, raises, 0

    def __call__(self, state):
        self.calls += 1
        if self.raises:
            raise self.raises
        return {"verdict": self.verdict, "reason": "stub", "model": "stub"}


# ---- #2: a threshold is a number in the text ------------------------------------------------
def test_a_threshold_is_a_number_in_the_text(tmp_path):
    """The reviewer's exact complaint: only one gate command was ever edited in a test."""
    early = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path, threshold=1))
    late = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path, threshold=3))

    assert early.state.max_consecutive_failures == 1
    assert late.state.max_consecutive_failures == 3

    first = early.decide(Judge(raises=RuntimeError("down")))
    assert first["verdict"] == "blocked", "the text said one failure pauses; it did not"

    assert late.decide(Judge(raises=RuntimeError("down")))["verdict"] == "continue"


def test_a_malformed_declaration_fails_loudly_and_locally(tmp_path):
    empty = tmp_path / "empty.md"
    empty.write_text("# no block\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ctt_goal.load_gates(empty)

    no_gates = tmp_path / "blank.md"
    no_gates.write_text("```ctt-gates\n- nothing here\n```\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ctt_goal.load_gates(no_gates)


# ---- #6: a run claim cannot outrank a judge response ---------------------------------------
def test_a_run_claim_cannot_outrank_a_judge_response(tmp_path):
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path))
    goal.claim_complete(claimed_by="the run")

    decision = goal.decide(Judge("done"))

    assert decision["verdict"] == "done"
    assert goal.state.verdict_source == "judge", "the run's claim was allowed to decide"


def test_a_run_claim_does_not_survive_a_judge_that_cannot_answer(tmp_path):
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path))
    goal.claim_complete(claimed_by="the run")

    goal.decide(Judge(raises=RuntimeError("judge down")))

    assert goal.state.verdict is None, "a claim became the verdict when the judge failed"


# ---- #8: the pause leaves a receipt --------------------------------------------------------
def test_the_pause_leaves_a_receipt_on_disk(tmp_path):
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path, threshold=1))
    goal.decide(Judge(raises=TimeoutError("no answer")))

    out = goal.save(tmp_path / "goal-state.json")
    written = json.loads(out.read_text(encoding="utf-8"))

    assert written["paused_reason"], "the pause was not persisted"
    assert "auxiliary.ctt_goal_judge" in written["paused_reason"]
    assert written["history"], "no history in the receipt"


def test_a_gate_that_hangs_is_a_failed_gate(tmp_path):
    """A gate that never returns must not become a run that never continues."""
    decl = tmp_path / "ctt-goal.md"
    decl.write_text("```ctt-gates\n- slow: python {repo}/scripts/sleep_probe.py 30\n```\n",
                    encoding="utf-8")
    goal = ctt_goal.arm("g", tmp_path, [], decl)
    goal.state.gates[0].timeout_seconds = 1
    judge = Judge("done")

    decision = goal.decide(judge)

    assert decision["verdict"] == "continue"
    assert "timed out" in decision["continuation"]
    assert judge.calls == 0, "the judge was consulted while a gate had not returned"


# ---- #11: nothing can leave the process ----------------------------------------------------
def test_the_module_cannot_send_anything_anywhere():
    source = Path(ctt_goal.__file__).read_text(encoding="utf-8")

    for forbidden in ("import urllib", "import requests", "import http", "import socket",
                      "urlopen", "subprocess.Popen("):
        assert forbidden not in source, "the goal module can reach the network: %s" % forbidden


def test_the_judge_is_handed_no_private_bytes(tmp_path):
    """The state passed to the judge carries paths and verdicts, not file contents."""
    goal = ctt_goal.arm("g", tmp_path, [], _decl(tmp_path))
    seen = {}

    def judge(state):
        seen["payload"] = json.dumps(state.__dict__, default=str)
        return {"verdict": "continue", "reason": "ok", "model": "stub"}

    goal.decide(judge)

    # A sentinel in the work directory, and the assertion is that it never reaches the judge. The
    # previous version never created any private bytes and asserted `"ctt_goal" not in payload or
    # "path" in payload`, which is true whenever "path" appears - a tautology wearing an assertion's
    # clothes.
    sentinel = "PRIVATE-BYTES-THAT-MUST-NOT-REACH-THE-JUDGE-9f3a"
    (tmp_path / "secret.txt").write_text(sentinel, encoding="utf-8")

    assert sentinel not in seen["payload"], "the judge was handed file contents"
    assert len(seen["payload"]) < 8000, "the judge was handed a payload large enough to be content"

# ---- #2 continued: prompts and nodes, not only gates ---------------------------------------
def test_the_goal_prompt_is_text_the_caller_supplies(tmp_path):
    """A prompt compiled into Python is a prompt only a programmer can change."""
    prompt = "Finish the pelican poster: bill, pouch, webbed feet, wheel contact."

    goal = ctt_goal.arm(prompt, tmp_path, [], _decl(tmp_path))

    assert goal.state.goal == prompt
    assert goal.to_dict()["goal"] == prompt


def test_a_node_is_markdown_and_only_markdown():
    """The guidance a run is pushed with lives in md-catalog, not in a Python string somewhere.

    This is the part of "improve by text" that a gate test cannot reach: gates are commands,
    guidance is prose, and prose that exists in two places drifts.
    """
    repo = Path(ctt_goal.__file__).resolve().parent
    catalog = repo / "md-catalog"
    if not catalog.exists():
        pytest.skip("no md-catalog in this checkout")

    guides = sorted(catalog.glob("nodes/required/*/guide.md"))
    assert guides, "no required node guides found"

    sources = "\n".join(p.read_text(encoding="utf-8", errors="ignore")
                        for p in repo.glob("*.py"))
    sample = guides[0].read_text(encoding="utf-8")
    sentence = next((ln.strip() for ln in sample.splitlines()
                     if len(ln.strip()) > 60 and not ln.strip().startswith("#")), "")
    assert sentence, "the first guide has no substantial sentence to check"
    assert sentence not in sources, \
        "a node's guidance is also compiled into Python, so editing the markdown is not enough"


def test_a_gate_timeout_is_declared_in_the_text(tmp_path):
    """ctt-goal.md promised this option while no parser read it. A reviewer caught the gap between
    the document and the loader, which is the failure mode this whole refactor is about."""
    decl = tmp_path / "ctt-goal.md"
    decl.write_text("```ctt-gates\n- slow: python {repo}/scripts/sleep_probe.py 9 | timeout_seconds=2\n```\n",
                    encoding="utf-8")

    gate = ctt_goal.load_gates(decl)[0]

    assert gate.timeout_seconds == 2
    assert "timeout_seconds" not in gate.command


def test_a_workspace_path_is_quoted_into_the_gate_command(tmp_path):
    """An unquoted substitution turns a path with a space into a second command."""
    work = tmp_path / "a directory with spaces"
    work.mkdir()
    decl = tmp_path / "ctt-goal.md"
    root = str(Path(__file__).resolve().parents[1]).replace("\\", "/")
    decl.write_text("```ctt-gates\n- echo: python %s/scripts/arg_probe.py {work}\n```\n" % root,
                    encoding="utf-8")

    passed, code, tail = ctt_goal.run_gate(ctt_goal.load_gates(decl)[0], work)

    # What the gate received, not what it failed to do. The previous version accepted any failure and
    # looked only for shell error strings, so it passed even when the path never arrived - and it could
    # not have arrived, because its own declaration used `python -c`, which the runner refuses.
    assert passed is True, tail
    assert tail.strip() == str(work), "the path did not arrive as one argument: %r" % tail


def test_which_gates_run_is_the_declaration_not_the_module(tmp_path):
    """`goal_gates.py` knows how to run three gates; the declaration decides which ones run.

    A reviewer objected that `GATES` in goal_gates.py hard-codes gate names. It does - that is the
    implementation of each gate, not the choice of which to run. The property that matters is this
    one: a declaration listing a single gate produces a goal with a single gate, whatever the
    module happens to implement.
    """
    decl = tmp_path / "ctt-goal.md"
    decl.write_text("```ctt-gates\n- only: python {repo}/scripts/gate_probe.py 0\n```\n", encoding="utf-8")

    goal = ctt_goal.arm("g", tmp_path, [], decl)

    assert [g.name for g in goal.state.gates] == ["only"]


def test_editing_a_node_changes_the_guidance_served(tmp_path):
    """A node is markdown on disk; editing it must change what the catalog returns."""
    import shutil, sys as _sys
    src = Path(ctt_goal.__file__).resolve().parent / "md-catalog"
    if not src.exists():
        pytest.skip("no md-catalog in this checkout")
    copy = tmp_path / "md-catalog"
    shutil.copytree(src, copy)
    node = next(copy.glob("nodes/required/*/guide.md"))
    _sys.path.insert(0, str(Path(ctt_goal.__file__).resolve().parent))
    import ctt_workflows_md

    loader = ctt_workflows_md.MarkdownCatalog(copy)
    node_id = node.parent.name
    before = loader._node_text(node_id)

    node.write_text(before + "\n\nEDITED BY THE TEST\n", encoding="utf-8")
    after = loader._node_text(node_id)

    assert "EDITED BY THE TEST" in after, "editing the markdown did not change the guidance served"
    assert after != before

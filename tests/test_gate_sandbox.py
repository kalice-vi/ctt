"""Attempt to break the gate sandbox, and prove it holds.

The sixth reviewer said the containment finding would be settled by an enforced restriction and tests
that try to defeat it. These are those tests. Each one runs a probe that would succeed if the
boundary were only documentation.
"""
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import ctt_goal  # noqa: E402


def _gate(command: str, tmp_path: Path):
    decl = tmp_path / "ctt-goal.md"
    decl.write_text("```ctt-gates\n- probe: %s\n```\n" % command, encoding="utf-8")
    return ctt_goal.run_gate(ctt_goal.load_gates(decl)[0], tmp_path)


def test_a_gate_cannot_read_a_private_file(tmp_path):
    passed, code, tail = _gate("python {repo}/scripts/probe_read_private.py", tmp_path)

    assert passed is False, "the probe was not refused: %s" % tail
    assert "sandbox" in tail.lower() or "BLOCKED" in tail, tail
    assert code in (1, 3, 4), tail


def test_a_gate_cannot_open_a_socket(tmp_path):
    passed, code, tail = _gate("python {repo}/scripts/probe_network.py", tmp_path)

    assert passed is False, "the probe was not refused: %s" % tail
    assert "sandbox" in tail.lower() or "BLOCKED" in tail, tail


def test_a_gate_can_still_read_its_own_artifact(tmp_path):
    """The boundary must not be so tight that a gate cannot do its job."""
    (tmp_path / "artifact.txt").write_text("the thing being checked", encoding="utf-8")

    passed, code, tail = _gate("python {repo}/scripts/probe_in_workspace.py artifact.txt", tmp_path)

    assert passed is True and code == 0, tail
    # the content, not a byte count I worked out in my head
    assert "READ" in tail and "artifact.txt" in tail, tail


def test_the_real_declaration_runs_under_the_sandbox(tmp_path):
    """The three shipped gates must still produce a verdict, not a sandbox error."""
    gate = [g for g in ctt_goal.load_gates(REPO / "ctt-goal.md") if g.name == "pages"][0]
    (tmp_path / "walk.json").write_text('{"transitions": [{"page": "a", "tool_call_ids": ["call_1"]}]}',
                                        encoding="utf-8")

    passed, code, tail = ctt_goal.run_gate(gate, tmp_path)

    assert passed is True and code == 0, tail
    assert "sandbox" not in tail.lower(), "the gate itself hit the sandbox: %s" % tail

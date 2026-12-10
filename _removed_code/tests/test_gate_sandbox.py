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


def _gate(command: str, tmp_path: Path, containment: str = "audit"):
    """Run one gate through the requested containment.

    These tests exercise the audit-hook path, which is deterministic and fast. The AppContainer is
    proved by `scripts/check_containment.py`, which a reviewer runs: it needs to create a profile and
    grant ACLs, and doing that inside a test made the suite slow and dependent on the host.
    """
    import os
    previous = os.environ.get("CTT_GATE_CONTAINMENT")
    os.environ["CTT_GATE_CONTAINMENT"] = containment
    try:
        return _gate_now(command, tmp_path)
    finally:
        if previous is None:
            os.environ.pop("CTT_GATE_CONTAINMENT", None)
        else:
            os.environ["CTT_GATE_CONTAINMENT"] = previous


def _gate_now(command: str, tmp_path: Path):
    decl = tmp_path / "ctt-goal.md"
    decl.write_text("```ctt-gates\n- probe: %s\n```\n" % command, encoding="utf-8")
    return ctt_goal.run_gate(ctt_goal.load_gates(decl)[0], tmp_path)


def test_a_gate_cannot_read_a_private_file(tmp_path):
    """Point the probe at a file that really exists, outside every granted directory.

    The first version of this test read `~/.ssh/config`, which does not exist on this host, so the
    probe reported "not found" - which proves nothing about the boundary. A refusal and an absence are
    different results and only one of them is evidence.
    """
    outside = tmp_path.parent / (tmp_path.name + "-private")
    outside.mkdir(exist_ok=True)
    secret = outside / "decoy.txt"
    secret.write_text("secret the gate must not read\n", encoding="utf-8")

    passed, code, tail = _gate("python {repo}/scripts/probe_read_private.py %s" % secret.as_posix(),
                               tmp_path)

    assert "NOT FOUND" not in tail, tail
    assert passed is False, "the probe was not refused: %s" % tail
    assert "BLOCKED" in tail, tail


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


@pytest.mark.skipif(__import__("os").environ.get("CTT_TEST_CONTAINER") != "1",
                    reason="set CTT_TEST_CONTAINER=1 to exercise the Windows AppContainer")
def test_the_appcontainer_refuses_private_reads_and_egress():
    """The OS-level boundary, checked by the same script a reviewer would run."""
    proc = subprocess.run([sys.executable, str(REPO / "scripts" / "check_containment.py")],
                          capture_output=True, text=True)
    assert proc.returncode == 0, (proc.stdout + proc.stderr)[-600:]
    assert "boundary holds" in proc.stdout

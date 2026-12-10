"""Rollback evidence that re-measures, and gates that cannot be a shell.

Two findings from the fourth review, both about evidence rather than effort:

- a stored rollback measurement is stale the moment the fix lands, so the evidence has to be a
  command a reviewer runs;
- `shell=True` is a whole class of hole, and quoting only narrowed it.
"""
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import ctt_goal  # noqa: E402


def test_the_rollback_check_reports_intact():
    """The check must be runnable by a reviewer, and must pass on a published tree."""
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "check_rollback.py")],
                       capture_output=True, text=True, cwd=str(REPO))
    assert r.returncode == 0, (r.stdout + r.stderr)[-600:]
    assert "rollback intact" in r.stdout


def test_a_gate_command_with_a_shell_metacharacter_is_refused(tmp_path):
    """A declaration asking for a pipeline is refused, not split into something unintended."""
    decl = tmp_path / "ctt-goal.md"
    decl.write_text("```ctt-gates\n- pipe: echo hi | tee out.txt\n```\n", encoding="utf-8")

    passed, code, tail = ctt_goal.run_gate(ctt_goal.load_gates(decl)[0], tmp_path)

    assert passed is False and code == 126
    assert "shell operator" in tail
    assert not (tmp_path / "out.txt").exists(), "the pipeline ran anyway"


def test_a_workspace_path_with_spaces_is_one_argument(tmp_path):
    """The substituted path is an argv element now, so a space cannot split the command."""
    work = tmp_path / "a directory with spaces"
    work.mkdir()
    decl = tmp_path / "ctt-goal.md"
    decl.write_text('```ctt-gates\n- echo: python {repo}/scripts/echo_arg.py {work}\n```\n',
                    encoding="utf-8")

    passed, code, tail = ctt_goal.run_gate(ctt_goal.load_gates(decl)[0], work)

    assert code == 0, tail
    assert str(work) in tail, "the path did not arrive as a single argument: %s" % tail


def test_no_shell_is_used_anywhere_in_the_runner():
    source = Path(ctt_goal.__file__).read_text(encoding="utf-8")
    assert "shell=True" not in source


@pytest.mark.parametrize("command,reason", [
    ('python -c "print(1)"', "inline code"),
    ('curl http://example.invalid', "starts with"),
    ('python C:/Windows/System32/drivers/etc/hosts', "outside the plugin directory"),
])
def test_the_declaration_is_a_configuration_not_a_program(tmp_path, command, reason):
    """The fifth reader kept the containment finding open, and was right: refusing a shell is not
    containment. What can be enforced is that a declaration cannot supply code at all.

    It may choose which of the plugin's own scripts runs, and with what arguments. It may not bring
    an executable, pass inline code, or point at a script the plugin does not ship.
    """
    decl = tmp_path / "ctt-goal.md"
    decl.write_text("```ctt-gates\n- g: %s\n```\n" % command, encoding="utf-8")

    passed, code, tail = ctt_goal.run_gate(ctt_goal.load_gates(decl)[0], tmp_path)

    assert passed is False and code == 126, tail
    assert reason in tail


def test_a_shipped_script_still_runs(tmp_path):
    """The restriction must not break the three gates the plugin actually declares."""
    decl = tmp_path / "ctt-goal.md"
    decl.write_text("```ctt-gates\n- ok: python {repo}/scripts/gate_probe.py 0\n```\n", encoding="utf-8")

    passed, code, tail = ctt_goal.run_gate(ctt_goal.load_gates(decl)[0], tmp_path)

    assert passed is True and code == 0, tail

"""The P3 deletion table and the checker that guards it.

The checker was written because two readers found the same defect twice, and then the checker itself
passed for the wrong reason twice - first keying one column by module name, then by file. Neither was
visible by reading the output. They surfaced only when a violation was planted.

So this file plants them. A test that runs the checker over the correct plan proves the plan is
valid; it does not prove the checker can fail, and both are asserted here.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CHECKER = REPO / "scripts" / "check_plan_groups.py"
PLAN = REPO / "docs" / "REFACTOR-PLAN.md"
PLAN_LINE = 'PLAN = Path(__file__).resolve().parents[1] / "docs" / "REFACTOR-PLAN.md"'


def _load_checker():
    spec = importlib.util.spec_from_file_location("check_plan_groups", str(CHECKER))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)          # the __main__ guard means this does not exit
    return module


def _run_against(altered_plan: Path, tmp_path: Path) -> tuple[int, str]:
    """Run the checker with its PLAN constant pointed at an altered copy of the table."""
    src = CHECKER.read_text(encoding="utf-8")
    assert PLAN_LINE in src, "the checker no longer declares PLAN where this test expects"
    probe = tmp_path / "probe.py"
    probe.write_text(src.replace(PLAN_LINE, 'PLAN = Path(r"%s")' % str(altered_plan)),
                     encoding="utf-8", newline="\n")
    r = subprocess.run([sys.executable, str(probe)], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def _altered_row(prefix: str, needle: str, insert: str, tmp_path: Path) -> Path:
    text = PLAN.read_text(encoding="utf-8")
    row = next(ln for ln in text.splitlines() if ln.startswith(prefix))
    assert needle in row, "row %s no longer contains %r" % (prefix, needle)
    copy = tmp_path / "REFACTOR-PLAN.md"
    copy.write_text(text.replace(row, row.replace(needle, insert, 1), 1),
                    encoding="utf-8", newline="\n")
    return copy


def test_the_current_plan_is_consistent():
    r = subprocess.run([sys.executable, str(CHECKER)], capture_output=True, text=True)
    assert r.returncode == 0, (r.stdout or r.stderr).strip()


def test_rule_one_fires_when_two_groups_delete_one_function(tmp_path):
    """The defect two readers found in `close_task`, then in `checkpoint`."""
    altered = _altered_row("| G4 |", "| G4 | `", "| G4 | `checkpoint:1692`, `", tmp_path)

    rc, out = _run_against(altered, tmp_path)

    assert rc == 1, "a function deleted by two groups was accepted: %s" % out
    assert "checkpoint" in out and "both" in out


def test_rule_two_fires_when_an_edit_lands_after_its_deletion(tmp_path):
    """G6 editing a function G3 deletes means the edit would arrive after the deletion."""
    altered = _altered_row("| G6 |", "| advance-on-evidence", "| `goal_progress`, advance-on-evidence", tmp_path)

    rc, out = _run_against(altered, tmp_path)

    assert rc == 1, "an edit ordered after its deletion was accepted: %s" % out
    assert "would land after the deletion" in out


def test_the_parser_returns_functions_not_modules():
    """Both earlier parsers returned the module name, so the rules never met."""
    symbols = _load_checker()._symbols

    assert symbols("`ctt_runtime.py:_approved_criteria:266`") == ["_approved_criteria"]
    assert symbols("`ctt_policy.py:is_continuation`") == ["is_continuation"]
    assert symbols("`checkpoint:1692`") == ["checkpoint"]
    assert symbols("`ctt_runtime.py`") == []

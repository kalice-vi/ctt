import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_no_function_is_deleted_by_two_groups():
    """The defect two readers found in a row: `close_task`, then `checkpoint`."""
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "check_plan_groups.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout.strip() or r.stderr.strip()

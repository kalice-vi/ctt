"""Produce stage/tests/runtime-results.json from real runs of tests/test_runtime.py.

Reads nothing but live results: it runs the suite twice (fresh interpreter each
time) and records the observed counts, then the per-test outcomes of run 1.
No result is fabricated; if a run fails the JSON records the failure.
"""
from __future__ import annotations
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

STAGE = Path(__file__).resolve().parents[1]
TESTS = STAGE / "tests" / "test_runtime.py"
OUT = STAGE / "tests" / "runtime-results.json"
SCRATCH = Path(os.environ.get("TMPDIR") or os.environ.get("TEMP") or ".")


def run():
    env = dict(os.environ)
    env["TMPDIR"] = str(SCRATCH)
    proc = subprocess.run([sys.executable, str(TESTS)], capture_output=True,
                          text=True, timeout=900, cwd=str(STAGE), env=env)
    return proc.returncode, proc.stdout + proc.stderr


def parse(output):
    m = re.search(r"^Ran (\d+) tests? in ([\d.]+)s", output, re.M)
    total = int(m.group(1)) if m else 0
    duration = float(m.group(2)) if m else 0.0
    failures = int(m.group(1)) if (m := re.search(r"failures=(\d+)", output)) else 0
    errors = int(m.group(1)) if (m := re.search(r"errors=(\d+)", output)) else 0
    skipped = int(m.group(1)) if (m := re.search(r"skipped=(\d+)", output)) else 0
    ok = bool(re.search(r"^OK", output, re.M))
    return {"total": total, "duration_s": duration, "failures": failures,
            "errors": errors, "skipped": skipped, "ok": ok,
            "passed": total - failures - errors - skipped}


def cases(output):
    rows = []
    for line in output.splitlines():
        m = re.match(r"^(test_\w+) \((__main__\.)?([\w.]+)\) \.\.\. (ok|FAIL|ERROR|skipped.*)$", line.strip())
        if m:
            rows.append({"test": m.group(1), "class": m.group(3).split(".")[-2] if "." in m.group(3) else m.group(3),
                         "outcome": "pass" if m.group(4) == "ok" else m.group(4).lower()})
    return rows


def stable(a, b):
    """Compare run outcomes only — wall-clock duration legitimately varies."""
    keys = ("total", "failures", "errors", "skipped", "ok", "passed")
    return all(a[k] == b[k] for k in keys)


def main():
    rc1, out1 = run()
    rc2, out2 = run()
    first, second = parse(out1), parse(out2)
    cases1 = cases(out1)
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "module": str(STAGE / "ctt_runtime.py"),
        "test_file": str(TESTS),
        "runner": "unittest (stdlib) — no pytest",
        "python": sys.version.split()[0],
        "runs": [
            {"run": 1, "returncode": rc1, **first},
            {"run": 2, "returncode": rc2, **second},
        ],
        "stable_across_runs": stable(first, second) and rc1 == rc2,
        "all_passed": rc1 == 0 and rc2 == 0,
        "counts": {"total": first["total"], "passed": first["passed"],
                   "failed": first["failures"], "errors": first["errors"],
                   "skipped": first["skipped"]},
        "cases": cases1,
        "raw_tail": out1.strip().splitlines()[-6:],
    }
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("all_passed", "stable_across_runs", "counts", "runs")}, indent=2))
    return 0 if payload["all_passed"] and cases1 else 1


if __name__ == "__main__":
    raise SystemExit(main())

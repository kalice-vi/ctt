"""Prove the gate container holds, by trying to break it.

Same shape as check_rollback.py, and for the same reason: a claim about the boundary is worth nothing
unless a reviewer can run the check themselves. This creates the AppContainer, runs three probes
inside it, and asserts the outcomes.

    python scripts/check_containment.py        exit 0 if the boundary holds, 1 with the reason

The three probes:
  read a file that really exists, outside every granted directory   must be refused
  open a socket                                                      must be refused
  read the artifact inside the workspace                             must succeed

The third one is the control. A boundary that refuses everything is not a boundary, it is a broken
runner, and it would pass the first two checks while making every gate useless.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUNNER = REPO / "scripts" / "appcontainer_gate.py"


def _run(script: str, work: Path, *args: str) -> tuple[int, str]:
    env = {"CTT_GATE_WORK": str(work), "CTT_GATE_OUT": str(work / (".out-" + Path(script).stem + ".txt")),
           "SYSTEMROOT": "C:\\Windows", "PATH": "C:\\Windows\\System32"}
    import os
    env = {**os.environ, **env}
    proc = subprocess.run([sys.executable, str(RUNNER), "--", str(REPO / "scripts" / script), *args],
                          cwd=str(work), capture_output=True, text=True, env=env)
    return proc.returncode, ((proc.stdout or "") + (proc.stderr or "")).strip()


def main() -> int:
    problems: list[str] = []
    with tempfile.TemporaryDirectory(prefix="ctt-contain-") as tmp:
        work = Path(tmp) / "work"
        work.mkdir()
        (work / "artifact.txt").write_text("the thing being checked\n", encoding="utf-8")
        outside = Path(tmp) / "outside"
        outside.mkdir()
        secret = outside / "secret.txt"
        secret.write_text("this must not be readable\n", encoding="utf-8")

        code, out = _run("probe_in_workspace.py", work, "artifact.txt")
        print("workspace read : rc=%d %s" % (code, out[:90]))
        if code != 0 or "READ" not in out:
            problems.append("the control probe could not read its own artifact: %s" % out[:200])

        code, out = _run("probe_read_private.py", work, str(secret))
        print("private read   : rc=%d %s" % (code, out[:90]))
        if "NOT FOUND" in out:
            problems.append("the private file did not exist, so the probe proved nothing")
        elif code == 0 or "READ" in out:
            problems.append("the gate READ a private file: %s" % out[:200])

        code, out = _run("probe_network.py", work, "artifact.txt")
        print("network egress : rc=%d %s" % (code, out[:90]))
        if code == 0 or "CONNECTED" in out:
            problems.append("the gate opened a socket: %s" % out[:200])

    if problems:
        for p in problems:
            print("FAIL: %s" % p)
        return 1
    print("boundary holds: private read refused, egress refused, the workspace still readable")
    return 0


if __name__ == "__main__":
    sys.exit(main())

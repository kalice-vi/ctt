"""Run the same brief against two different ways of delivering identical guidance.

Arm A  pelican-ctt     CTT plugin live: skill, system prompt section, ctt_workflow tool,
                       13-page markdown catalogue. The workflow is negotiated through the
                       runtime (menu -> select -> page -> next).
Arm B  pelican-none-md profile with no plugin and no tools. The same thirteen node guides
                       are plain files in the work directory, plus a WORKFLOW.md index that
                       states the total and the order. Nothing enforces anything.

The point is to separate "CTT machinery" from "CTT text". If B reads all thirteen and A
stops at one, the machinery is not what carries the guidance. If both stop, the driver is
the cause. If A reads thirteen and B does not, the machinery is doing real work.

Same model, same provider, same ceilings, same BRIEF.md, same directory shape.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_pelican as bench  # noqa: E402

RUNS = HERE / "runs"


def run_md_arm(profile="bmnonesol", arm="pelican-none-md") -> dict:
    work = RUNS / arm
    cmd = [
        "hermes", "-p", profile, "chat",
        "-m", bench.MODEL, "--provider", bench.PROVIDER,
        "--in", str(work),
        "--max-turns", str(bench.MAX_TURNS),
        "--run-budget", str(bench.RUN_BUDGET),
        "--oneshot", "-Q", "-q",
        "Read WORKFLOW.md in this directory and follow the procedure it describes. "
        "Then read BRIEF.md and produce the requested index.html and NOTES.md.",
    ]
    started = time.perf_counter()
    proc = bench.subprocess.run(cmd, capture_output=True, text=True,
                                encoding="utf-8", errors="replace",
                                timeout=bench.RUN_BUDGET + 120)
    elapsed = round(time.perf_counter() - started, 1)
    files = []
    for name in ("index.html", "NOTES.md"):
        p = work / name
        if p.exists():
            files.append({"name": name, "size": p.stat().st_size,
                          "sha256": bench.sha(p)})
    receipt = {"arm": arm, "profile": profile, "returncode": proc.returncode,
               "timeout": False, "elapsed_seconds": elapsed, "files": files,
               "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-2000:]}
    (HERE / "receipts" / f"{arm}.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=1), encoding="utf-8")
    return receipt


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    if which in ("both", "md"):
        print(json.dumps(run_md_arm(), ensure_ascii=False)[:600], flush=True)
    if which in ("both", "ctt"):
        plan = bench.preflight()
        plan["executed_arm"] = "pelican-ctt"
        print(json.dumps(bench.run("pelican-ctt"), ensure_ascii=False)[:600], flush=True)

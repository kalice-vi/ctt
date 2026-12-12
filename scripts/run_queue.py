#!/usr/bin/env python3
"""Run a queue of bench arms one at a time, in order, recording what each one actually did.

Two arms on one profile cannot run together: they share the profile's plugin code, its catalog sync
and its mission store, so two concurrent runs are not two experiments and neither result can be
attributed. run_arm.py already refuses the second one. This runner exists so a long list can be
started once and left alone, without a second process racing the lock and without a human (or an
agent) having to poll every twenty minutes.

It refuses to start while any arm is already live, so attaching it to a running round is safe, and it
verifies before each launch that the catalog mirrors agree - a queue that silently starts a run whose
catalog differs from the receipts before it produces a series nobody can compare.

Usage:
    python scripts/run_queue.py --round 534 village-none village-superpowers harbour-none
    python scripts/run_queue.py --round 534 --file queue.txt

Writes one JSON line per finished arm to --record (default: queue-<round>.jsonl) so a partial queue
interrupted halfway still leaves an honest account of what ran.
"""
import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parent.parent
SCRATCH = pathlib.Path(os.path.expanduser("~")) / "AppData/Local/hermes/cache/scratch"
LOCK = (pathlib.Path(os.path.expanduser("~"))
        / "AppData/Local/hermes/profiles/bmskillsol/plugin-data/ctt/bench-arm.lock")


def digest(root: pathlib.Path) -> str:
    """Same construction as run_arm.py's catalog_sha256 - path then content, no separator - so the
    number printed here can be compared against a receipt instead of being a second opinion."""
    h = hashlib.sha256()
    for p in sorted(root.rglob("*.md")):
        h.update(str(p.relative_to(root)).replace("\\", "/").encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def live_arms() -> int:
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "@(Get-CimInstance Win32_Process | Where-Object {$_.Name -like 'python*' -and $_.CommandLine -like '*run_arm.py*'}).Count"],
        capture_output=True, text=True, timeout=60,
    )
    raw = out.stdout.strip()
    return int(raw) if raw.isdigit() else -1


def wait_for_clear(poll: int = 60) -> None:
    """Block until no arm is running. -1 (cannot tell) also blocks: two arms at once is worse than
    a queue that starts late."""
    while True:
        n = live_arms()
        if n == 0:
            return
        shown = "an unknown number of" if n < 0 else str(n)
        print(f"  waiting: {shown} arm process(es) live", flush=True)
        time.sleep(poll)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--record", default=None)
    ap.add_argument("--file", help="file with one arm name per line")
    ap.add_argument("arms", nargs="*")
    args = ap.parse_args(argv[1:])

    arms = list(args.arms)
    if args.file:
        arms += [l.strip() for l in pathlib.Path(args.file).read_text(encoding="utf-8").splitlines()
                 if l.strip() and not l.startswith("#")]
    if not arms:
        print("no arms given", file=sys.stderr)
        return 2

    record = pathlib.Path(args.record or REPO / f"queue-{args.round}.jsonl")

    catalog = digest(REPO / "md-catalog")
    print(f"catalog {catalog}")
    check = subprocess.run([sys.executable, str(REPO / "scripts" / "sync_catalog.py"), "--check"],
                           capture_output=True, text=True, timeout=120)
    if check.returncode != 0:
        print("mirrors disagree with md-catalog; a queue started now produces uncomparable receipts",
              file=sys.stderr)
        print(check.stdout, check.stderr, file=sys.stderr)
        return 2

    for i, arm in enumerate(arms, 1):
        wait_for_clear()
        # The lock file is truncated, not deleted, by run_arm.py, so a zero-byte lock from a finished
        # arm is normal and must not be treated as a live claim.
        if LOCK.exists():
            try:
                LOCK.write_text("", encoding="utf-8")
            except OSError:
                pass  # held by a dying process; wait_for_clear already said nothing is running

        log = SCRATCH / f"arm-r{args.round}-{arm}.log"
        print(f"[{i}/{len(arms)}] {arm}  -> {log.name}", flush=True)
        started = time.time()
        with log.open("w", encoding="utf-8") as fh:
            proc = subprocess.run(
                [sys.executable, str(REPO / "scripts" / "run_arm.py"), arm, "--round", str(args.round)],
                stdout=fh, stderr=subprocess.STDOUT, cwd=str(REPO),
            )
        elapsed = time.time() - started

        row = {"arm": arm, "round": args.round, "returncode": proc.returncode,
               "elapsed_s": round(elapsed, 1), "catalog_sha256": catalog}
        try:
            receipt = json.loads(log.read_text(encoding="utf-8"))
            row["artifact"] = receipt.get("artifact")
            row["receipt_catalog_sha256"] = receipt.get("catalog_sha256")
            row["catalog_matches"] = receipt.get("catalog_sha256") == catalog
            row["repo_commit"] = receipt.get("repo_commit")
            row["repo_commit_after_run"] = receipt.get("repo_commit_after_run")
            row["commit_stable"] = receipt.get("repo_commit") == receipt.get("repo_commit_after_run")
        except json.JSONDecodeError:
            row["receipt"] = "unparseable"
        with record.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        print(f"    rc={proc.returncode} {elapsed/60:.1f} min", flush=True)

    print(f"\nqueue done -> {record}")
    done = [json.loads(l) for l in record.read_text(encoding="utf-8").splitlines() if l.strip()]
    bad = [d for d in done if d.get("returncode") != 0 or d.get("catalog_matches") is False
           or d.get("commit_stable") is False]
    print(f"{len(done)} arms, {len(bad)} with problems")
    for d in bad:
        print(f"  {d['arm']}: rc={d.get('returncode')} catalog_matches={d.get('catalog_matches')} "
              f"commit_stable={d.get('commit_stable')}")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

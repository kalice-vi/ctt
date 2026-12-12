#!/usr/bin/env python3
"""Sync md-catalog to its three mirrors, or refuse to.

A catalog that changes while an arm is running makes that run unattributable: half its nodes
were read under one version and half under another. Twice now a mid-flight sync has cost a
round. This script refuses to sync while an arm holds the lock, and verifies every mirror
matches afterwards.

Usage:
    python scripts/sync_catalog.py            # sync if no arm is running
    python scripts/sync_catalog.py --check    # verify mirrors match, change nothing
    python scripts/sync_catalog.py --force    # sync anyway, print a loud warning
"""
import argparse
import hashlib
import os
import pathlib
import shutil
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
SOURCE = REPO / "md-catalog"
MIRRORS = [
    REPO / "skills" / "ctt-3tier" / "md-catalog",
    pathlib.Path(os.path.expanduser("~")) / "AppData/Local/hermes/plugins/ctt/.hermes-plugin/md-catalog",
    pathlib.Path(os.path.expanduser("~")) / "AppData/Local/hermes/plugins/ctt/.hermes-plugin/skills/ctt-3tier/md-catalog",
]
LOCK = pathlib.Path(os.path.expanduser("~")) / "AppData/Local/hermes/profiles/bmskillsol/plugin-data/ctt/bench-arm.lock"


def digest(root: pathlib.Path) -> str:
    """Hash of every .md under root, path-ordered so two trees compare equal.

    Byte-for-byte the same construction as run_arm.py's catalog_sha256 (path then content, no
    separator), so a hash printed here can be compared directly against a receipt. A different
    construction produces a different digest for the same tree, which reads as a mismatch that
    is not one - a check that lies is worse than no check.
    """
    h = hashlib.sha256()
    for p in sorted(root.rglob("*.md")):
        h.update(str(p.relative_to(root)).replace("\\", "/").encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def arm_is_running() -> bool:
    """True when a run_arm.py process exists. The lock file alone is unreliable: run_arm.py
    truncates it rather than deleting it, so a stale zero-byte lock outlives the process."""
    try:
        import subprocess
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "@(Get-CimInstance Win32_Process | Where-Object {$_.Name -like 'python*' -and $_.CommandLine -like '*run_arm.py*'}).Count"],
            capture_output=True, text=True, timeout=30,
        )
        return out.stdout.strip().isdigit() and int(out.stdout.strip()) > 0
    except Exception:
        # Cannot tell -> treat as running. A skipped sync is cheap; an invalidated round is not.
        return True


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify only")
    ap.add_argument("--force", action="store_true", help="sync even while an arm runs")
    args = ap.parse_args(argv[1:])

    src = digest(SOURCE)
    print(f"source  {src}")

    if args.check:
        bad = [m for m in MIRRORS if not m.exists() or digest(m) != src]
        for m in MIRRORS:
            state = "ok" if m.exists() and digest(m) == src else "MISMATCH"
            print(f"  {state:8s} {m}")
        return 0 if not bad else 1

    if arm_is_running():
        if not args.force:
            print("REFUSED: run_arm.py is running. A catalog change now makes that run "
                  "unattributable -- half its nodes read one version, half another.", file=sys.stderr)
            print("Wait for the arm to finish, or pass --force to accept the loss.", file=sys.stderr)
            return 2
        print("WARNING: syncing during a live arm (--force). This run will not be citable.",
              file=sys.stderr)

    for m in MIRRORS:
        if m.exists():
            shutil.rmtree(m)
        shutil.copytree(SOURCE, m)
        got = digest(m)
        if got != src:
            print(f"FAILED to sync {m}: {got} != {src}", file=sys.stderr)
            return 1
        print(f"  synced  {m}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

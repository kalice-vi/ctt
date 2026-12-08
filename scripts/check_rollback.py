"""Re-measure the rollback evidence, now, on a clean tree.

A stored measurement goes stale with the next commit - the fourth reader rejected exactly that, and
the record had said so in its own text. So the evidence is a command instead of a number.

    python scripts/check_rollback.py           exit 0 if the rollback is intact, 1 with the reason

It checks three things and prints what it saw:
  1. local HEAD equals the remote tip, so every local commit is published;
  2. every commit in the phase range is an ancestor of that remote tip;
  3. `git revert` of the whole range applies cleanly, measured in a throwaway worktree so the
     working tree of the caller is never touched.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BASE = "1534295"                      # the commit the refactor plan landed on
BRANCH = "bench/loop-20261205"


def _git(*args, cwd: Path = REPO) -> tuple[int, str]:
    proc = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def main() -> int:
    problems: list[str] = []

    code, head = _git("rev-parse", "HEAD")
    code2, remote = _git("ls-remote", "origin", f"refs/heads/{BRANCH}")
    remote_tip = remote.split()[0] if remote else ""
    print("local HEAD : %s" % head[:12])
    print("remote tip : %s" % (remote_tip[:12] or "(unreachable)"))
    if not remote_tip:
        problems.append("the remote tip could not be read")
    elif head != remote_tip:
        problems.append("HEAD %s is not the remote tip %s" % (head[:12], remote_tip[:12]))

    code, revlist = _git("log", "--format=%h", f"{BASE}..HEAD")
    commits = [c for c in revlist.splitlines() if c.strip()]
    unpublished = []
    for commit in commits:
        if remote_tip:
            rc, _ = _git("merge-base", "--is-ancestor", commit, remote_tip)
            if rc != 0:
                unpublished.append(commit)
    print("phase commits: %d, unpublished: %s" % (len(commits), unpublished or "none"))
    if unpublished:
        problems.append("%d phase commits are not on the remote: %s"
                        % (len(unpublished), ", ".join(unpublished)))

    worktree = Path(tempfile.mkdtemp(prefix="ctt-rollback-")) / "wt"
    try:
        rc, out = _git("worktree", "add", "--detach", str(worktree), remote_tip or "HEAD")
        if rc != 0:
            problems.append("could not create the throwaway worktree: %s" % out)
        else:
            rc, out = _git("revert", "--no-commit", f"{BASE}..HEAD", cwd=worktree)
            rc_status, status = _git("status", "--porcelain", cwd=worktree)
            touched = len([l for l in status.splitlines() if l.strip()])
            print("range revert: rc=%d, %d files changed" % (rc, touched))
            if rc != 0:
                problems.append("the range revert does not apply cleanly: %s" % out[:200])
    finally:
        _git("worktree", "remove", "--force", str(worktree))
        shutil.rmtree(worktree.parent, ignore_errors=True)

    if problems:
        for problem in problems:
            print("FAIL: %s" % problem)
        return 1
    print("rollback intact: HEAD published, every phase commit reachable, range reverts clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())

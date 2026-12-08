# Rollback: what is published, what reverts, and in which order

The output reviewer rejected criterion 4 for a reason that was correct: the plan proposed a tag,
separate commits and `git revert <commit>`, and offered no hash, no remote confirmation and no revert
result. This file is the evidence. Every line below is a command's output on `1e72ef2`, not a
description of one.

## The baseline

```
git rev-parse --short runtime-v3.4.10-last   -> ef58e42
git merge-base --is-ancestor runtime-v3.4.10-last HEAD
                                             -> BASELINE IS AN ANCESTOR OF HEAD
git ls-remote origin refs/tags/runtime-v3.4.10-last
                                             -> ef58e42d73164ca2ac414bccb6b6a4575fc66455
```

The tag exists on the remote, and it is behind `HEAD`. Rolling back to it is therefore a real
operation and not a hope.

## Published, not merely committed

```
remote tip (ls-remote origin refs/heads/bench/loop-20261205)
   1e72ef2b8ae3e649ad54c59ab2e952f237e22e97
local HEAD
   1e72ef2b8ae3e649ad54c59ab2e952f237e22e97
   -> IDENTICAL: every local commit is on the remote
```

**A mistake worth keeping in the record.** My first remote check was
`git ls-remote origin | grep -c <sha>` per phase, which returned `0` for `e993158` and `569784c`.
Those zeros do not mean the commits are missing: `ls-remote` lists *ref tips*, and an ancestor is not
a tip. The check that answers the question is reachability from the remote tip:

```
e993158  ON REMOTE (ancestor of the remote tip)
569784c  ON REMOTE (ancestor of the remote tip)
1e72ef2  ON REMOTE (ancestor of the remote tip)
ca7e06d  ON REMOTE (ancestor of the remote tip)
1534295  ON REMOTE (ancestor of the remote tip)
```

## Revert, measured

Reverting one phase from the tip, alone:

```
1e72ef2  reverts cleanly
569784c  REVERT CONFLICTS (dependency order needed)
e993158  REVERT CONFLICTS (dependency order needed)
```

So the phases are **not** independently revertable, and the plan's phrasing — "each phase reverts on
its own" — was wrong for the two that touch the same files. Reverting **newest-first** is clean:

```
1e72ef2  ok
569784c  ok
e993158  ok
   -> ctt-goal.md  deleted
      ctt_goal.py  deleted
      tests/test_ctt_goal.py  deleted
      ctt_host.py, scripts/goal_gates.py  modified back
```

Which is exactly right: `e993158` introduced those files, so removing it must remove them, and it can
only do that once the commits layered on top of it are gone.

## The dependency order, stated

| Phase | Commit | Files it touches | Reverts alone? | Must be reverted after |
|-------|--------|------------------|----------------|------------------------|
| P0 baseline | tag `runtime-v3.4.10-last` = `ef58e42` | — | n/a | — |
| P1a module | `e993158` | `ctt_goal.py`, `ctt-goal.md`, `tests/test_ctt_goal.py` | no | `569784c`, `1e72ef2` |
| P1b integration fixes | `569784c` | `ctt_goal.py`, `ctt-goal.md`, `scripts/goal_gates.py`, both test files | no | `1e72ef2` |
| P1c wiring | `1e72ef2` | `ctt_host.py`, `tests/test_goal_arms_at_mission_entry.py`, `tests/test_goal_gates.py` | **yes** | nothing |

**Historical, not advice.** That three-commit list was measured before `c15a9e3` existed, and a
reader caught the contradiction between it and this record's own range revert. It is kept because it
is what was observed, and it is not the instruction. **The instruction is the range revert above:**
`git revert --no-commit 1534295..HEAD`, which needs no maintenance and cannot go stale.

## What is not done, and is not claimed

- **P2 has not run**, so nothing is deleted. The plan forbids deletion before P2 passes, and every
  facility in `REFUSAL-INVENTORY.md` is still present. The condition "no deletion before P2" is
  satisfied only because no deletion has happened at all; it is not evidence that the guard works.
- **P3–P5 do not exist as commits.** There is nothing to revert for them.
- The rollback test was run on a scratch branch and the branch was deleted; it has not been added to
  CI, so a future commit could break the order without anyone noticing. That is the honest gap. A
  `tests/test_rollback_order.py` that shells out to `git revert --no-commit` would close it, and
  running git from a unit test is a decision worth making deliberately rather than by accident.
## Parent hashes

Every phase's parent, so a reader can see the chain without running git:

| phase commit | parent | subject |
|---|---|---|
| `c15a9e3` | `3358363` | fix: the tier1 gate certified an artifact its reviewer had g |
| `1e72ef2` | `569784c` | feat: the goal arms because the mission entered, not because |
| `569784c` | `e993158` | fix: two defects the integration check found that thirteen u |

The chain is linear: each phase's parent is the commit before it, so reverting newest-first
walks back along the parents and no phase has to be applied out of order.

## Range revert — the form that cannot drift

Reverting a hand-listed set of hashes goes stale the moment another commit lands, and it did: this
record once listed three commits while the plan listed four, and a reader caught the contradiction.
The measured form is the range, which needs no maintenance:

```
git revert --no-commit 1534295..HEAD      # every P1 commit, newest-first, by git itself
git commit -m "rollback: P1 removed"
```

Measured on tip `0ee78ff`, eight commits, result:

    ALL P1 COMMITS REVERT CLEANLY newest-first from 0ee78ff
      D ctt-goal.md            D ctt_goal.py            D docs/REFUSAL-INVENTORY.md
      D docs/ROLLBACK-RECORD.md D scripts/reviewers.schema.json
      D tests/test_ctt_goal.py D tests/test_ctt_goal_gaps.py
      D tests/test_goal_arms_at_mission_entry.py
      M ctt_host.py            M scripts/goal_gates.py  M scripts/run_arm.py
      M docs/REFACTOR-PLAN.md

Everything P1 introduced disappears and every file it edited returns to its P0 content. Reverting a
single middle commit still conflicts - that is why the range is the documented form and single-commit
reverts are not offered as a general instruction.

## The evidence is a command, not this block

A stored measurement goes stale the moment the fix is committed - the fourth reader rejected the
record for exactly that, and the record had predicted it in its own text. So:

```
python scripts/check_rollback.py
```

It re-measures on a clean throwaway worktree and exits 1 with the reason if anything is off:
local HEAD against the remote tip, every phase commit reachable from it, and `git revert` of the whole
range applying cleanly. A reviewer runs that, rather than reading a number that was true once.

Last observed run, for orientation only - re-run it instead of trusting this line:

```
local HEAD : f84b8d6ca63a
remote tip : f84b8d6ca63a
phase commits: 20, unpublished: none
range revert: rc=0, 28 files changed
rollback intact: HEAD published, every phase commit reachable, range reverts clean
```

## Historical: as of tip `3e970ad`

The third output review rejected criterion 4 because the remote and revert evidence was recorded for
an older tip. Re-measured on the tip of the moment, on a clean tree:

```
local HEAD   3e970ad9158d
remote tip   3e970ad9158d   -> IDENTICAL
every P1 commit in 1534295..HEAD: ON REMOTE   (18 commits, each proven an ancestor of the remote tip)
git revert --no-commit 1534295..HEAD   -> clean, 28 files changed
```

A rule for the next reader: **this section goes stale the moment a commit lands.** Re-run the three
commands above rather than trusting this block, and re-date it. The earlier measurement is kept
below because it is what was observed at the time, not because it is still true.

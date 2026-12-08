# The CTT goal, and what it will not close on

This file is the **declaration**. The goal module reads its gates from here, so a gate is added,
changed or removed by editing markdown — never by editing Python. `scripts/goal_gates.py` supplies
the three checks; nothing about which checks run, or in what order, is compiled into the module.

## When a review refuses to rule on the one-word goal

The goal this file declares is answered by a judge, and a judge is a model reading a sentence. The
sentence is:

> The task's artifact is complete against its accepted criteria, and every Tier 1 criterion carries
> a verdict from a reviewer other than the run.

A judge can only answer that if the evidence is on disk, which is why the gates run first.

## The gates

```ctt-gates
- pages: python {repo}/scripts/goal_gates.py pages {work}
- tier1: python {repo}/scripts/goal_gates.py tier1 {work}
- reviewers: python {repo}/scripts/goal_gates.py reviewers {work}
```

Order matters and is deliberate: `pages` before `tier1` before `reviewers`. A run that has not read
the pages stating its requirements cannot have settled criteria, and a run whose criteria were never
settled has nothing for a reviewer to have graded. When a gate fails, its own output becomes the
continuation prompt and the judge is not consulted at all.

## Numbers

```ctt-goal-settings
max_consecutive_failures = 3
```

## What the judge may answer

`done` — every Tier 1 criterion carries a met verdict from a separate reviewer, all gates green.
`continue` — nothing is red, and the work is not finished; say what to do next.
`blocked` — it cannot be finished without something the run cannot supply; say exactly what.
`wait` — a delegated reviewer or a background process is still running; name it.

## Numbers a reader can change here rather than in code

- a gate's timeout: append ` | timeout_seconds=60` to its line in the block above; default 300.
- how many judge failures in a row before the goal pauses rather than continues: **3**.

Nothing in this file is a gate on *starting* work. A red gate withholds a claim of completion; it
never stops the run from taking the next step, and the module is written so that a judge error
continues rather than halts.

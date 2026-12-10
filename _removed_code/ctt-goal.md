# The CTT goal, and what it will not close on

This file is the **declaration**. The goal module reads its gates from here, so a gate is added,
changed or removed by editing markdown — never by editing Python. `scripts/goal_gates.py` supplies
the four checks; nothing about which checks run, or in what order, is compiled into the module.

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
- tiers: python {repo}/scripts/goal_gates.py tiers {work}
- reviewers: python {repo}/scripts/goal_gates.py reviewers {work}
- prereg: python {repo}/scripts/goal_gates.py prereg {work}
```

Order matters and is deliberate: `pages` before `tier1` before `tiers` before `reviewers`. A run that has not read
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


## Why `tiers` exists, and what it cost to learn

`tier1` asks whether the floor is met. It cannot ask whether the other two depths were ever written,
because it only ever looks at Tier 1 - and so every gate was green on rounds 86 and 87 while no arm had
written a single Tier 3 criterion:

```
r86 village-cttskill   Tier 1: 7   Tier 2: 0   Tier 3: 0
r86 harbour-cttskill   Tier 1: 6   Tier 2: 0   Tier 3: 0
r87 pelican-cttskill   Tier 1: 3   Tier 2: 1   Tier 3: 0
```

Three tiers is not decoration. Tier 1 is what must be true or the work is wrong; Tier 2 is the quality
it is supposed to reach; Tier 3 is the finish that distinguishes it from something adequate. A run that
only writes Tier 1 has written a list of minimums and called it a plan, and `tier1` will happily report
that every minimum is met.

`tiers` refuses that: every tier must have at least one criterion, and every criterion must carry a
verdict. A criterion nobody graded is a criterion nobody measured.

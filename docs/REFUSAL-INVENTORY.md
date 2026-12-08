# Every facility in CTT that decides whether a run may continue, close or grade

The output reviewer's first finding was that `REFACTOR-PLAN.md` lists *several* removals and calls
that an inventory. It is right. This file is the inventory, produced by scanning the source rather
than by recollection, and it says what happens to each facility and whether that has happened yet.

**Status line, unflattering on purpose: nothing is deleted yet.** The plan forbids deletion before
the P2 measurement passes, and P2 has not run. Every row below is therefore at its *planned*
disposition, not its current one. A reader who assumed this refactor had already removed the
refusals is exactly the reader this line is for.

## Scope, and what is deliberately outside it

Scanned: `ctt_runtime.py`, `ctt_workflows.py`, `ctt_workflow_service.py`, `ctt_host.py`,
`ctt_policy.py`, `ctt_context.py`.

A raw grep for refusal-shaped lines returns **412 hits**, and almost all of them are *input
validation*: path traversal outside a bundle, symlinks in a bundle path, privacy object budgets,
contract-hash mismatch, "mission belongs to another session". Those are ordinary correctness and
they stay. Folding them into this inventory would make the number look like a problem and the
refactor look reckless.

What this inventory covers is the narrow, expensive machinery: the code that decides whether a run
may **advance a page, close a mission, or write a grade**. Twelve symbols in four files, as scanned
on `1e72ef2`.

## The inventory

| # | Facility | Where | What it does today | Planned disposition | Done? |
|---|----------|-------|--------------------|---------------------|-------|
| 1 | `close_task` | `ctt_runtime.py:2640` | Refuses to close a mission whose Tier 1 criteria lack `done-review` | **replace** — the `tier1` gate | no |
| 2 | `done-review` accounting | `ctt_runtime.py:314` and 6 more | Names the criteria still lacking a verdict so the close can refuse | **replace** — gate output | no |
| 3 | `goal_progress` notice | `ctt_runtime.py:2812` | Per-turn text telling the run how many pages are unread | **replace** — the `pages` gate | no |
| 4 | `_merge_plan` | `ctt_runtime.py:1033` | Reconciles a plan revision, silently keeping the older criteria | **delete** — it hides the state it was meant to reconcile | no |
| 5 | `record_intake` | `ctt_runtime.py:2604` | Records the turn that opened a mission | **retain** — it is provenance, not a decision | n/a |
| 6 | `enable_pyramid` | `ctt_runtime.py:2173` | Turns the walk on, and is where the goal now arms | **retain**, and **extend** (`_arm_goal`) | **yes** — `1e72ef2` |
| 7 | `_refuse` | `ctt_workflow_service.py:542` | Builds the page-advance refusal text | **replace** — gates, not page counting | no |
| 8 | `_adopt_or_refuse` | `ctt_workflow_service.py:638` | Adopts a page id or refuses it as stale/replayed | **retain the stale/replayed check** (it stops replay), **delete the page-count branch** | no |
| 9 | `grade` | `ctt_workflow_service.py:2011` | Lets the mission owner stamp `done-review` | **retain** — this is the judge's seat, and the goal now asks it rather than the page walk | no |
| 10 | `_WORKFLOW_REFUSAL` | `ctt_host.py:26` | Per-session memory of a workflow refusal | **delete** — a refusal that has to be remembered is the machinery being removed | no |
| 11 | `machinery_text` | `ctt_policy.py:71` | Detects gateway machinery text so it is not treated as user work | **retain** — it prevents a whole class of misintake | n/a |
| 12 | `is_continuation` | `ctt_policy.py:196` | Decides whether a message continues the current goal or starts a new mission | **retain** — the goal does not do this job | n/a |

Twelve facilities: **3 replace, 3 delete, 5 retain, 1 already extended**. The refactor's claim is
not that CTT has no refusals — it is that the *continuation* decision moves from page counting and
per-turn text into three deterministic gates plus a judge that is not the run.

## Why `grade` is retained

This is the one that looks inconsistent, so it is stated plainly. `grade` is the seat where a
verdict is written. The defect the refactor fixes was never that a seat existed — it was that the
run could fill the seat itself and that the seat only opened after the walk was over. The goal now
asks the reviewer at the point where a red gate would stop it, and `grade` records the answer. The
seat stays; who may sit in it, and when, changes.

## How this file stays true

`tests/test_refusal_inventory.py` re-runs the scan and fails if a continuation-control symbol exists
that this table does not name, or if a row names a symbol the source no longer has after a deletion
phase lands. A table that drifts from the code is worse than no table, because it reads as evidence.
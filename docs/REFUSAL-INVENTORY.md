# Every facility in CTT that decides whether a run may continue, close or grade

The output reviewer's first finding was that `REFACTOR-PLAN.md` lists *several* removals and calls
that an inventory. It is right. This file is the inventory, produced by scanning the source rather
than by recollection, and it says what happens to each facility and whether that has happened yet.

**Status line: the deletions landed.** The plan held them until P2 measured the arms, and the user
ruled directly instead — `goal_progress` at stop time plus the node prompts carry what these facilities
did, so they were removed rather than kept waiting for a measurement. Rows marked *deleted* below are
gone from the source; the ones marked *retain* are ordinary correctness or provenance and stay.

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
| 1 | `close_task` | `ctt_runtime.py` | Refused to close a mission whose Tier 1 criteria lack `done-review` | **deleted** — the `tier1` gate reports the same thing without stopping the run | **yes** |
| 2 | `done-review` accounting | `ctt_runtime.py` and 6 more | Names the criteria still lacking a verdict | **kept as measurement** — it is what `goal_progress` and the `tier1` gate report; nothing refuses on it | **yes** |
| 3 | `goal_progress` notice | `ctt_runtime.py` | Told the run, in every tool result, how much it still owed | **moved to stop time** — the tool result now carries only the tool's own state; the goal text is sent once per turn by `pre_verify`, the way Hermes' `/goal` does it | **yes** |
| 4 | `_merge_plan` | `ctt_runtime.py` | Reconciled a plan revision, silently keeping the older criteria | **deleted** | **yes** |
| 5 | `record_intake` | `ctt_runtime.py:2604` | Records the turn that opened a mission | **retain** — it is provenance, not a decision | n/a |
| 6 | `enable_pyramid` | `ctt_runtime.py:2173` | Turns the walk on, and is where the goal now arms | **retain**, and **extend** (`_arm_goal`) | **yes** — `1e72ef2` |
| 7 | `_refuse_rejected_retry` | `ctt_workflow_service.py` | Refused to spend another inference on an unchanged, previously rejected packet | **deleted** | **yes** |
| 8 | `_adopt_or_refuse` | `ctt_workflow_service.py` | Adopted a catalogue revision or refused the advance | **deleted** — the page list a mission selected is the list it walks; a moved page is re-read, not refused | **yes** |
| 9 | `grade` | `ctt_workflow_service.py:2011` | Lets the mission owner stamp `done-review` | **retain** — this is the judge's seat, and the goal now asks it rather than the page walk | no |
| 10 | `_WORKFLOW_REFUSAL` | `ctt_host.py` | Remembered a workflow refusal so stop-time continuation could name it | **deleted** — the refusals it named are gone | **yes** |
| 11 | `machinery_text` | `ctt_policy.py:71` | Detects gateway machinery text so it is not treated as user work | **retain** — it prevents a whole class of misintake | n/a |
| 12 | `is_continuation` | `ctt_policy.py:196` | Decides whether a message continues the current goal or starts a new mission | **retain** — the goal does not do this job | n/a |

Twelve facilities: **5 deleted, 1 moved to stop time, 2 kept as measurement, 4 retained**. The refactor's claim is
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

## The goal's states, and why they are Hermes' states

A goal that could only answer *met / not met* could not tell a run that had finished from one that
had quietly stopped being nudged - and every round of the bench that looked inexplicable looked that
way for exactly this reason. The states are therefore Hermes' `/goal` states, spelled the same way,
and they are entered in the same order:

| Status | Entered when | Continuation? |
|--------|--------------|---------------|
| `active` | work is owed and nothing is in the way | yes |
| `active` + parked | a barrier is set: live background handles, live delegations, a deadline | **no** - and no turn is spent being told to wait |
| `paused` | the turn budget ran out, the judge was unreachable, or the judge ruled the goal unachievable (`blocked`) | no |
| `done` | gates green and every Tier 1 criterion carries a `done-review` | no |
| `cleared` | the goal was removed | no |

Two details carry the weight. **Gates run before the verdict**: a red gate is deterministic evidence
that the goal is not done, so a judge is never asked to overrule a measurement. **`blocked` is not
`done`**: a judge ruling the goal unachievable pauses it with the reason visible, instead of burning
the budget or being waved through as complete.

CTT's barrier is a count of live background handles, not a pid or a session id - CTT's handles
(`proc_*`, `call_*`) carry neither, and the host removes a handle when its completion notice
arrives, so "still listed" is "still running". The field is named `waiting_on_handles` rather than
reusing Hermes' `waiting_on_pid` because it is a different observation, and a parity claim that
renamed it would be false.


## What wiring the states found

Two defects, both found by asking the machine rather than the artifact, and both stated here because
the alternative is a document that reads as evidence for a system that never ran.

**The internal goal had never been armed.** `_arm_goal` wrote `goal_armed` (and `goal_arm_failed`)
through `Registry.checkpoint`, whose `EVENT_KINDS` did not contain either name - so `checkpoint`
raised `unknown event kind`. Every mission therefore raised inside the arming path, and the failure
record, written with a second unknown kind, raised too and was swallowed by its own `except`. The
journal holds **zero** arm records across every mission, which is what "never armed" looks like from
the outside. The kinds are now in `EVENT_KINDS` and all three (`goal_armed`, `goal_state`,
`goal_arm_failed`) were verified by writing them through the real registry and reading them back.

**The declaration was never shipped.** `sync_plugin_code` copied `ctt_*.py`, `catalog_contract.py`
and `plugin.yaml` - not `ctt-goal.md`, which is where the goal reads its gates from. So even with
the kind fixed, `arm()` would have raised on a missing declaration in every profile and in the
installed plugin. It is now copied, present in all three locations, and `arm()` was run against each
one: five gates read from markdown (`pages`, `tier1`, `tiers`, `reviewers`, `prereg`).

A third change makes the states visible rather than merely computed: `pre_verify` journals a
`goal_state` event **on a transition**, so paused/done/parked is auditable after the fact. A state
that did not move is not an event, and a journal that repeats the same status every turn is a
journal nobody reads.

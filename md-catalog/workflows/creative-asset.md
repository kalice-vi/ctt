---
id: creative-asset
title: Creative asset
tiers: [standard, controlled]
risk: local
---

# Creative asset

Produce a single visual asset judged on how it looks rather than how it computes: poster, key art, cover, icon set, illustration. Decide the look before drawing, then review the rendered result against the brief.

## Read one node at a time

This file is the whole plan and is deliberately small. Each step names the node to open and
the condition that makes it worth opening. **Open a node only when its condition is true,
and at the moment you reach that step** — do not load the rest of the plan in advance. A
node opened early is tokens spent on advice for work not yet done, and it crowds out the
artifact itself.

If a step is skipped, say which condition failed. Do not silently skip a row.

| # | step | node | open when |
|---|------|------|-----------|
| 1 | authority | `nodes/required/authority` | always - first, once per task: write the brief, then who decides and what a gate may do |
| 2 | policy | `nodes/required/policy` | always — the rules this run is held to, and what the user must approve |
| 3 | contract | `nodes/optional/contract` | the brief is ambiguous, or names more than one deliverable |
| 4 | design-plan | `nodes/required/design-plan` | always — you are planning before building, in three tiers |
| 5 | review-input | `nodes/required/review-input` | always — tiers 1-2 are reviewed before any artifact exists |
| 6 | build-write | `nodes/required/build-write` | always — you are about to write the artifact |
| 7 | build-verify | `nodes/required/build-verify` | always — before claiming the artifact works |
| 8 | review-visual | `nodes/optional/review-visual` | always — a creative deliverable is looked at, at its real size |
| 9 | review-output | `nodes/required/review-output` | always — an independent reviewer grades it; only that grade closes the goal |
| 10 | goal | `nodes/required/goal` | always - after review-output: write the goal into the mission file, run the gates, read the judge, and only call it done when every Tier 1 criterion is met |
| 11 | delivery-emit | `nodes/optional/delivery-emit` | always — you are presenting the result to the user |
| 12 | workflow-audit | `nodes/required/workflow-audit` | always, last — write down the friction, contradictions and blockers this run met, so the guide can be fixed |

Every one of them either changes what the artifact says or is how the work is checked and
handed over. A creative brief that runs out of turns mid-plan has produced nothing.

The three tiers decide when the work is done, not how much effort to spend. **Tier 1 is the
floor**: the output reviewer grades every Tier 1 criterion `done-review` — record it with
`ctt_workflow(action="grade", ...)` — and until then the task is not complete, however
finished the artifact looks. **Tier 2 is depth**: prove as much of it as the artifact can
honestly carry, and grade what it cannot as `unverified` rather than claim it. **Tier 3 is
the user's call**: an item nobody approved is neither owed nor a defect.

## Also covers

These entries had this exact plan. Use this file for them; do not create a second copy.

- `creative-generic` **Creative fallback** - Reusable creative fallback workflow

## Stop conditions

Work is finished when the deliverable answers the brief and the review has been read
against the result. Item count is not the finish line.

## If nothing here fits

Say why in one line, then compose steps from the nodes that do fit. New nodes are allowed:
a wrong plan followed carefully is worse than a right plan written on the spot.

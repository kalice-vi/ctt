---
id: fix-app
title: Fix app
tiers: [standard, controlled]
risk: local
---

# Fix app

Reusable fix app workflow.

## Read one node at a time

This file is the whole plan and is deliberately small. Each step names the node to open and
the condition that makes it worth opening. **Open a node only when its condition is true,
and at the moment you reach that step** — do not load the rest of the plan in advance. A
node opened early is tokens spent on advice for work not yet done, and it crowds out the
artifact itself.

If a step is skipped, say which condition failed. Do not silently skip a row.

| # | step | node | open when |
|---|------|------|-----------|
| 1 | authority | `nodes/authority` | always — first, once per task: who decides and what a gate may do |
| 2 | contract | `nodes/contract` | always — first |
| 3 | debugging | `nodes/debugging` | something fails and the cause is not yet known |
| 4 | source-work | `nodes/source-work` | the inputs are existing files or an external interface you must read first |
| 5 | build-write | `nodes/build-write` | always — you are about to write the artifact |
| 6 | build-verify | `nodes/build-verify` | always before claiming the artifact works |
| 7 | test | `nodes/test` | the artifact has behaviour that can be exercised |
| 8 | test-unverified | `nodes/test-unverified` | a decisive check is unavailable on every permitted route |
| 9 | review-process | `nodes/review-process` | always when an artifact now exists |
| 10 | review-visual | `nodes/review-visual` | the deliverable is meant to be seen — review it at real display size |
| 11 | delivery | `nodes/delivery` | always — last |
| 12 | delivery-emit | `nodes/delivery-emit` | always — when you present the result to the user |

## Stop conditions

Work is finished when the deliverable answers the brief and the review has been read
against the result. Item count is not the finish line.

## If nothing here fits

Say why in one line, then compose steps from the nodes that do fit. New nodes are allowed:
a wrong plan followed carefully is worse than a right plan written on the spot.

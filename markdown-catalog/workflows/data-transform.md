---
id: data-transform
title: Data transform
tiers: [standard, controlled]
risk: local
---

# Data transform

Reusable data transform workflow.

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
| 3 | data-work | `nodes/data-work` | data must be transformed, reconciled, or written out as JSON |
| 4 | test | `nodes/test` | the artifact has behaviour that can be exercised |
| 5 | test-unverified | `nodes/test-unverified` | a decisive check is unavailable on every permitted route |
| 6 | review-process | `nodes/review-process` | always when an artifact now exists |
| 7 | review-visual | `nodes/review-visual` | the deliverable is meant to be seen — review it at real display size |
| 8 | delivery | `nodes/delivery` | always — last |
| 9 | delivery-emit | `nodes/delivery-emit` | always — when you present the result to the user |

## Also covers

These entries had this exact plan. Use this file for them; do not create a second copy.

- `json-data-task` **Local JSON data task** - Reusable local json data task workflow
- `reconcile-data` **Data reconciliation** - Reusable data reconciliation workflow

## Stop conditions

Work is finished when the deliverable answers the brief and the review has been read
against the result. Item count is not the finish line.

## If nothing here fits

Say why in one line, then compose steps from the nodes that do fit. New nodes are allowed:
a wrong plan followed carefully is worse than a right plan written on the spot.

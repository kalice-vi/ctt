---
id: creative-asset
title: Creative asset
tiers: [standard, controlled]
risk: local
---

# Creative asset

Reusable creative asset workflow.

## Read one node at a time

This file is the whole plan and is deliberately small. Each step names the node to open and
the condition that makes it worth opening. **Open a node only when its condition is true,
and at the moment you reach that step** — do not load the rest of the plan in advance. A
node opened early is tokens spent on advice for work not yet done, and it crowds out the
artifact itself.

If a step is skipped, say which condition failed. Do not silently skip a row.

| # | step | node | open when |
|---|------|------|-----------|
|1|authority|`nodes/authority`| always — who decides and what a gate may do |
|2|contract|`nodes/contract`| the brief is ambiguous, or names more than one deliverable |
|3|design-plan|`nodes/design-plan`| always — you are planning before building |
|4|build-write|`nodes/build-write`| always — you are about to write the artifact |
|5|build-verify|`nodes/build-verify`| always — before claiming the artifact works |
|6|review-output|`nodes/review-output`| always — grade the artifact against the plan |
|7|delivery-emit|`nodes/delivery-emit`| always — you are presenting the result to the user |

Seven steps. Every one of them either changes what the artifact says or is how the work is
checked and handed over. A creative brief that runs out of turns mid-plan has produced nothing;
these seven finish.

## Also covers

These entries had this exact plan. Use this file for them; do not create a second copy.

- `creative-generic` **Creative fallback** - Reusable creative fallback workflow

## Stop conditions

Work is finished when the deliverable answers the brief and the review has been read
against the result. Item count is not the finish line.

## If nothing here fits

Say why in one line, then compose steps from the nodes that do fit. New nodes are allowed:
a wrong plan followed carefully is worse than a right plan written on the spot.

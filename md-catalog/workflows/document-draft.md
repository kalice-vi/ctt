---
id: document-draft
title: Document draft
tiers: [standard, controlled]
risk: local
---

# Document draft

Reusable document draft workflow.

## Read one node at a time

This file is the whole plan and is deliberately small. Each step names the node to open and
the condition that makes it worth opening. **Open a node only when its condition is true,
and at the moment you reach that step** — do not load the rest of the plan in advance. A
node opened early is tokens spent on advice for work not yet done, and it crowds out the
artifact itself.

If a step is skipped, say which condition failed. Do not silently skip a row.

| # | step | node | open when |
|---|------|------|-----------|
|1| authority |`nodes/authority`| always — first, once per task: who decides and what a gate may do |
|2| contract |`nodes/contract`| always — first |
|3| policy |`nodes/policy`| always — the rules this run is held to: privacy, reversibility, what may be reused, and what the user must approve|
|4| research |`nodes/research`| you need external sources or facts you cannot verify locally |
|5| research-unavailable |`nodes/research-unavailable`| a source you need is blocked or missing |
|6| design-plan |`nodes/design-plan`| always — you are planning before building |
|7| design-visual |`nodes/design-visual`| the deliverable is meant to be looked at (illustration, map, poster, scene, UI) |
|8| design-projection |`nodes/design-projection`| the deliverable is spatial: a scene, map or playfield with a ground plane |
|9| review-input |`nodes/review-input`| always — the criteria review loop; Tier 3 goes to the user, and its findings are recorded before anything is built|
|10| build-write |`nodes/build-write`| always — you are about to write the artifact|
|11| build-verify |`nodes/build-verify`| always before claiming the artifact works|
|12| review-output |`nodes/review-output`| always — the artifact review loop; open the artifact itself and grade it against all three tiers|
|13| review-visual |`nodes/review-visual`| the deliverable is meant to be seen — review it at real display size |
|14| review-process |`nodes/review-process`| always when an artifact now exists |
|15| delivery |`nodes/delivery`| always — last |
|16| delivery-emit |`nodes/delivery-emit`| always — when you present the result to the user |

## Also covers

These entries had this exact plan. Use this file for them; do not create a second copy.

- `documents-generic` **Documents fallback** - Reusable documents fallback workflow
- `education-generic` **Education fallback** - Reusable education fallback workflow
- `lesson-plan` **Lesson plan** - Reusable lesson plan workflow

## Stop conditions

Work is finished when the deliverable answers the brief and the review has been read
against the result. Item count is not the finish line.

## If nothing here fits

Say why in one line, then compose steps from the nodes that do fit. New nodes are allowed:
a wrong plan followed carefully is worse than a right plan written on the spot.

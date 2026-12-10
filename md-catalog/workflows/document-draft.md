---
id: document-draft
title: Document draft
tiers: [standard, controlled]
risk: local
---

# Document draft

Write or rewrite a document meant to be read: report, memo, spec, proposal, README.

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
| 2 | contract | `nodes/optional/contract` | the brief is ambiguous or has more than one requested output — pin the exact deliverables and refusals |
| 3 | policy | `nodes/required/policy` | always — the rules this run is held to: privacy, reversibility, what may be reused, and what the user must approve |
| 4 | research | `nodes/optional/research` | you need external sources or facts you cannot verify locally |
| 5 | research-unavailable | `nodes/optional/research-unavailable` | a source you need is blocked or missing — record the blocker and continue on what you have |
| 6 | design-plan | `nodes/required/design-plan` | always — you are planning before building |
| 7 | design-visual | `nodes/optional/design-visual` | the deliverable is meant to be looked at and has no agreed look yet |
| 8 | design-projection | `nodes/optional/design-projection` | the scene has a ground plane and needs one consistent projection |
| 9 | review-input | `nodes/required/review-input` | always — the criteria review loop; Tier 3 goes to the user, and its findings are recorded before anything is built |
| 10 | build-write | `nodes/required/build-write` | always — you are about to write the artifact |
| 11 | build-verify | `nodes/required/build-verify` | always before claiming the artifact works |
| 12 | review-visual | `nodes/optional/review-visual` | the deliverable is meant to be seen — capture it at real display size and feed that capture to review-output |
| 13 | review-output | `nodes/required/review-output` | always — the artifact review loop; open the artifact itself and grade it against Tier 1 and Tier 2; report Tier 3 proposals and their cost to the user without using them to fail the artifact |
| 14 | goal | `nodes/required/goal` | always - after review-output: write the goal into the mission file, run the gates, read the judge, and only call it done when every Tier 1 criterion is met |
| 15 | review-process | `nodes/optional/review-process` | the same failure repeated across passes, or the user asked how the work was done |
| 16 | delivery | `nodes/required/delivery` | always — after reviews, immediately before presenting the result |
| 17 | delivery-emit | `nodes/optional/delivery-emit` | when you present the result to the user |
| 18 | workflow-audit | `nodes/required/workflow-audit` | always, last — write down the friction, contradictions and blockers this run met, so the guide can be fixed |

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

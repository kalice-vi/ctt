---
id: build-app
title: Build app
tiers: [standard, controlled]
risk: local
---

# Build app

A reusable end-to-end build: choose, read the policy, research what already exists, plan three
tiers of criteria, review those criteria, build, verify, test, review the artifact, deliver.

## Read one node at a time

This file is the whole plan and is deliberately small. Each step names the node to open and the
condition that makes it worth opening. **Open a node only when its condition is true, and at the
moment you reach that step** — do not load the rest of the plan in advance. A node opened early is
tokens spent on advice for work not yet done.

If a step is skipped, say which condition failed. Do not silently skip a row.

| # | step | node | open when |
|---|------|------|-----------|
| 1 | authority | `nodes/authority` | always — first, once per task: who decides and what a gate may do |
| 2 | contract | `nodes/contract` | always — first: what was actually asked, in the user's words |
| 3 | policy | `nodes/policy` | always — before research: the rules this run is held to, and the reuse posture |
| 4 | research | `nodes/research` | always — what already exists that serves this task, and what must be vetted before use |
| 5 | design-plan | `nodes/design-plan` | always — the plan, with Tier 1 / Tier 2 criteria and typed relations |
| 6 | design-visual | `nodes/design-visual` | the deliverable is meant to be looked at (illustration, map, poster, scene, UI) |
| 7 | design-projection | `nodes/design-projection` | the deliverable is spatial: a scene, map or playfield with a ground plane |
| 8 | review-process | `nodes/review-process` | always — a plan exists and nothing is built yet: how an objective review runs |
| 9 | review-input | `nodes/review-input` | always — the criteria review loop; Tier 3 goes to the user here |
| 10 | build-write | `nodes/build-write` | always — you are about to write the artifact |
| 11 | build-verify | `nodes/build-verify` | always before claiming the artifact works |
| 12 | test | `nodes/test` | the artifact has behaviour that can be exercised |
| 13 | test-unverified | `nodes/test-unverified` | a decisive check is unavailable on every permitted route |
| 14 | review-visual | `nodes/review-visual` | the deliverable is meant to be seen — read defects at real display size |
| 15 | review-output | `nodes/review-output` | always — the artifact review loop, graded against all three tiers |
| 16 | delivery | `nodes/delivery` | always — last |
| 17 | delivery-emit | `nodes/delivery-emit` | always — when you present the result to the user |

## The criteria live in the plan

Tier 1 and Tier 2 criteria, their per-item status, and both review loop records are written into
the task plan, because the plan is the checkpoint the next page and the next reviewer read. See
`design-plan`, `review-input` and `review-output` for the exact shapes.
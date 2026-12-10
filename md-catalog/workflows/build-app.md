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
| 1 | authority | `nodes/required/authority` | always - first, once per task: write the brief, then who decides and what a gate may do |
| 2 | policy | `nodes/required/policy` | always — before research: the rules this run is held to, and the reuse posture |
| 3 | research | `nodes/optional/research` | always — what already exists that serves this task, and what must be vetted before use |
| 4 | design-plan | `nodes/required/design-plan` | always — you are planning before building |
| 5 | review-input | `nodes/required/review-input` | always — the criteria review loop; Tier 3 goes to the user, and its findings are recorded before anything is built |
| 6 | build | `nodes/required/build-write` | always — you are about to write the artifact |
| 7 | build-verify | `nodes/required/build-verify` | always — run the decisive checks against the actual built app and record the observed results before review or delivery |
| 8 | review-output | `nodes/required/review-output` | always — the artifact review loop; open the artifact itself and grade it against Tier 1 and Tier 2 |
| 9 | goal | `nodes/required/goal` | always - after review-output: write the goal into the mission file, run the gates, read the judge, and only call it done when every Tier 1 criterion is met |
| 10 | delivery | `nodes/required/delivery` | always — after reviews, immediately before presenting the result |
| 11 | delivery-emit | `nodes/optional/delivery-emit` | always — when you present the result to the user |
| 12 | workflow-audit | `nodes/required/workflow-audit` | always, last — write down the friction, contradictions and blockers this run met, so the guide can be fixed |

## Why this plan is nine rows and not seventeen

It used to carry a `contract` row second, which restated the request in the user's own words.
Four consecutive recorded runs stopped there: the page reads as "I now understand the ask", and
the artifact gets written from it. The brief is already in the prompt, and the criteria restate
what matters in `design-plan`, so the row cost a page and bought a reason to stop.

The rows that remain are the steps the build is held to: who decides, the rules, what already
exists, the plan and its three tiers, the criteria review, the build with its checks, the
artifact review, and the handover. Nothing they demand was softened — the criteria still live
in the plan, both reviewers still run, and the artifact is still graded against Tier 1 and
Tier 2. Tier 3 is never a basis for failing the artifact.

## The criteria live in the plan

Tier 1 and Tier 2 criteria, their per-item status, and both review loop records are written into
the task plan, because the plan is the checkpoint the next page and the next reviewer read. Tier 3
proposals are recorded with their cost and handed to the user; a missing answer never blocks the
work. See `design-plan`, `review-input` and `review-output` for the exact shapes. Tier 3
proposals are recorded with their cost and handed to the user; a missing answer never
blocks the work.

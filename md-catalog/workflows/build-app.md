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
| 2 | policy | `nodes/policy` | always — before research: the rules this run is held to, and the reuse posture |
| 3 | research | `nodes/research` | always — what already exists that serves this task, and what must be vetted before use |
| 4 | design-plan | `nodes/design-plan` | always — the plan, with Tier 1 / Tier 2 criteria and typed relations |
| 5 | review-input | `nodes/review-input` | always — the criteria review loop; Tier 3 goes to the user here |
| 6 | build | `nodes/build-write` | always — you are about to write the artifact; build, test and fix until it does what the plan says |
| 7 | review-output | `nodes/review-output` | always — the artifact review loop, graded against all three tiers |

## Why this plan is seven rows and not seventeen

It used to carry a `contract` row second, which restated the request in the user's own words.
Four consecutive recorded runs stopped there: the page reads as "I now understand the ask", and
the artifact gets written from it. The brief is already in the prompt, and the criteria restate
what matters in `design-plan`, so the row cost a page and bought a reason to stop.

The rows that remain are the steps the build is held to: who decides, the rules, what already
exists, the plan and its three tiers, the criteria review, the build with its checks, and the
artifact review. Nothing they demand was softened — the criteria still live in the plan, both
reviewers still run, and the artifact is still graded against all three tiers.

## The criteria live in the plan

Tier 1 and Tier 2 criteria, their per-item status, and both review loop records are written into
the task plan, because the plan is the checkpoint the next page and the next reviewer read. See
`design-plan`, `review-input` and `review-output` for the exact shapes.
---
id: build-app
title: Build app
tiers: [standard, controlled]
risk: local
summary: Reusable build app workflow.
---

| step | node | open when |
|---|---|---|
| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first: what was actually asked, in the user's words |
| policy | `policy` | always — before research: the rules this run is held to, and the reuse posture |
| research | `research` | always — what already exists that serves this task, and what must be vetted before use |
| design-plan | `design-plan` | always — the plan, with Tier 1 / Tier 2 criteria and typed relations |
| design-visual | `design-visual` | the deliverable is meant to be looked at (illustration, map, poster, scene, UI) |
| design-projection | `design-projection` | the deliverable is spatial: a scene, map or playfield with a ground plane |
| review-process | `review-process` | always — plan exists, before building: how an objective review runs |
| review-input | `review-input` | always — the criteria review loop; Tier 3 goes to the user here |
| build-write | `build-write` | always — you are about to write the artifact |
| build-verify | `build-verify` | always before claiming the artifact works |
| test | `test` | the artifact has behaviour that can be exercised |
| test-unverified | `test-unverified` | a decisive check is unavailable on every permitted route |
| review-visual | `review-visual` | the deliverable is meant to be seen — read defects at real display size |
| review-output | `review-output` | always — the artifact review loop, graded against all three tiers |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

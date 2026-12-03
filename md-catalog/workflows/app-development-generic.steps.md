---
id: app-development-generic
title: App development fallback
tiers: [standard, controlled]
risk: local
summary: Reusable app development fallback workflow.
---

| step | node | open when |
|---|---|---|
| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first |
| design-plan | `design-plan` | always — you are planning before building |
| design-visual | `design-visual` | the deliverable is meant to be looked at (illustration, map, poster, scene, UI) |
| design-projection | `design-projection` | the deliverable is spatial: a scene, map or playfield with a ground plane |
| build-write | `build-write` | always — you are about to write the artifact |
| build-verify | `build-verify` | always before claiming the artifact works |
| test | `test` | the artifact has behaviour that can be exercised |
| test-unverified | `test-unverified` | a decisive check is unavailable on every permitted route |
| review-process | `review-process` | always when an artifact now exists |
| review-visual | `review-visual` | the deliverable is meant to be seen — review it at real display size |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

## Non-negotiable, checked before delivery

Three things are required, and skipping any of them fails this task however good the artifact is:

1. **criteria before the artifact** — `plan.criteria` with Tier 1 and Tier 2, each with `observe`
   and `threshold`. `criteria_count: 0` is a failed step, not a small plan.
2. **input review as a sub-agent** — spawn it with `delegate_task`; "no reviewer available" is not
   an outcome, and an unrecorded loop means the review did not happen.
3. **output review of the artifact you produced** — open it, capture it, look at the contact the
   criteria name (feet on pedals, hand on handle, plug in socket), record the loop, and fix what
   the review finds before delivering.

If a tool refuses or errors on any of these, find the cause and report it. Do not skip the step,
and do not deliver silently as if it had passed.

---
id: app-development-generic
title: App development fallback
tiers: [standard, controlled]
risk: local
summary: Reusable app development fallback workflow.
---


## Non-negotiable, checked before delivery

Three things are required, and skipping any of them fails this task however good the artifact is:

1. **criteria before the artifact** — `plan.criteria` with Tier 1 and Tier 2, each with `observe`
   and `threshold`. `criteria_count: 0` is a failed step, not a small plan.
2. **input review as a sub-agent** — spawn it with `delegate_task`; "no reviewer available" is not
   an outcome, and an unrecorded loop means the review did not happen.
3. **output review of the artifact you produced** — open it, capture it, look at the contact the
   criteria name (feet on pedals, hand on handle, plug in socket), record the loop, and fix what
   the review finds before delivering.

Recording is the step that keeps being forgotten: three delegate calls ran in one round and
`plan.review_loops` still came back empty, so the reviews could not be counted. After each review,
write it with the same call that writes the plan:

    ctt_task(action="checkpoint", mission_id="<id>", event_key="review-loops",
              payload={"plan": {"review_loops": {
                  "input":  {"planned": 1, "ran": 1,
                             "loops": [{"n": 1, "reviewer": "<the sub-agent>", "verdict": "PASS"}]},
                  "output": {"planned": 1, "ran": 1,
                             "loops": [{"n": 1, "reviewer": "<the sub-agent>", "verdict": "PASS",
                                        "findings": [...], "repaired": [...]}]}}}})

A review you ran but did not write here is scored as a review that never ran.

If a tool refuses or errors on any of these, find the cause and report it. Do not skip the step,
and do not deliver silently as if it had passed.
| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first |
| policy | `policy` | always — the rules this task runs under |
| research | `research` | before the task: what already exists and can be reused |
| design-plan | `design-plan` | always — you are planning before building |
| design-visual | `design-visual` | the deliverable is meant to be looked at (illustration, map, poster, scene, UI) |
| design-projection | `design-projection` | the deliverable is spatial: a scene, map or playfield with a ground plane |
| review-input | `review-input` | always — a sub-agent reviews the plan's criteria before you build |
| build-write | `build-write` | always — you are about to write the artifact |
| build-verify | `build-verify` | always before claiming the artifact works |
| test | `test` | the artifact has behaviour that can be exercised |
| test-unverified | `test-unverified` | a decisive check is unavailable on every permitted route |
| review-output | `review-output` | always — a sub-agent reviews the artifact against the criteria |
| review-process | `review-process` | always when an artifact now exists |
| review-visual | `review-visual` | the deliverable is meant to be seen — review it at real display size |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

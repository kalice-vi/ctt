---
id: general
title: General work
tiers: [standard, controlled]
risk: local
summary: Reusable general work workflow.
---

| step | node | open when |
|---|---|---|
| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first |
| research | `research` | you need external sources or facts you cannot verify locally |
| research-unavailable | `research-unavailable` | a source you need is blocked or missing |
| design-plan | `design-plan` | always — you are planning before building |
| design-visual | `design-visual` | the deliverable is meant to be looked at (illustration, map, poster, scene, UI) |
| design-projection | `design-projection` | the deliverable is spatial: a scene, map or playfield with a ground plane |
| build-write | `build-write` | always — you are about to write the artifact |
| build-verify | `build-verify` | always before claiming the artifact works |
| test | `test` | the artifact has behaviour that can be exercised |
| test-unverified | `test-unverified` | a decisive check is unavailable on every permitted route |
| review-process | `review-process` | always when an artifact now exists |
| review-visual | `review-visual` | the deliverable is meant to be seen — review it at real display size |
| reflection | `reflection` | a pass finished and the approach itself is in question |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

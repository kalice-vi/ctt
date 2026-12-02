---
id: json-data-task
title: Local JSON data task
tiers: [lite, standard, controlled]
risk: none
summary: Reusable local json data task workflow.
---

| step | node | open when |
|---|---|---|
| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first |
| data-work | `data-work` | data must be transformed, reconciled, or written out as JSON |
| test | `test` | the artifact has behaviour that can be exercised |
| test-unverified | `test-unverified` | a decisive check is unavailable on every permitted route |
| review-process | `review-process` | always when an artifact now exists |
| review-visual | `review-visual` | the deliverable is meant to be seen — review it at real display size |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

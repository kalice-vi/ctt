---
id: account-reconcile
title: Account reconciliation
tiers: [standard, controlled]
risk: local
summary: Reusable account reconciliation workflow.
---

| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first |
| policy | `policy` | always — the rules this task runs under |
| research | `research` | before the task: what already exists and can be reused |
| design-plan | `design-plan` | always — you are planning before building |
| review-input | `review-input` | always — a sub-agent reviews the plan's criteria before you build |
| source-work | `source-work` | the inputs are existing files or an external interface you must read first |
| data-work | `data-work` | data must be transformed, reconciled, or written out as JSON |
| build-write | `build-write` | always — you are about to write the artifact |
| build-verify | `build-verify` | always before claiming the artifact works |
| review-output | `review-output` | always — a sub-agent reviews the artifact against the criteria |
| review-process | `review-process` | always when an artifact now exists |
| review-visual | `review-visual` | the deliverable is meant to be seen — review it at real display size |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

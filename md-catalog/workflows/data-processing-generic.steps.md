---
id: data-processing-generic
title: Data processing fallback
tiers: [standard, controlled]
risk: local
summary: Reusable data processing fallback workflow.
---

| step | node | open when |
|---|---|---|
| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first |
| data-work | `data-work` | data must be transformed, reconciled, or written out as JSON |
| review-process | `review-process` | always when an artifact now exists |
| review-visual | `review-visual` | the deliverable is meant to be seen — review it at real display size |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

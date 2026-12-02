---
id: research-report
title: Research report
tiers: [standard, controlled]
risk: local
summary: Use for extensive multi-source reports or systematic research with broad synthesis.
---

| step | node | open when |
|---|---|---|
| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first |
| research | `research` | you need external sources or facts you cannot verify locally |
| research-unavailable | `research-unavailable` | a source you need is blocked or missing |
| source-work | `source-work` | the inputs are existing files or an external interface you must read first |
| review-process | `review-process` | always when an artifact now exists |
| review-visual | `review-visual` | the deliverable is meant to be seen — review it at real display size |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

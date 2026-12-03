---
id: research-generic
title: Research fallback
tiers: [standard, controlled]
risk: local
summary: Use for focused documentation comparisons, concise notes, and small evidence-backed questions.
---

| authority | `authority` | always — first, once per task: who decides and what a gate may do |
| contract | `contract` | always — first |
| policy | `policy` | always — the rules this task runs under |
| research | `research` | you need external sources or facts you cannot verify locally |
| design-plan | `design-plan` | always — you are planning before building |
| review-input | `review-input` | always — a sub-agent reviews the plan's criteria before you build |
| source-work | `source-work` | the inputs are existing files or an external interface you must read first |
| build-write | `build-write` | always — you are about to write the artifact |
| build-verify | `build-verify` | always before claiming the artifact works |
| research-unavailable | `research-unavailable` | a source you need is blocked or missing |
| review-output | `review-output` | always — a sub-agent reviews the artifact against the criteria |
| review-process | `review-process` | always when an artifact now exists |
| review-visual | `review-visual` | the deliverable is meant to be seen — review it at real display size |
| delivery | `delivery` | always — last |
| delivery-emit | `delivery-emit` | always — when you present the result to the user |

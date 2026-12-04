# Round 6: the three tiers run, and the driver stops after page one

The change under test was positional only: `ctt_workflow(action="menu")` moved from character
4,483 of a 12,442-character skill to character 656, and the system prompt section stopped
pointing at `skill_view` as the entry point.

## The architecture now runs, for the first time

Journal, export at `journal-chain.json`, events 6537-6540 of mission `m-9cbfc9df4a55`:

```
6537  workflow_route     tier=standard  policy=adaptive-1
6538  workflow_choice    gate=root                -> app-development
      rationale "The requested deliverables are an HTML website artifact and accompanying notes."
6539  workflow_choice    gate=app-development     -> build-app
      rationale "The task is to build the requested HTML artifact from a local brief."
6540  workflow_page_read page=01-contract  node=contract  source_ids=['contract']
```

Tier 1 (gate) `root -> app-development`, tier 2 (workflow) `app-development -> build-app`,
tier 3 (node) `01-contract` read. Every selection carries `selection_source: "main"` — the main
model chose, not the decision model — with a concrete rationale each time, at tier `standard`.

## Where it stops

```
completed_pages: []      current_page: 01-contract      read_page: 01-contract
```

One page of thirteen. The arm read `01-contract`, then wrote `index.html` (6,711 B) and
`NOTES.md` (1,082 B). No `next`, no `review`, no `close`; the mission is still `active` with
`verification: pending`.

## This is not a missing instruction

`page()` returns everything needed to continue. Measured directly against the same catalogue:

```json
"page": {"page_id": "authority", "index": 0, "total": 13, "terminal": false,
         "next": ["contract"], ...}
"next": "NEXT: perform this page with real tools, obtain observed IDs via
         ctt_task(action=\"status\").state.observations.items, then call
         ctt_workflow(action=\"next\", ...). This page is not the last: the workflow
         continues to contract, and a close before every page is complete is refused."
```

The driver received an index, a total, and a sentence saying in plain words that the page is not
the last and that closing early is refused. `page_advance_hint()` exists precisely for this
failure mode and its docstring describes a previous run that did the same thing. It did not work
on this driver either.

## Numbers, matched window

24 s, 193 frames per arm, comparators frozen from round 2.

| metric | none | superpowers | ctt |
|---|---|---|---|
| motion energy mean | 2.21 | 1.62 | **4.88** |
| motion energy max | 3.60 | 2.00 | **6.38** |
| motion bbox mean | 0.05 | 0.04 | **0.07** |
| loop seam | 1.93 | 0.98 | **0.07** |
| seam spike ratio | 1.42 | **1.20** | 1.30 |
| elapsed | 372.5 s | 119.5 s | 317.9 s |
| `index.html` | 8,125 B | 6,179 B | 6,711 B |

Highest on every motion metric, and the loop closes almost exactly (0.07). The scene now carries
a title, two clouds, layered sea bands over sand.

The bicycle is still not a bicycle: the front wheel floats with no fork, there is no saddle and
no handlebars, no chain, and the legs hang to the ground rather than onto pedals. More motion
than either comparator, on a machine that cannot be ridden.

## What three rounds establish

| round | change | gate | workflow | page |
|---|---|---|---|---|
| 3 | none (baseline) | no | no | no |
| 5 | `action` no longer required | no | no | no |
| 6 | menu call moved to the top | **yes** | **yes** | **1 of 13** |

Position decided whether the tool was called at all. Once called, the tiers work on the first
attempt. Nothing in CTT's guidance can make this driver read twelve more pages, and the evidence
for that is that the payload already says so — index, total, "not the last", "close is refused"
— and the driver wrote the file anyway.

Conditions 1 and 2 both still fail. The remaining lever is the driver, not the workflow: either
a model that holds a multi-page obligation, or a tool shape that cannot be satisfied by one call.

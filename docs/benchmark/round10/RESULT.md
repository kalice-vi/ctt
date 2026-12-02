# Round 10 — SKILL.md routed through the nodes, and the model still did not go

**Verdict: the routing change is correct and verified, but it is not sufficient. The arms
again called `ctt_task` zero times and `ctt_workflow` zero times. No node guide was read.**

## What the change fixed, measured

`SKILL.md` used to point at `references/04-design.md` for planning (19 mentions of
`references/`, 0 of `workflows/` or `nodes/`). Step 4a now makes the workflow the source of
the plan for pyramid tasks, and the path is verified against the real catalogue rather than
assumed:

    creative-asset is 11 pages, 22,447 characters of guide in total
     1. authority            always — first, once per task
     2. contract             always — first
     3. design-plan          you are planning before building
     4. design-visual        the deliverable is meant to be looked at
     5. design-projection    the deliverable is spatial: a scene, map or playfield
     6. build-write          you are about to write the artifact
     7. build-verify         always before claiming the artifact works
     8. review-process       always when an artifact now exists
     9. review-visual        the deliverable is meant to be seen
    10. delivery             always — last
    11. delivery-emit        when you present the result

The page that exists to prevent the recurring defect is page 5, and its condition matches
this task exactly. Reading is also correctly incremental: `page` refuses anything but the
current page ("Only the current workflow page may be read"), and `next` requires
`source_tool_call_ids` from calls made *after* the read. The mechanism works.

## What the arms actually did

Three CTT arms, briefs byte-identical, plugin 3.4.0, `CTT_CATALOG=markdown`, 100 turns,
1200 s budget. All three produced an artifact, none timed out.

| arm | rc | elapsed | artifact | extra |
|---|---|---|---|---|
| village-ctt | 0 | 391.6 s | `village.svg` 10,391 B | NOTES.md 925 B |
| city-ctt | 0 | 312.5 s | `district.svg` 10,879 B | NOTES.md, `render.py`, `verify.py`, `checkenv.py` |
| harbour-ctt | 0 | 202.8 s | `harbour.svg` 10,328 B (8 animation elements) | NOTES.md 2,739 B |

Then the ledger, which is the whole story:

    m-c8e27ac44df7  14 observed calls  ctt_task 0  ctt_workflow 0  plan.steps []  page 01-contract
    m-99a60da5815c  13 observed calls  ctt_task 0  ctt_workflow 0  plan.steps []  page 01-contract
    m-1fff31e76832  19 observed calls  ctt_task 0  ctt_workflow 0  plan.steps []  page 02-design

The call mix is `terminal`, `write_file`, `tool_search`, `read_file`, `skill_view`. The arms
searched for the tools, got the right ones back (`tool_search` matched `ctt_task`,
`ctt_workflow`, `ctt_context`), read `ctt_task`'s schema with `tool_describe` — and then wrote
the artifact by hand. `design-projection`, `design-plan`, `design-visual` and `review-visual`
appear **zero times** in all three mission states.

So the earlier reading in this session was wrong and worth correcting plainly: the
`select`/`page` counts of 6–29 that looked like progress were substring matches inside
`tool_search` query text, not tool calls. Nothing was read.

## Why changing SKILL.md cannot be enough

Two independent reasons, both visible in the run:

1. **The skill is context, and context competes.** The model received `ctt:ctt` (11.7 KB of
   procedure), a system-prompt section, three tool schemas, and the brief. Given all that, it
   chose the shortest path that satisfies the visible brief. Prose that says "call page, then
   next, then read the guide" is an instruction it can skip; nothing in the run makes skipping
   fail.

2. **`pyramid.current_page` advanced on its own.** One arm shows `page 02-design` while its
   ledger has no `ctt_workflow` call at all. The runtime believes a workflow is being walked
   that the model never walked — so the gate that should refuse a close for unread pages has
   nothing to refuse. This is a real defect and it is separate from the routing question: the
   pyramid must not advance except on a `page`/`next` the model actually made.

## What the round does and does not establish

**Establishes:** the routing change is correct, the catalogue answers correctly, the
incremental read contract is enforced, and the artifacts are larger and more complete than
round 9 (`city` scores 8/8 on required terms against 7/8 for both comparators; `harbour` 8/8
with 8 animation elements).

**Does not establish any improvement from the nodes,** because none were read. By eye, the
projection clash is still present in the city artifact — plan-view roads and plaza on the same
frame as elevation-view buildings — which is precisely what page 5 exists to prevent.

**A checker caveat, for honesty:** `check_arms.py` scores `village` 4/7 because it looks for
the literal words `healer`, `merchant`, `forest`, `legend`. Vision on the round-9 village found
all seven elements drawn and labelled differently. The vocabulary check understates both arms;
it is the weaker instrument, not a finding.

## Next, and it is not more prose

Prose cannot enforce this. The next change must be mechanical:

1. Fix the phantom advance: `pyramid.current_page` may only move on an observed `page`/`next`
   call, so a close for unread pages is refused for the real reason.
2. Make the workflow the *only* available route for a pyramid task — e.g. `ctt_task` refuses
   to checkpoint a plan for a pyramid task whose current page has no read observation, so the
   model cannot hand-write a plan and proceed.
3. Re-run round 10 unchanged once a run shows a non-zero `ctt_workflow` count and the page
   guides in the ledger.

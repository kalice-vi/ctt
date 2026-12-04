# Pelican round 17 — every page of the workflow, and the gate that ended it

Same brief, same model, same ceilings as rounds 3 and 6. Comparators frozen; only the CTT arm
was run.

## The result

| | round 6 | round 8 arm A | **round 17** |
|---|---|---|---|
| gates chosen | 2 | 0 | **2** (`root → app-development → build-app`) |
| pages read | 1 of 13 | 1 of 13 | **6 of 6** |
| pages advanced | 0 | 0 | **6** |
| artifact | 6,711 B | 4,430 B | 4,813 B + 1,309 B notes |
| elapsed | 317.9 s | 133.9 s | 290.0 s |

Page order, in the run's own journal:

```
01-contract → 02-design → 03-build → 04-test → 04a-review → 05-delivery
```

`current_page` is `null` at the end, which is the runtime's own statement that the workflow is
finished. This is the first round where condition 2 holds: three tiers, every page read, every
page advanced.

## What changed, and what it cost to find

Rounds 8 through 16 all ended at one page. The explanations I offered along the way were wrong
in an instructive order.

**Placement was real but not sufficient.** Moving `ctt_workflow(action="menu")` from 36% into
the skill to char 656 took the arm from zero gates to two (round 6). It did not move the page
count.

**The heading was not the lever.** Round 8 compared the same thirteen guides as plain files and
as runtime pages: 13/13 versus 1/13. I concluded the runtime needed to state position in the
content itself, and added `# Step N of M` plus a `progress` block. Round 17 shows the heading
was present and read (`# Step 1 of 6: contract`, `remaining: 5`) and the arm still stopped.

**A hard evidence requirement was the lever, and it was mine.** `_validate_pyramid_event`
refused any advance whose `source_tool_call_ids` was empty. Round 16's arm did exactly what the
hint said — called `next` on the page it had just read — and was told:

> Workflow advance requires actual observed source IDs: page '01-contract' got []

Then it wrote the artifact. Every round since 8 ended that way. The plugin's own rule forbids a
gate over the main model's ordinary work, and this was one: the model owed the runtime a
receipt to turn a page. An empty citation now advances and records that nothing was cited; an
invented id is still refused, because that is a false claim rather than missing paperwork.

Two smaller defects surfaced while fixing that:

- `Catalog` (the JSON tree) has no `_workflow` method. My position lookup used it, the call
  raised, and an `except` turned it into an empty step list, so every page on that tree
  rendered **`Step 0 of 0`** — a heading telling the reader nothing remained. The walk now uses
  `catalog.page(id, cursor)` until terminal, the one method both trees share.
- `page_advance_hint` opened with "obtain observed IDs via `ctt_task`… then call `next` with
  `source_tool_call_ids`". It now names the advancing call first and marks the ids optional.

## What still does not hold

**Condition 1 fails on the artifact.** Round 17 rendered at a matched 24 s / 8 fps window, 193
frames:

| metric | round 17 | round 3 none | round 3 superpowers | round 3 ctt |
|---|---|---|---|---|
| motion energy | 2.25 | 2.21 | 1.62 | 1.43 |
| motion area | 3.52 % | 5.09 % | 4.16 % | 3.22 % |
| loop seam | 2.94 | 1.93 | 0.98 | 0.43 |
| spike | 1.13 | 1.42 | 1.20 | 1.80 |

The arm moves more than it did in round 3 and loops worse than any round-3 arm. A vision pass
on frame 60 says why the motion is not quality: the bicycle is structurally broken. One wheel
sits in the frame, the second floats upside down in the sand, the red frame segments connect
nothing, there is no chain, no saddle, no handlebars the bird holds, and the feet rest on
floating yellow bars. The scene around it is competent — warm sky, sun, teal water, sandy
shore, reeds, and an italic caption reading *"A breezy ride by the bay"*.

So the pages were read, and the artifact the pages describe is still not good enough. Reading
guidance is not the same as following it, and this round is evidence for that too.

**The workflow finished but the mission did not close.** The last call was
`ctt_workflow(action="review")`, refused with *"Current passing verification evidence
required for main review"*. The arm had evidence — `browser_exec` opened the file,
`vision_analyze` looked at the render, a DOM query found no external assets — but it described
that in prose instead of citing `tool_call_id`s. Both refusals now name the exact call and
shape needed. That is a message fix, not a new round.

## What the arm did that earlier rounds did not

`delegate_task` twice, `browser_exec` three times, `vision_analyze` once, `terminal` four times.
The review page produced subagent reviewers and the delivery page produced a real browser
check. Two child missions were opened (`m-ba44fb7f6b00`, `m-d8ae6337b2bf`) with goals beginning
"Review this plan against brief only".

## Provenance

- Mission `m-1518d091e9fa`, 16 journal events, `journal-chain.json` beside this file.
- Catalogue: **JSON, six pages**. The receipt claimed markdown; the plugin could not see the
  launcher's `CTT_CATALOG`. That is fixed in the same commit that follows this round, and the
  next measured round must state which tree it actually read before its numbers are compared.
- Plugin tree at run time `40e99c37de4b0832cb979be7e686c2e6a475fc2c3d4044a0218d2c0c89f5d04e`,
  485 files, `matches_release: true`.
- Artifacts: `index.html` 4,813 B, `NOTES.md` 1,309 B.
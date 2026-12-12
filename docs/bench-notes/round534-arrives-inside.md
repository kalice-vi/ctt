# r534: the roads arrive inside the plaza, and the frames halve

`--max-turns 320 --run-budget 9000` · **10/10 rows** · 5,597.74 s of 9,000 · rc 0

First fully attributable run of the series: `repo_commit` and `repo_commit_after_run` are both
`52ce6b8`, `repo_dirty false`, `integrity ok`, and the receipt's `catalog_sha256`
(`9464b5623f52e405511f…`) matches the tree that was installed when it launched.

## What changed against r533

| measure | r531 | r532 | r533 | **r534** |
|---|---|---|---|---|
| wide strokes | 52 elements / 13 routes | 21 | 12 | 14 (7 routes × 2 passes) |
| sub-paths per stroke | 4 stacked | 1 | 1 | 1 |
| word-bearing frames | 27 | 11 | 15 | **6** |
| endpoints shared | — | — | 12/12 | 14/14 |
| open ends | — | 6 | 0 | **0** |
| routes arriving *inside* the plaza | no | no | no | **7 of 7** |

The last row is the one that matters and it is the first time it has been true. Every road's inner
endpoint tests inside the plaza's own outline (`514 458`, `583 380`, `520 423`, `645 410`, `661 466`,
`578 526`, `658 474` — all inside the polygon `M510 432Q…Z`), so the join is a region where two fills
overlap rather than a line where one stop meets another.

After three rounds of the same reader verdict, the construction rule landed: draw the destination as a
surface with an interior, then bring the route into it.

## The frames halved, which is the two-pass rule working

r533 carried 15 word-bearing frames; r534 carries 6. The skeleton-first pass laid out the settlement
before the criteria were opened, so the labels went into the composition instead of being boxed one at a
time as each id was satisfied. That is the first measurable effect of the two-pass change and it moved
the number a reader complains about, not just a number the builder can satisfy.

## What is not established

- **No visual grade yet.** `vision_analyze` hit the Gemini free-tier daily cap (429, resets in ~2 h) on
  the first call. The measurement above is geometry only: coordinates, counts, containment.
- **14 wide strokes for 7 roads** — each road is drawn twice, a wide pass under a narrow one. Two stacked
  layers per route is a deliberate construction (edge plus surface) and not the r531 defect of four
  independently-routed passes, but it has not been shown to be worth the doubling.
- **Craft is untouched by every measure here.** Three criteria could have caught a seam; none of them
  could say whether the thing looks good. That is what the `aim` review is for, and it is running.

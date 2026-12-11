# Round 525: three changes, three runs, and what they did

> **Correction: the causal conclusions below are withdrawn.** The profiles supplied an
> internal `agent.run_budget_seconds: 1800` even when the harness receipt said 5400.
> This produces a wrap-up instruction at 80% and caps implicit provider stale timeouts.
> `agent.gateway_timeout` is an inactivity watchdog, not the wall-clock ceiling asserted here.
> See `measurement-corrections.md` for source-backed evidence. Original text is retained for audit.

Changes under test, all committed before the runs (`047ecd8`, `f46e565`, `5806df1`):

1. **Artifact before half the run** — `creative-asset` and `build-write` now require a whole first
   pass on disk before the run is half spent.
2. **Looks at or above repairs** — `build-write` requires a render after every edit.
3. **Input review has an exit** — `review-input` stops looping after two `FAIL` rounds and proceeds
   with the disagreement recorded.

Infrastructure fix: `agent.gateway_timeout` 1800 → 5400. Five earlier CTT runs had been killed at
1,948–2,003 s, which the distribution of elapsed times showed was this ceiling rather than the
"provider unresponsive" message it printed.

## Results

| topic | elapsed | budget used | rows | artifact | craft/reads/comp | mean |
|---|---|---|---|---|---|---|
| village | 1,948 s | 36% | 2/10 | **none** | — | — |
| harbour | 1,972 s | 37% | 3/10 | **none** | — | — |
| pelican | **1,542 s** | 29% | 4/10 | 11,358 B | 8 / 9 / 9 | **8.67** |

Village and harbour still died. Pelican completed and scored 8.67, which is above the round-524 CTT
result (7.33) and level with the best `none` result (8.83 at r524 pelican, 8.67 at r524 village).

## What the two failures actually were

Both died at 1,948 s and 1,972 s — inside the old 1,950 s wall, before the gateway change took effect.
The change was made after those two runs had started and before pelican began. So of the three runs
under test, **one ran with the new ceiling and completed**.

This means the round does not yet show what the ceiling change buys. It shows that the two runs that
had no ceiling raise died where the old ceiling predicted, and the one that had it did not die.

## What is confirmed

- **Artifact early works when the run reaches build-write.** Pelican wrote `pelican.svg` and
  `pelican-preview.png` — it rendered and inspected its own output mid-run, which no earlier CTT round
  did. That is the looks-versus-repairs rule taking effect: the file `pelican-preview.png` exists only
  because the run rendered.
- **The input-review exit has not been exercised.** Neither village nor harbour got as far as a second
  `FAIL`; both died earlier. Pelican evidently passed its input review first time.

## What is not fixed

The same two defects, for the sixth consecutive artifact:

- legs read as structural tubes — the rubric called them "mechanical/structural tubes or hinges"
- the wing "rests against or floats in front of the handlebar" rather than gripping it

`limb-anatomy` was read and its taper obeyed in an earlier round (measured 2.80:1). The defect is not
taper, it is that the leg and the frame are drawn with the same value, the same stroke, and nearly the
same angle. `silhouette-separation` was written for exactly this and was in the catalog for this round;
the run did not reach the row that would have made it use the node.

## The honest summary of round 525

One of three runs completed. The completed run scored better than any previous CTT run. The two that
did not complete died at a wall that has been identified and removed, and they died before the removal
took effect. The next round is the first that measures the workflow under the current ceiling, and it
is the one that can answer whether the ordering changes are enough.

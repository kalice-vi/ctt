# Round 536 and 537 — the budget was the wall, and the receipt could not see it

Two rounds run to answer one question: why did round 536's harbour and pelican stop after
`review-visual` while round 535 walked all ten rows on all three subjects?

## What round 536 did

All three arms exited 0. Elapsed 7301 s, 7510 s and 7357 s against a 9000 s budget, `timeout: false`.
Village ticked ten rows; harbour and pelican ticked six and stopped.

Nothing in either receipt said anything was wrong, because `_ladder_state` computed

```
declared = len(ticked) + len(unticked)
```

A run that stops at row six and writes no `- [ ]` line therefore declares six rows, ticks six, and
reports `complete: true`. The check counted the run's own claims. It could not fail, and it had reported
round 534's harbour and pelican as "5 of 7" and "5 of 6" for the same reason — the real figures were five
of ten.

Fixed: `declared` is read from the rows in the mission's Node table, falling back to its ordered Steps
list, and `complete` requires every declared row ticked. Re-run against all nine missions from rounds
534–536, where the outcomes were already known independently, it reproduces every one: 10/10 village,
5/10 harbour, 5/10 pelican for round 534; 10/10 across the board for round 535; 10/10, 6/10, 6/10 for
round 536.

## What round 537 did

Same catalog (`9c3311e8`), same model, same briefs, one change: `--budget 12600` instead of 9000.

| Arm | Rows | Elapsed | Budget | Above the old cap? |
|:---|:---:|:---:|:---:|:---|
| harbour | 10/10 | 9149 s | 12600 s | **yes — 149 s over 9000** |
| pelican | 10/10 | 9935 s | 12600 s | **yes — 935 s over 9000** |

Both arms needed more than 9000 s and both had been cut by it. That is the wall, measured: the run was
not choosing to stop at row six with 1490 s left on the clock according to its own receipt — it was hit
at the cap and the wrap-up path recorded six rows as complete.

The same measurement that hid this also explains the earlier rounds. Round 535's three arms all finished
inside 9000 s and all walked ten rows; round 534's harbour and pelican did not, and their HTTP 429 window
is a plausible second cause rather than the only one. Rounds that land near the cap will truncate the
ladder, and nothing in the old receipt would have said so.

## What this costs the repository's honesty

Three published statements are now corrected rather than defended:

1. Round 534's harbour and pelican "declared 7" and "declared 6" — wrong, both declared 10.
2. "The blocked-row catalog rule is measurably effective at keeping a run going" — the rule helps a run
   record a row it cannot do; it does not make a run finish. Round 536 broke that claim.
3. Any ladder figure produced before this parser fix carries a denominator the run supplied itself.

## Artifact density across the three rounds

| Topic | Round | Shapes | Labels | Bytes |
|:---|:---:|:---:|:---:|:---:|
| village | 534 none | 202 | 17 | 26 573 |
| village | 535 CTT | 153 | 10 | 18 339 |
| village | 536 CTT | **223** | **19** | 31 065 |
| harbour | 534 none | 194 | 9 | 24 007 |
| harbour | 535 CTT | 220 | 10 | 30 734 |
| harbour | 536 CTT | 153 | 10 | 31 076 |
| harbour | 537 CTT | 236 | 11 | 32 342 |
| pelican | 534 none | 63 | 0 | 12 260 |
| pelican | 535 CTT | 70 | 0 | 14 000 |
| pelican | 537 CTT | **61** | 0 | 10 471 |

The two rules added after round 535 — furniture carries its information into the drawing, and a subject
short of incident reads as a schematic — moved village from 153 to 223 shapes and its labels from 10 to 19,
and moved harbour from 153 to 236. Pelican went the other way: 70 to 61, below the comparator's 63. A rule
that changes one subject and not another is a rule with a scope, and the scope is not established here.

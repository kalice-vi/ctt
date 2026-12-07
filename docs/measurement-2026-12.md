# Measured: CTT matches superpowers at peak, loses on variance

Nine artifacts in the original run, three locations (village, city, harbour) x three treatments
(none, superpowers, ctt), rendered to PNG and graded blind by vision on three axes: perspective
consistency, depth ordering, visual density. Each axis 1-10, total out of 30.

## Superseded — read `rounds-43-45.md` for the current conclusion

This file records the first nine artifacts, where the ctt arm averaged 9.2/30 and ranked last.
Seven later CTT artifacts change that: `r43 city-ctt` scored **21, tying superpowers city**, and
`r43 village-ctt` scored **20, tying superpowers village**. Over all seven CTT runs the mean is
14.7 with sd 5.7, against superpowers 20.3 with sd 0.5.

The ranking in this file was correct for the nine artifacts it measured and is wrong as a
statement about the arm. The arm's problem is not its ceiling — it reaches parity — it is an
eleven-fold larger spread, entirely in the bottom tail. Numbers below are kept unedited because
they are the baseline the later rounds are compared against.

## Scores

| asset | perspective | depth | density | total |
|---|---|---|---|---|
| village-superpowers | 8 | 8 | 4 | 20.0 |
| city-superpowers | 8 | 8 | 5 | 21.0 |
| harbour-superpowers | 8 | 8 | 4 | 20.0 |
| harbour-none | 8 | 8 | 3 | 19.0 |
| village-none | 2 | 7 | 4 | 13.0 |
| harbour-ctt | 3 | 4 | 3 | 10.0 |
| village-ctt | 2 | 5 | 3 | 10.0 |
| city-ctt | 1 | 3 | 3.5 | 7.5 |
| city-none | 1 | 2 | 2 | 5.0 |

| treatment | mean | perspective mean |
|---|---|---|
| **superpowers** | **20.3 / 30** | **8.0 / 10** |
| none | 12.3 / 30 | 3.7 / 10 |
| **ctt** | **9.2 / 30** | **2.0 / 10** |

CTT is 2.2x worse than superpowers. It is not first on any of the three locations.

## The specific failure

Superpowers scored 8/10 for perspective on all three scenes - it held one projection and every
element took it. CTT scored 1-3/10 on all three, and the graders named the same fault each time:
a top-down ground plane carrying front-facing buildings. Two incompatible conventions in one
image. The detail level was often higher than superpowers; the image still read as broken,
because the eye cannot resolve which direction it is looking from.

Graders described all three CTT artifacts as "programmer art".

## Why the rule that fixes this did not apply

The projection rule already existed in `build-write`. It reached none of these runs before the
drawing happened.

Measured on the best CTT run (city-ctt, 190 messages, 8 of 8 required pages opened in order):

| message | event |
|---|---|
| 16-20 | `write_file brief.md`, **`write_file district.svg` (8175B)**, `write_file NOTES.md` |
| 31 | first page opened: `authority` |
| 36-74 | policy, contract |
| 87 | design-plan |
| **135** | **`build-write` first opened - 117 messages after the SVG existed** |
| 150 | build-verify |
| 159-173 | review-visual, review-output, delivery-emit |

All eight required pages were opened, in order, with evidence. The artifact was finished before
the walk reached the page that governs how to build it. `authority` states plainly that the
artifact comes first when the task needs it, and `authority` is the only page every run reads
before it writes.

So the walk is not a guide here, it is a post-hoc audit. That is the finding that matters more
than the score: **eight required pages were fully satisfied and changed nothing about the
artifact**, because they were read after it was made.

## What changed in response

The projection rule now also appears in `authority`, immediately after the brief and before the
tiers, with the measured 8/10 against 1-3/10 attached so it is checkable rather than advisory.
`build-write` keeps the fuller treatment. Commits `6fc9ccb` and `3d567dc` on
`bench/loop-20261205`.

This does not by itself raise the score. It makes the rule reachable at the moment the artifact
is still being decided. Round 45 is the test of whether that is enough.

## Reproduction

```
python scripts/run_arm.py {village,city,harbour}-{none,superpowers,ctt} --round N
```

Artifacts land in `round<N>/runs/<topic>-<treatment>/`. Rendering and scoring is not yet
scripted; the nine PNGs used here are in `cache/scratch/svg-measure/`.

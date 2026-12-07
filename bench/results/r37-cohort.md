# Cohort r37 — 3 topics x 3 arms, one model, same briefs

Model `gpt-6-luna-silicloud` / `vilao`, plugin 3.4.10, budgets 900s / 100 turns.
Briefs sha256: village `e686891e`, city `9c054701`, harbour `78b6df74`.
Grader `bench/check_arms.py` (alias groups) + `bench/check_animated.py`.

## Required-term score and structure

| topic | arm | score | shapes | groups | text | style |
|---|---|---|---|---|---|---|
| village | ctt | **no file written** | - | - | - | - |
| village | none | 7/7 | 71 | 18 | 12 | no |
| village | superpowers | 7/7 | 78 | 17 | 12 | no |
| city | ctt | 8/8 | 71 | 14 | 20 | yes |
| city | none | 8/8 | 93 | 22 | 13 | no |
| city | superpowers | 7/8 | 61 | 24 | 18 | yes |
| harbour | ctt | 8/8 | 59 | 17 | 14 | yes |
| harbour | none | 8/8 | 77 | 15 | 13 | yes |
| harbour | superpowers | 8/8 | 85 | 16 | 11 | yes |

## Motion

| file | animations | periods | distinct | reduced-motion | seamless | families |
|---|---|---|---|---|---|---|
| harbour-ctt | 7 | 7 | yes | yes | yes | 4/4 |
| harbour-superpowers | 8 | 6 | yes | yes | yes | 4/4 |
| city-ctt | 0 | 0 | - | no | - | 3/4 |
| city-none | 0 | 0 | - | no | - | 3/4 |
| village-none | 0 | 0 | - | no | - | 3/4 |

## What this says

The CTT arm does not beat the comparators on structure or detail. It loses on shapes in both
topics where it produced a file (city 71 vs 93, harbour 59 vs 85) and produced nothing at all
for village after 744s. Harbour is the one place CTT matches a comparator on motion
(7 live animations, four families, reduced-motion honoured) and there it is close to but
below superpowers on both count and shape depth.

Nothing here supports claiming the CTT arm is better. The honest reading is that CTT currently
walks its pages without converting the walk into a denser artifact, and one run in three
produced no artifact at all.

## Round 38 - did the build-write fix help?

The fix said the artifact exists before `build-write` is cleared, and that the loop is
checkpointed once at the end. Re-ran village-ctt, the arm that had produced nothing.

| run | file | sec | score | shapes | groups |
|---|---|---|---|---|---|
| r37 village-ctt | none | 744.1 | - | - | - |
| r38 village-ctt | 7566 B | 321.3 | 6/7 | 57 | 10 |
| r37 village-none | 9721 B | 152.4 | 7/7 | 71 | 18 |
| r37 village-superpowers | 8904 B | 136.4 | 7/7 | 78 | 17 |

The fix moved the arm from producing no file to producing one, and halved the elapsed time.
It did not close the gap: 57 shapes against 71 and 78, and it is the only village entry that
misses a required term (`legend|key`) even though it is the only one carrying a style block.

So the diagnosis was right and the fix was worth making, and CTT still does not beat the
comparators on this task. Two things remain unexplained by the fix: r38 ran with
`session_id: null`, meaning the CTT runtime did not attach on that run at all, and the arm
produced its smallest artifact in the series on the round it got faster.

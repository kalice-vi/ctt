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

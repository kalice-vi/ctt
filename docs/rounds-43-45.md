# Rounds 43-45: CTT reaches the superpowers ceiling and then falls off it

Seven more CTT artifacts, same grading protocol as the original nine (blind vision, three axes,
1-10 each). This changes the conclusion recorded in `measurement-2026-12.md` and it reverses the
verdict on the `authority` patch.

## All sixteen graded artifacts

| asset | persp | depth | density | total |
|---|---|---|---|---|
| r43 city-ctt | 8 | 7 | 6 | **21** |
| superpowers city | 8 | 8 | 5 | 21 |
| r43 village-ctt | 8 | 8 | 4 | **20** |
| superpowers village | 8 | 8 | 4 | 20 |
| superpowers harbour | 8 | 8 | 4 | 20 |
| r44 village-ctt | 8 | 7 | 4 | 19 |
| none harbour | 8 | 8 | 3 | 19 |
| r44 harbour-ctt | 9 | 5 | 4 | 18 |
| r45 harbour-ctt | 3 | 4 | 3 | 10 |
| r45 village-ctt | 1 | 4 | 4 | 9 |
| r43 harbour-ctt | 1 | 2 | 3 | 6 |
| none village | 2 | 7 | 4 | 13 |
| none city | 1 | 2 | 2 | 5 |

## The ceiling is not the problem. The floor is.

| arm | n | mean | range | sd |
|---|---|---|---|---|
| superpowers | 3 | 20.3 | 20-21 | **0.5** |
| ctt (all rounds) | 7 | 14.7 | 6-21 | **5.7** |
| none | 3 | 12.3 | 5-19 | 5.7 |

`r43 city-ctt` scored 21 and **tied superpowers city**. `r43 village-ctt` scored 20 and tied
superpowers village. So CTT is capable of matching the best arm — the earlier claim that CTT
cannot beat a construction discipline was wrong, or at least premature.

What CTT cannot do is keep it. Superpowers scored 8/10 perspective on 3 of 3 scenes with sd 0.5.
CTT scored 8, 8, 8, 9 — and also 1, 1, 3 — across seven runs, sd 5.7. The gap is consistency, not
capability. Eleven times the variance, and the variance is entirely in the bottom tail.

## Per-round, and what that says about my own patch

| round | what changed | mean | artifacts |
|---|---|---|---|
| 43 | reviewer prompt fixed | 15.7 | 21, 20, 6 |
| 44 | catalog summaries fixed | **18.5** | 19, 18 |
| 45 | **authority projection section (my patch)** | **9.5** | 9, 10 |

The two rounds before my patch averaged 17.1 across five artifacts with a top of 21. The round
after it averaged 9.5 across two, with a top of 10.

Comparable pairs, same location, same model, only the catalog differs:

```
village:  r44 = 19  ->  r45 = 9    (my patch present, -10)
harbour:  r44 = 18  ->  r45 = 10   (my patch present, -8)
```

I cannot claim my patch caused this. n=2, and run-to-run variance in this arm is sd 5.7, so a
10-point swing is inside the noise this arm already produces. What I can say is that it is not
shown to help, on a round where it coincided with the two worst non-`harbour` scores in the set.
Combined with round 45's own transcript evidence — svg at row 20310, `authority`-with-rule at row
20319, zero mentions of projection afterwards — the honest read is that my patch did nothing and
may have cost something.

The mechanism if it did cost something is not mysterious: I added ~1000 characters to a page
every run reads, on a run that was already writing its artifact before reading that page. A
longer mandatory page is more context spent on a page the model skips past anyway.

## What actually correlates with the good runs

`r43 city-ctt` (21) and `r43 village-ctt` (20) both held one projection. Both came from the round
where the reviewer prompt was fixed. `r44` (19, 18) also held one projection — catalog summaries
fixed. The three failures (r43 harbour 6, r45 two artifacts 9/10) did not.

So the discriminator is still "did this run hold one projection", exactly as the first nine
artifacts showed. What rounds 43-44 add is that CTT *can* land on the right side of that
discriminator, twice, at superpowers parity. Round 45 shows it can also miss twice in a row with
a rule about projections sitting in its context.

## Honest status against the goal

Condition 1 asks that CTT clearly beat the other two arms. Measured over 7 CTT artifacts vs 3 per
baseline: **CTT mean 14.7, superpowers 20.3, none 12.3.** CTT beats `none` and loses to
superpowers on mean. On peak it ties. On consistency it loses badly.

That is not "clearly better". The goal is **not met**, and the useful new information is that it
is not met for a reason that is addressable — a variance problem with a demonstrated ceiling at
parity — rather than the ceiling problem I reported before.

## Recommendation, since the numbers changed the answer

Revert the `authority` projection section (`3d567dc`). It is not supported and it is the only
change in this series with a negative comparable pair. Keep `6fc9ccb` (domain-neutral pages,
heredoc fix) and the round-43 reviewer prompt fix, which are the two rounds with the best scores.

Then attack variance rather than capability: the failures are runs that never picked a projection
at all. A per-run assertion before the artifact is accepted — one sentence in `build-verify`
requiring the run to state which projection it used — is cheaper and more testable than more prose
in `authority`, and it targets the actual failure mode.

## Reproduce

```
python scripts/run_arm.py {village,city,harbour}-ctt --round {43,44,45} --max-turns 120 --budget 1500
python scripts/render_arms.py --round 43   # and 44, 45
```

Renders used for this grading: `renders-all/round{43,44,45}--*.png`.

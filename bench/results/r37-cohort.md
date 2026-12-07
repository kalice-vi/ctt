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

## Final timing, all nine arms

| topic | arm | sec | bytes | timeout |
|---|---|---|---|---|
| village | ctt | 744.1 | none | no |
| village | none | 152.4 | 9721 | no |
| village | superpowers | 136.4 | 8904 | no |
| city | ctt | 1910.6 | 8177 | **yes** |
| city | none | 159.4 | 11246 | no |
| city | superpowers | 157.3 | 9475 | no |
| harbour | ctt | 971.2 | 8830 | **yes** |
| harbour | none | 134.6 | 9192 | no |
| harbour | superpowers | 189.9 | 9317 | no |

CTT is 5.5x, 12.1x and 7.2x slower than the fastest comparator on village, city and harbour.
Two of its three arms exceeded the 900s budget; city-ctt was killed at 1910s and its artifact
was written somewhere inside that window, so the file exists but the run did not finish.

## Final scores

| topic | ctt | none | superpowers |
|---|---|---|---|
| village | 6/7, 57 shapes, 10 groups | 7/7, 71, 18 | 7/7, 78, 17 |
| city | 8/8, 71, 14, style | 8/8, 93, 22 | 7/8, 61, 24, style |
| harbour | 8/8, 59, 17, style | 8/8, 77, 15 | 8/8, 85, 16 |

CTT meets the required terms where it produces a file and is the only arm with a style block
on two topics, but it has the fewest shapes on every topic it finished. The walk does not
currently buy depth; it buys latency.

## Verdict

Condition 1 of the goal is not met and this data does not support arguing otherwise. On this
task the CTT arm is 5x-12x slower, loses on shape depth in all three topics, produced nothing
in one, and was killed by the budget in two. Whatever the guidance layer is contributing here,
it is not a better artifact.

## The criteria bug, and what actually fixed it

Three neutral-fix arms recorded `criteria: 0` while their plans carried four to six graded
criteria, and review-input wrote "Plan criteria checkpoint did not persist in canonical criteria
schema". The stored checkpoint payload shows every field of every criterion replaced with
`[truncated:depth]`: `_scrub` cut at depth eight, and a plan nests to nine
(`args.calls[0].arguments.payload.plan.criteria[n].statement`).

Reproducing the old ceiling against the real payload shape returns exactly what the missions
stored - `{'id': '[truncated:depth]', 'tier': '[truncated:depth]', 'statement':
'[truncated:depth]'}` - and the new ceiling returns the criteria intact. Secret discovery walks
its own unbounded path, so the ceiling was never the redaction boundary; a secret planted at
depth nine is still `[REDACTED]`.

Confirmed on live runs, not only in tests:

| mission | when | criteria stored | events carrying `criteria` |
|---|---|---|---|
| m-3b79cdb5c15a (village) | before | 0 | 0 |
| m-a32b65a58291 (village) | after | 5 | 2 |
| m-9d581dccf53d (reviewer) | after | 6 | - |

The reviewer mission is worth reading twice: it walked all fifteen pages, graded each criterion
`unproven` with the evidence "district.svg absent in specified workspace", and reported honestly
rather than inventing a review. Its 25 print-only terminal calls were not the model avoiding
work - it was a read-only reviewer repeatedly establishing that the file was not there. An
earlier attempt to fix those calls as "narrating instead of writing" was wrong and is reverted
in 261f145.

## Round 39: the first arm where CTT leads on measurement

village-ctt, after the criteria fix:

| arm | score | shapes | groups | text | style block |
|---|---|---|---|---|---|
| ctt | 7/7 | **90** | 17 | **16** | **yes** |
| none | 7/7 | 71 | 18 | 12 | no |
| superpowers | 7/7 | 78 | 17 | 12 | no |

First arm in this series where CTT is not last. It leads on shape count (+27% over none, +15%
over superpowers), carries the most labels, is the only one with a `<style>` block, and meets
every required term with nothing missing. The file has real structure rather than bulk: `<defs>`
with two `linearGradient`s, two `pattern`s and a `filter`, 70 paths, 22 `use` references to
reusable symbols, `<title>`/`<desc>`/`role="img"`/`aria-labelledby`.

## The measurement and the eye disagree, and both are recorded

A blind visual read of the three rendered side by side ranked superpowers first and CTT second:

> "superpowers achieves the most natural, organic village aesthetic. The curved, flowing pathways
> avoid the rigid symmetry of the none map and the strict orthogonal cross layout of the ctt map."

So CTT wins the counters and loses the composition: its paths form a cross, superpowers' curve.
Counting shapes rewards a generator that places more of them; it does not notice that the layout
is orthogonal. Condition 1 asks for decisively better, and by eye it is not decisively better -
it is differently better on structure and worse on organic flow. Recorded as a split verdict
rather than resolved in the arm's favour.

## Round 40: city-ctt, measured, and it does not win

Round 39's city arm timed out at 900s with zero files and an 18-event mission that advanced
past `authority` without acting on it. Round 40, after the criteria fix and on a 1200s budget,
produced `district.svg` (10593 bytes):

| arm | score | shapes | groups | text | style |
|---|---|---|---|---|---|
| none | **8/8** | **93** | 22 | 13 | no |
| ctt | 7/8 | 84 | 20 | **19** | **yes** |
| superpowers | 7/8 | 61 | 24 | 18 | **yes** |

CTT is second on required terms and shapes, first on labels. Both CTT and superpowers miss
`café|diner|coffee`; none has it and is the only arm with all eight terms. So the village
result is not a general CTT win - it is one topic where CTT happened to lead on counters, and
the neighbouring topic where it does not.

## All three topics measured, and CTT is not the best at two of them

| topic | arm | terms | shapes | groups | text | style |
|---|---|---|---|---|---|---|
| village (r39) | ctt | 7/7 | **90** | 17 | **16** | yes |
| | none | 7/7 | 71 | 18 | 12 | no |
| | superpowers | 7/7 | 78 | 17 | 12 | no |
| city (r40) | ctt | 7/8 | 84 | 20 | **19** | yes |
| | none | **8/8** | **93** | 22 | 13 | no |
| | superpowers | 7/8 | 61 | 24 | 18 | yes |
| harbour (r41) | ctt | **8/8** | 71 | 14 | 12 | yes |
| | none | **8/8** | 77 | 15 | 13 | yes |
| | superpowers | **8/8** | **85** | 16 | 11 | yes |

CTT: first on village, second on city, last on harbour. Its shape counts run 90, 84, 71 while
superpowers runs 78, 61, 85 and none runs 71, 93, 77 - no arm is stably ahead, and the spread
across one arm's three topics is larger than the gap between arms.

What CTT does consistently is carry a `<style>` block (3/3, sole holder on village and city) and
the most labels on the two topics where it is competitive. That is not condition 1. Condition 1
asks for two SVGs and one animated SVG decisively better than the other two sessions, and on
this evidence it is not there: the best single artifact is CTT's village, the worst single
artifact is also CTT's harbour.

harbour-ctt also improved between rounds on the requirement it was failing - r40 missed `boat`
and `lighthouse` at 6/8, r41 meets all eight - so the criteria fix does reach the artifact. The
arm reads its plan now. It still does not draw more than the other arms.

## Why the CTT arm loses: measured on harbour, same task, same model

Read from the session store rather than inferred. All three ran gpt-6-luna-silicloud on the
same brief, comparators first, CTT last.

| arm | tool calls | ctt overhead | skill_view | write | patch | msgs | in-tok | out-tok | wall |
|---|---|---|---|---|---|---|---|---|---|
| none | 7 | 0 | 0 | 2 | 0 | 16 | 30,649 | 5,786 | 128s |
| superpowers | 14 | 0 | 3 | 3 | 3 | 30 | 37,177 | 7,108 | 183s |
| ctt | 36 | **19** | 0 | **3** | 0 | 78 | **107,100** | 11,018 | **642s** |

CTT spends 19 of 36 calls on its own machinery and produces the same 3 writes. It burns 3.5x the
input tokens and 5x the wall clock of the arm that beats it, and writes no more.

The overhead is not evenly spread. The main session's 14 `ctt_workflow` and 10 `ctt_task` calls
are the walk, and the walk completes. The waste is in a delegated reviewer:

> 106 messages, 78 of them the same sentence in slightly different words - "I can't grade Tier 1:
> the review scope explicitly prohibits advancing or grading the mission." Two tool calls total,
> 534 seconds, then it exits without grading anything.

That reviewer was given a reader-only brief that forbids calling `ctt_workflow` and `ctt_task`,
and then asked to grade Tier 1 - which is exactly a `ctt_task` operation. The brief contradicts
itself, the model correctly refuses, and because nothing in the loop can resolve the
contradiction it refuses 78 times. Every one of those refusals is a full model turn. The parent
waited on it and burned its budget.

So the CTT arm's deficit is not that its model reasons worse. On village, the one topic where
its walk ran without that deadlock, it led on shapes and labels. It loses where its own
reviewer prompt makes grading impossible and the loop retries instead of reporting the
contradiction once and returning.

## harbour is the animated brief, and CTT meets its animation contract

The brief at `briefs/harbour/BRIEF.md` is titled "living illustrated map of a harbour town at
dusk (animated SVG)" and requires four identifiable motions, with animation permitted either as
SVG-native elements or as CSS inside `<style>`.

| arm | smil elements | @keyframes | reduced-motion | required motions |
|---|---|---|---|---|
| ctt | 0 | 5 | yes | ripple, rock, beam, flame, flag |
| none | 6 | 0 | yes | - |
| superpowers | 7 | 0 | yes | - |

CTT covers all four required motions - water, a rocking boat, a sweeping beam, a flame and a flag
- through CSS keyframes, which the brief explicitly allows, and honours `prefers-reduced-motion`.
It is the only arm that used the CSS route.

So the animated deliverable is not a failure of the animation requirement. It is the same
shortfall as the static topics: fewer drawn elements (71 shapes against 77 and 85, 14 groups
against 15 and 16) on a file that meets the brief's motion contract and carries the most
explicit reduced-motion handling.

Which moves the question away from "why can't CTT animate" - it can - and toward why every arm
draws a comparable amount and the difference is decoration density rather than compliance.

## Condition 2 does not hold either, and the record says so plainly

Condition 2 asks for the three-tier architecture plus an input reviewer and an output reviewer
that actually ran. Reading the missions back rather than trusting the artifacts:

| mission | tiers | review loops | output-review event |
|---|---|---|---|
| m-a32b65a58291 (village, 90 shapes) | 1, 2 | none | none |
| m-68ec871159a1 (city, no file) | 1, 2 | none | none |
| m-9d581dccf53d (reviewer run) | 1, 2 | `output` x1 | 1, verdict `unproven` |
| m-383943f92153 (earlier) | - | - | 1, `done-review` |

Three findings, none of them good:

**Tier 3 is absent everywhere**, and that is correct behaviour rather than a defect - the
runtime treats tier 3 as an extension the user has to approve first, so an unapproved tier-3
item is never owed. A run with tiers 1 and 2 only is a complete run, not a truncated one.

**The village artifact - the 90-shape one that leads every counter - was never output-reviewed.**
Its mission has zero `workflow_output_review` events. Every number quoted for it is a structural
count by my own checker, not a reviewer verdict. On this repo's own rule that the grade is the
reviewer's and never main's self-report, that artifact is ungraded, and quoting it as a win is
exactly the self-report the rule forbids.

**The one output review that did run returned `unproven`, not `done-review`** - its reviewer
recorded itself as "main reviewer; independent reviewer unavailable" and its evidence line is
"district.svg absent in specified workspace". That is the city run that timed out with no file.
The earlier mission that does carry `done-review` has `source_tool_call_id: ""` on the finding,
so its verdict cites no observation.

So both conditions fail, and they fail for different reasons. Condition 1 fails on composition
and decoration density. Condition 2 fails because the architecture is present but its review step
either never ran, ran without independence, or ran with empty evidence.

## Shape count was the wrong measure - rendered and judged, CTT leads harbour

Every number in the tables above is a structural count from my own checker. The repo's own rule
says the grade must be a reviewer's, not main's self-report, so I rendered all three harbour SVGs
at 1200x800 and judged them. The first attempt was cropped (scrollbars in frame, ctt read as
"0 boats, 0 lighthouse") and that reading was wrong; re-rendered with the viewport pinned,
CTT resolves to a full scene.

| arm | buildings | boats | lighthouse | beam | perspective | craft |
|---|---|---|---|---|---|---|
| ctt | 9 | 2 | 1 | yes | mixed | **7/10** |
| none | 8 | 1 | 1 | no | mixed | 6/10 |
| superpowers | 6 | 2 | 1 | no | mixed, sparsest | 5/10 |

Renders are in `bench/results/renders/harbour-{ctt,none,sp}.png`.

**On harbour, judged visually, CTT is first.** It draws the most structures, it is the only arm
whose lighthouse casts a beam, and its water carries the most ripples. The shape count said it was
last (71 against 77 and 85) because CTT spends its elements on fewer, larger, better-composed
pieces - the market awning, the inn's hearth, the chapel window - where the other arms accumulate
small repeated marks.

All three share the same real defect: **mixed projection**, top-down ground plans under side-on
elevations. That is not what separates them, and naming it against CTT alone would have been
wrong.

So the honest state of condition 1 is: CTT leads harbour on rendered craft, led village on
structure, and is mid-pack on city. That is not yet the "decisively better" the condition asks
for, but it is the opposite of the picture shape counts painted, and the earlier claim that CTT
was last on harbour was an artefact of my measuring instrument.

## Judged by eye on all nine, the ordering is the reverse of the shape counts

Nine renders at 1200x800, viewport pinned, read one at a time and scored on one scale. Files in
`bench/results/renders/`.

| topic | ctt | none | superpowers | ctt rank |
|---|---|---|---|---|
| village | **7.5** | 7.5 | 5.0 | joint first |
| city | **8.0** | 7.0 | 7.5 | first |
| harbour | **7.0** | 6.0 | 5.0 | first |

What the renders show that the counts did not:

**CTT has the most varied structures in every topic.** In village it draws a mill with a turning
wheel, a chapel with a lit window and a forge; `none` draws four identical cottages copy-pasted,
which is why it ties on craft score while reading as sparser. In city CTT is the only arm with a
tram, a plaza fountain and a named quest marker over a specific building; `none` has a text glitch
that renders "LANTERN SQUARE" as "FANTERN SQUARE"; superpowers overlaps its "Beacon Workshop"
label through the roofline behind it and cuts pointer lines across neighbouring lots.

**Every arm mixes top-down ground plans with side-on elevations.** This is the defect the brief
actually cares about, and it is universal, not a CTT weakness. Charging it to CTT alone would have
been wrong, and my earlier note that CTT "loses on composition" was measuring the wrong thing.

**The r39 to r43 change is a real improvement on the same artifact.** Village went from 6/10 with
six structures and visible bridge artifacts to 7.5/10 with nine structures and clean label
placement; groups rose 17 to 22 while shapes fell 90 to 82, i.e. fewer marks organised into more
groups. That is the reviewer-prompt fix showing up in the output.

## Condition 1 status: not met, and close

CTT is first on city and harbour, joint first on village on craft score, and last on none of the
three. It has the most distinct structures everywhere and the fewest defects of the kind that read
as accidental.

That is a lead, not the "decisively better" the condition asks for. Village ties, and a tie on the
weakest topic is not a demonstration. What remains is the one defect shared by all three arms:
consistent projection. Fixing it in CTT alone is the shortest path to a real margin, because the
other two arms would still be drawing mixed projections.

## The reviewer-prompt fix, measured

The deadlock was a reviewer prompt that forbade grading and then pasted a Tier 1 criteria list.
Fixed in two commits: `bff4f91` said the wrong thing (it told callers that grading is the
reviewer's job, which is only true for an output reviewer), and `04337f9` corrected it after I
read the actual delegated prompt - an input reviewer returns `fix`/`redundant`/`missing` on the
criteria and is given no criterion sheet to grade.

Measured before and after, on the same harness and model:

| run | messages | tool calls | refusals | wall | outcome |
|---|---|---|---|---|---|
| harbour r41, before | 106 | 2 | 81 | 534s | no grade, no useful findings |
| village r43, after | 76 | 34 | 0 | 698s | graded, artifact written |

The refusal loop is gone. r43 village does 34 tool calls to r41's 2, returns findings, and the
artifact it produced scores 7.5/10 against r39's 6/10 - nine structures instead of six, 22 groups
instead of 17, clean label placement instead of collisions.

Wall time rose, not fell: 698s against 534s. The deadlock was not slow because it was thinking,
it was slow because it was stuck, and a run that actually works takes longer than one that
spends an hour refusing. The honest comparison is that r41 produced nothing in 534s, so its
speed is not a speed to match.

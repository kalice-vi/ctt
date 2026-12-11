# Round 524: full matrix, and no treatment wins every topic

> **Correction: the rankings and repair ratios below are not accepted comparative evidence.**
> The CTT village screenshot was cropped; a full-viewport 10-reviewer panel is pending.
> Of its 14 patch calls, 12 affected the mission, one affected the SVG and one affected NOTES.
> Message-position fractions are not elapsed budget fractions. All profiles had a hidden 1800s
> internal run budget. See `measurement-corrections.md`. Original text is retained for audit.

Three topics × three treatments, one model (`gpt-6-luna-silicloud`, `vilao`, `ultra`), one brief per
topic sha-pinned by the harness, 5,400 s budget each, run sequentially so no two arms shared the clock.

## Result

| topic | arm | craft | reads | comp | mean | bytes | animations |
|---|---|---|---|---|---|---|---|
| harbour | **none** | 6.0 | 7.0 | 7.0 | **6.67** | 23,873 | 6 |
| harbour | superpowers | 6.0 | 4.0 | 7.0 | 5.67 | 25,979 | 0 |
| harbour | three-tier | — | — | — | **no artifact** | — | — |
| pelican | **none** | 9.0 | 9.0 | 8.5 | **8.83** | 8,803 | 0 |
| pelican | superpowers | — | — | — | **asked a question** | — | — |
| pelican | three-tier | 7.0 | 7.0 | 8.0 | 7.33 | 10,577 | 10 |
| village | **none** | 9.0 | 8.0 | 9.0 | **8.67** | 26,108 | 0 |
| village | superpowers | 8.5 | 7.5 | 9.0 | 8.33 | 22,846 | 0 |
| village | three-tier | 9.0 | 7.0 | 9.0 | 8.33 | 30,766 | 0 |

`none` wins all three. `three-tier` is never first and is joint-second at best.

## The four failures, all recorded rather than smoothed over

**`harbour-three-tier`: no artifact.** `returncode 2` after 1,954 s at row 2 of 10:
`Provider has been unresponsive (no response received) for 5 consecutive stale attempts`. Third
occurrence of this same provider fault in this bench (r520, r521, r524-harbour). It is not a workflow
fault and not a model fault — the same arm on village produced an artifact on the first attempt.

**`pelican-superpowers`: asked a question instead of working.** `returncode 0`, 96 s,
`artifact_absent_reason: asked_a_question_instead_of_working`. The brief asks for a file; the arm
returned prose. This is the one outcome no guidance can rescue, and it cost the comparison a data
point.

**`village-three-tier`: 3 ticks of 10 with an artifact on disk.** Rows 1-3 recorded, row 4
(`build-write`) never recorded despite the artifact existing, rows 5-10 untouched. The run rendered,
looked once, made two repairs and answered.

**`pelican-three-tier`: 4 ticks of 10.** Stopped after `build-write`, never reached `build-verify`.

## What actually separates the arms

Read from each session's own `state.db`, not from what the runs said about themselves:

| arm (village) | messages | first artifact at | % spent before artifact | looks | repairs | looks/repair |
|---|---|---|---|---|---|---|
| none | 36 | msg 10 | 28% | 3 | 2 | 1.50 |
| superpowers | 46 | msg 10 | 22% | 3 | 4 | 0.75 |
| three-tier | 95 | msg 79 | 83% | 1 | 14 | 0.07 |

The arm with guidance spends 5/6 of its run producing documents about the artifact and 1/6 making it.
The arm with none starts drawing at message 10 and has the rest of the run to look and repair.

## The wing-and-leg defect is universal

Every artifact that got drawn fails the same two tests, in every arm:

- **Legs read as structural tubes.** Uniform width, flat circular joint discs, no taper. The
  `limb-anatomy` node asks for a 2.5-4:1 root-to-contact taper and a named joint chain; the
  three-tier arm produced a leg whose taper measured 2.80:1 in an earlier round and still read as a
  strut, because taper is not the whole of it — value separation from the frame is.
- **Wing rests on the bar rather than gripping it.** `none` at pelican r524 is the single exception:
  it drew an articulated wing tip that wraps the bar and the rubric called the grip. That is a `none`
  arm beating the technique nodes at the exact job `limb-anatomy` step 5 exists to do.

## What this establishes and what it does not

Establishes: on these three topics, with this model, the three-tier workflow makes artifacts that are
graded no better than the ones an untreated session produces, at 2-6× the wall clock, and it fails to
complete its own ladder in two of three runs.

Does not establish: that the nodes are wrong. The plans, criteria and reviews the three-tier arm
produces are visibly better documents. They do not survive into the artifact, because the run that
writes them has no budget left to draw.

The fix follows from the table, not from taste: the artifact has to exist before half the run is
spent. That is a change to the ladder's ordering and to what the planning rows are allowed to cost,
and it is not made in this file.

# Why the three-tier arm loses to no treatment, measured

> **Correction: the rankings and repair ratios below are not accepted comparative evidence.**
> The CTT village screenshot was cropped; a full-viewport 10-reviewer panel is pending.
> Of its 14 patch calls, 12 affected the mission, one affected the SVG and one affected NOTES.
> Message-position fractions are not elapsed budget fractions. All profiles had a hidden 1800s
> internal run budget. See `measurement-corrections.md`. Original text is retained for audit.

Round 524, topic `village`, three arms, one model (`gpt-6-luna-silicloud`), one brief, 5,400 s each.
The CTT arm scored 9/7/9 by a blind visual rubric. The `none` arm scored 9/8/9. CTT cost 6.6× the
messages and lost.

This is the measurement that explains it, taken from each arm's own session database — not from a
transcript summary and not from what the runs said about themselves.

## The numbers

| arm | messages | first artifact written at | % of session spent before an artifact existed | looks (`vision_analyze`) | repairs (`patch`) | looks per repair |
|---|---|---|---|---|---|---|
| `none` | 36 | msg 10 | **28%** | 3 | 2 | **1.50** |
| `superpowers` | 46 | msg 10 | **22%** | 3 | 4 | 0.75 |
| `three-tier` (CTT) | 95 | msg 79 | **83%** | **1** | **14** | **0.07** |

Tool distribution, same sessions:

| tool | none | superpowers | three-tier |
|---|---|---|---|
| `read_file` | 3 | 1 | **21** |
| `patch` | 2 | 4 | **14** |
| `vision_analyze` | 3 | 3 | **1** |
| `browser_exec` | 4 | 4 | **0** |
| `write_file` | 2 | 2 | 3 |

## What the timeline shows

The CTT arm's message indices:

```
 2  skill_view          opens the workflow
 4-52  read_file / patch / web_search / delegate_task     rows 1-3: plan, research, review-input
54  delegate_task       input reviewer
79  write_file          first artifact exists            <- 83% of the run is behind this point
83-87 terminal          render attempts
89  vision_analyze      the only look at the result
91  patch               repair 1
93  patch               repair 2
    (answer)            no second render, no second look
```

Two separate defects, and the second is the one the catalog already forbids.

**Defect 1 — the artifact arrives at 83%.** Rows 1 to 3 are plan, research and the input review,
and they consumed 77 of 95 messages. Every one of those rows produces a document about the
artifact. None of them produces the artifact. The arm then had 17% of its run left to draw, render,
look and repair — and it did all four badly, because there was no room to do them twice.

`none` and `superpowers` spent 22-28% and had the remaining 72-78% for the part that gets judged.

**Defect 2 — one look, fourteen blind repairs.** The CTT arm rendered, looked once, patched twice, and
answered. `none` looked 3 times and repaired 2 times — a look for every repair, which is what
`build-verify` demands: *a repair is verified by a new render, not by the diff*. The CTT arm made 14
text edits to a drawing it had looked at once, and then stopped looking entirely.

## What this rules out

- **Not the model.** Same model string in all three receipts, read from the artifact's own receipt
  file.
- **Not the brief.** All three arms were graded against byte-identical `BRIEF.md`, sha-pinned by the
  harness.
- **Not the canvas.** All three artifacts declare `viewBox="0 0 1200 800"`.
- **Not the guidance being wrong.** The CTT arm followed its workflow correctly. Rows 1-3 did what
  their pages say. The pages are individually right and the sum of them is a trap.

## The defect in one sentence

Ten rows of documentation before the first mark is a design that assumes documentation is free. For a
task whose output is looked at rather than read, the artifact has to exist early enough that there is
budget left to look at it more than once.

## What would fix it, and what has to be measured to know it did

A rule that the artifact exists before half the run is spent, and a rule that every repair is
followed by a fresh look. Both are measurable from the session database with the table above:

- `% of session spent before first artifact` — target under 50% for arms that produce an artifact.
- `looks per repair` — target at least 1.0; below that, repairs are text surgery on an unlooked-at
  image.

Neither number is visible to the model while it runs, which is why both belong in the workflow as a
checkpoint rather than in a report afterwards.

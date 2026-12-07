# The animated artifact: CTT is below the brief, superpowers meets it

The goal asks for "2 SVGs and 1 animated SVG" from the CTT session. Every grading pass before this
one treated all three scenes as still images. That was wrong: `harbour` is the animated brief, and
it was never measured against its own requirements.

`briefs/harbour/BRIEF.md` requires, verbatim:

> At least four distinct, purposeful animations that a viewer can identify without a caption

plus seamless loops (first frame equals last), differing periods so the scene never pulses in
unison, a `prefers-reduced-motion` state, and no whole-map translation.

A still frame cannot show a loop. So this is measured from source with
`scripts/check_animation.py`, then the seamless-loop claim is checked separately by comparing the
first and last value of every SMIL `values` list.

## Result on the three graded harbour artifacts

| arm | distinct animations | periods | SMIL count | reduced-motion | loop jumps |
|---|---|---|---|---|---|
| **superpowers** | **4** | 6 | 7 | yes | 0 |
| **ctt** | **3** | 7 | 7 | yes | 0 |
| none | 2 | 5 | 6 | yes | **1** |

Against a requirement of ≥4 distinct animations:

- superpowers **meets** it at exactly 4
- ctt is **below** at 3
- none is below at 2

The concrete defect in the CTT artifact is not subtle: it has seven SMIL animations and seven
distinct durations, which is more period variety than either baseline, but only **three distinct
targets** — so several of those animations share an element. The brief asks for four animations a
viewer can tell apart, not for four timing curves.

What CTT does get right: zero loop jumps, where `none` ships a `stroke-dashoffset` animation going
`0` to `-30` and snapping back. And it has the reduced-motion state. So this is not a failed
artifact — it is an artifact that satisfies the craft requirements and misses the count.

## Why this matters more than the still-frame tally

The still-image scores said `r43 harbour-ctt` was 6/30 and the `harbour` scene was CTT's worst.
Three of the four harbour CTT runs (r43 through r45) scored 6, 10, 18 — and the one graded 6 was
graded purely on how it looked at rest, with no credit for having the right number of animations
or for looping cleanly.

On the animated axis, which is the axis this artifact is actually judged on, the ordering is
**superpowers 4 > ctt 3 > none 2**. CTT is in the middle, and it is one animation short of the
brief rather than structurally broken.

## Honest position

Condition 1 needs CTT "clearly better than the other two arms" on 2 SVGs and 1 animated SVG.
Measured on the artifact's own requirements:

| axis | ctt | superpowers | none |
|---|---|---|---|
| still scenes, mean of 8 | 14.0 | 20.3 | 12.3 |
| still scenes, best | 21 (tie) | 21 | 19 |
| animated: distinct | 3 | 4 | 2 |
| animated: loop jumps | 0 | 0 | 1 |

CTT ties the peak on stills, loses on the animated count, and is the only arm of the three that
beats `none` on both loop integrity and count without being the best at either. That is not
"clearly better". It is second.

The one-sentence diagnosis: CTT produces an artifact that is *correct* about more things than
either baseline and *excellent* at fewer of them, which is exactly the shape a guidance layer
would be expected to produce — and not the shape the condition asks for.

## Reproduce

```
python scripts/check_animation.py <dir-with-svg>
```

Exit code is 1 when dead keyframes or a non-looping animation is found. Note it reports
`no prefers-reduced-motion block` as a problem for the six still scenes, which is correct of the
tool and irrelevant to those briefs — those briefs do not ask for animation at all.

# r528: a verify that passed a criterion the artifact fails, and a repair batch that was never looked at

Two defects, both measured against the delivered file rather than inferred from the transcript.

## 1. `build-verify` reported 160 checks passing, and the artifact fails its legend criterion

The run's row 5 record reads:

```
output: XML parse: PASS; canvas: 1200x800; nodes: 318;
        external=0 unresolved_local=0 image/script/foreignObject=0;
        key-place labels INN,SMITHY,HERBALIST,TRADER,QUEST,COMMONS, minimum font 10 CSS px;
        primary road 66 px, secondary [42,34,34,34,34], ratio 1.94; ...
```

The criteria set includes `v-legend`. The delivered `village.svg` has eleven `<text>` nodes:

```
ENTRANCE · FERN ROAD | EXIT · GLASSFEN | SOUTH TRAIL | INN | SMITHY |
HERBALIST | TRADER | QUEST | LANTERNROOT | A WAYFARER'S VILLAGE… | COMMONS
```

There is no legend. Not a weak one — none. Every check in that list tests something the file does
have, and not one of them tests the criterion the file misses.

**The mechanism:** the verification was written as a list of checks the run already knew would pass —
parse, canvas size, external refs, label presence, road widths, shadow count. A verification is only
worth its cost if it can fail. A list built from what the artifact contains will always report success,
and it will report it in a detailed, confident, specific voice that reads like rigour.

**The fix is not "check the legend too."** It is that a verify must walk the criteria list and produce
one observed result per criterion id, because the criteria are the only complete inventory of what is
required. The label list it checked was a subset it chose itself.

## 2. The last repair batch was never rendered, and the scores fell

r528 produced two versions of `village.svg`. Both were rendered at 1200×800 and graded by the same
vision model, on the delivered bytes:

| version | requirements | craft | close inspection |
|---|---|---|---|
| before the reviewer-driven edits (28,644 B) | 4 | 4 | 4 |
| **delivered**, after those edits (28,641 B) | 3 | 4 | **2** |

The delivered version's own row 6 record says it: *"a previous render confirmed the Trader apron and
Quest sign clearance, but the final SVG edits above were not rendered again."* It knew the edits were
unlooked-at. It shipped them anyway, and the close-inspection score halved.

The grader names concrete damage that was not present before: a path to the Herbalist clipping across
the main road under a floating triangular wedge, a disconnected wedge hovering over the Trader path,
and the Commons label box overlapping the plaza shadow.

**This is the "looks must keep pace with repairs" rule, and it is the first measured instance of
violating it costing visible quality.** The rule was written from the r524 observation (14 edits, 1
look). Here is the same failure with an A/B of the artifact itself: the edits were real, they were
unverified, and they made the picture worse than the version they replaced.

## What this means for the ladder

Row 6 (`review-visual`) is where this should have been caught, and it nearly was — the run delegated an
independent full-size review, received findings, and edited in response. The gap is that the loop ended
one step early: findings → edits → **stop**, with no third step back to the render. A review loop whose
last action is an edit has not closed; it has opened a new unverified state and stopped.

The node now needs that stated as a rule rather than left to inference: a review loop closes on a
render, never on an edit.

## Still unmet

Ten rows, six run. The artifact exists and is a finished-looking map, but it fails a Tier 1 criterion it
was never checked against, and the delivered version is worse than the one before its final edits.
Condition 2 fails; condition 1 cannot be assessed on an artifact in this state.

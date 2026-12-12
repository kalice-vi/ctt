# A seam is a coordinate problem, not an effort problem

r532 and r533 both drew a road network and both got the same reader verdict — *separate pieces with
visible seams where branches meet the trunk*. Three rounds, three repairs, four rules about parts, and
the seam survived every one. This note explains why, because the reason is not effort and not taste.

## What the markup actually says

r533's road network, every stroke that carries a road:

```
w=72  M24 667 C126 673 177 641 241 603 C312 560 385 518 470 455
w=70  M693 326 C750 283 813 260 872 228 C924 201 964 171 1008 145 C1064 113 1125 73 1178 39
w=48  M507 339 C485 302 459 281 433 256
w=48  M467 448 C409 438 350 421 270 431
w=48  M699 453 C761 466 806 496 870 538
w=46  M697 488 C756 529 803 578 858 640
w=52  M900 213 C934 194 971 167 1017 139
```

Every route is a clean single stroke — the part-count rule passed on all of them. And every route ends
at a coordinate that no other route begins at:

| route | ends at | does any other route start or end there? |
|---|---|---|
| west approach | `470 455` | no |
| north road | `693 326` | no |
| healer spur | `507 339` | no |
| west spur | `467 448` | no |
| south-east spur | `699 453` | no |
| south spur | `697 488` | no |

Six routes, six endpoints inside a few pixels of each other, none shared. So there are six places where
a road stops and the next one starts a few units away, and the renderer fills none of them. That gap, and
the round cap that closes each stroke, is what a reader calls a seam.

The plaza is an oval with its own outline. The spurs are aimed at it and stop outside it. Nothing
overlaps, nothing merges — because nothing was ever asked to.

## Why four rules failed to catch it

Each rule counted a property of the *notation*: sub-paths per stroke, stacked layers, word-bearing
frames, parts against through-lines. All four were satisfied by r533. The defect lives in the
*coordinates*, which no rule looked at.

A run cannot feel a seam. It can only compute one, and the computation is trivial:

> **Two routes are joined when a terminal coordinate of one equals a terminal coordinate of another, or
> lies on the other's path.** A route whose endpoints touch nothing is a route with open ends.

## The rule

For every connector in the artifact — a road, a pipe, a wire, an arrow, a flow, a dependency edge, a
citation, a link — record its terminal coordinates, then check them pairwise. Report:

```
connectors: 7 drawn, 2 shared endpoints, 10 open ends
```

Ten open ends on seven connectors means the network has ten places where a line stops in space. That is
the seam count, and it is countable before any render.

**The build instruction that follows from it:** do not pick endpoints by eye. Define the nodes the
network must pass through first — one coordinate per place that something connects to — and make every
connector's endpoints *be* those node coordinates. A route drawn from "near the plaza, about here" to
"over by the inn" will always end near the things rather than on them, and no amount of restyling
closes a gap that the coordinates put there.

**And the repair, when the count is high:** rewriting the strokes does nothing while the endpoints stay
where they were. Move the endpoints onto the shared node coordinates — or insert the node coordinate
into every route that passes through it — and re-render. That is a coordinate edit, and it is the only
kind of edit that closes this defect.

## What this means for the three rounds so far

| round | wide strokes | sub-paths each | reader's seam count |
|---|---|---|---|
| r531 | 52 elements / 13 routes | 4 stacked passes each | 5 |
| r532 | 21 | 1 | 5 → 3 |
| r533 | 13 | 1 | 3 |

The part count fell by three quarters and the seam count fell by two. They are different measurements of
different things, and only the second one is what the reader sees. Three rounds optimised the first.

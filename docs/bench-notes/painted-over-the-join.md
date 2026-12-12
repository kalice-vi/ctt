# The road arrived inside the plaza and the plaza was painted over it

r534 finally passed the containment test that three rounds had failed: all seven roads end inside the
plaza polygon. The reader still reported four to six seams at the plaza, and six of ten reviewers said it
independently. Both are true, and the reason is draw order.

## What the markup says

```
char   9856   road  w=41
char   9965   road  w=31
 ...
char  11155   road  w=31     <- all 14 road strokes end here
char  12644   g     inn
char  18045   g     commons   <- plaza, with a solid fill and a drop-shadow filter
char  19981   g     market-stall
char  21376   g     bridge
```

Roads drawn before the plaza: **14**. Roads drawn after: **0**.

The plaza is a closed path with `fill="#d3c59b"` and a shadow copy behind it. Every road that ends inside
its outline is *underneath* an opaque surface, so the last 30–60 units of each road — exactly the part
that would make the join read as a merge — is painted out. What the eye sees is a road running up to an
edge and stopping there. That is indistinguishable, at normal viewing size, from a road that was never
finished.

The containment measurement was correct and useless on its own: the geometry agreed, the rendering
disagreed, and the measurement had no opinion about paint order.

## The rule this produces

> **A join only exists if the joining thing is not covered by the thing it joins.** Two conditions, and
> both are required:
> 1. the connector's endpoint lies inside the destination — geometry;
> 2. the connector is painted after the destination, or the destination is not opaque where they meet —
>    render order.

Checking only the first is how a round can pass every test it owns and still ship a visible defect.

Countable, and it is one comparison over the document:

```
destinations: 7
connectors ending inside a destination: 7
connectors drawn BEFORE the destination: 7   <- every one
```

## What that means for the shape of the fix

Reordering alone is wrong. Painting all roads after the plaza would put road surface on top of the plaza's
rim and shadow, which reads as a road crossing over the plaza rather than into it. What makes a merge read
as a merge is the plaza's own edge treatment continuing across the road mouth — the rim line breaks where
the road enters, the way a kerb has a dropped section at a crossing.

So the construction is: destination first, then its rim, then the connector, and then the rim's break
where the connector crosses it. The break is the thing that says "this is a way in". Without it you get a
line across the mouth; with all roads on top you get a road over the plaza.

## Three rounds, three different invisible causes

| round | the measure passed | the picture still failed | because |
|---|---|---|---|
| r532 | sub-path count 1.00 | 3 seams | the strokes were separate and met at points |
| r533 | 0 open endpoints | 4 seams | endpoints met each other, not the destination |
| r534 | 7/7 endpoints inside the plaza | 4–6 seams | the destination was painted over them |

Each fix was correct and each one moved the measurement without moving the picture. The lesson is not that
the measurements were wrong — each was a real property — but that **a defect survives every property that
does not name it**, and the cheapest way to satisfy a property is to leave the defect alone.

What caught it in the end was not a count: it was ten reviewers looking and six of them naming the same
place. That is the argument for `aim` criteria in one sentence.

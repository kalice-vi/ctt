# r534 village, ten blind reviewers

Ten independent ballots against the same image, the same brief, no arm names, letters reshuffled per
reviewer. Model: `nvidia/nemotron-3.5-super-vl:free` via OpenRouter, `reasoning.effort: minimal`,
`max_tokens: 12000`.

## Scores

| reviewer | req | craft | insp | seams |
|---|---|---|---|---|
| 1 | 4 | 4 | 4 | 0 |
| 2 | 5 | 5 | 5 | 0 |
| 3 | 5 | 4 | 4 | 6 |
| 4 | 4 | 4 | 4 | 0 |
| 5 | 4 | 4 | 4 | 0 |
| 6 | 5 | 4 | 4 | 0 |
| 7 | 4 | 4 | 4 | 0 |
| 8 | 4 | 4 | 4 | 2 |
| 9 | 5 | 4 | 3 | 5 |
| 10 | 4 | 4 | 3 | 4 |

| | mean | median | sd | range |
|---|---|---|---|---|
| requirements | **4.40** | 4 | 0.49 | 4–5 |
| craft | **4.10** | 4 | 0.30 | 4–5 |
| inspection | **3.90** | 4 | 0.54 | 3–5 |
| seams | **1.70** | 0 | — | 0–6 |

Zero failed ballots.

## The part that matters: what they named

Ten sentences, and they cluster into three defects. Counting them is the point of running ten:

**A. The frame reads as an infographic, not a playfield — 4 of 10.**
> *"The oversized title banner and wayfinder key frame the map like a branded postcard rather than a
> neutral explorable playfield."*
> *"The header and wayfinder panel dominate the top edge, making the artifact feel more like a branded
> infographic than an open explorable area."*

The brief says *"should read as an explorable playfield rather than a logo or prose infographic"* and
*"do not bury the map in typography"*. Four reviewers said the delivered artifact does the thing the
brief names as the failure mode. That is a **Tier 1 requirements miss**, not a taste difference.

**B. Connectors stop at the plaza and at walls — 5 of 10, and the encoding is specific.**
> *"The four primary path connectors stop in hard seams at the edge of the central plaza rather than
> merging into continuous navigable path."*
> *"The path connectors terminate with visible hard seams at the central plaza and bridge abutment."*
> *"Paths stop at building walls instead of connecting clearly to doors, undermining readable
> accessible entrances."*
> *"Building entrances terminate at walls with hard seams and no clear door thresholds, so accessible
> entry points are ambiguous."*

Four of these explicitly say the seams are *at the plaza*, which is exactly what the coordinate
containment test passed on (7/7 endpoints inside the polygon). B was found by the paint-order analysis in
`painted-over-the-join.md`: all 14 road strokes are drawn before the plaza group, so the last 30–60 units
of each road is under an opaque fill.

The door-threshold variant is new and is the same defect one level down: roads reach a building's wall,
not its door, and nothing marks where the way in is.

**C. Mixed projection — 1 of 10.**
> *"The buildings mix top-down roof footprints with front-facing door elevations, breaking a consistent
> top-down projection for the playfield."*

One reviewer only, so it is a note rather than an established defect. It is a real property of the
artifact and cheap to check: pick a projection and hold it.

## What this panel settles

1. **Craft 4.10 / requirements 4.40 is the best this arm has scored**, and the two clusters A and B are
   both fixable from the sentences alone. Neither needs a new measurement.
2. **Defect A is the one no count would have caught.** Every place is present, labelled and countable;
   what is wrong is that the labels dominate. That is a composition judgement and it took readers.
3. **The seams survived the containment test and the panel found them anyway.** 6 of 10 named them, in
   their own words, at the exact place the geometry said was fine. This is the strongest evidence yet
   for `kind: aim` criteria: the thing that caught it was readers looking, not a property.

## Honest limits of this measurement

- One model, ten samples. The scores are stable (craft sd 0.30) but a second model would test whether
  the *scale* is shared. There is no second vision model available on this host right now.
- The seam count is the least stable number in the table — 0 to 6 on the same image. Reviewers who said
  `SEAMS: 0` still described hard seams in the FLAW line, so the count and the sentence disagree. Read
  the sentences, not the count.
- Absolute values are not comparable to the earlier r524 panel, which used different reviewers, a
  different prompt and a different scale. Only within-round comparisons mean anything.

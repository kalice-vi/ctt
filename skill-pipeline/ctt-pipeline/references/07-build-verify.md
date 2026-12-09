# Build: prove the artifact works before claiming it

## Leave evidence, not impressions

Leave observable evidence of the write and of the check. Mark an outcome unverified until its
essential checks run — an unrun check is not a passing check.

For substantial work, inspect the real consumption surface. Link a weakness to an
observation, or record an evidence-backed no-change decision. Repair essential weakness within
a bounded budget, and obtain a fresh observation of changed bytes before claiming a
user-visible improvement.

## If the deliverable is meant to be seen

Open the final artifact at its real display size — the real player, page or export — and
repair visible defects before delivery:

- text clipped by an edge, or unreadable over art
- routes or markers crossing structures they should avoid
- borders cropping content
- required detail the brief asked for, missing

Re-check the changed bytes. A structural or syntax pass cannot certify what a person actually
judges, and the thing the user will judge is the thing to check.

Use the strongest check the artifact allows, in this order:

1. **Run it.** Code: execute the failing case again and the adjacent cases it could break. Query:
   run it and read rows. Calculation: recompute from source, do not trust the number you copied.
2. **Render it, if a person will look at it.** Anything seen rather than queried gets rendered at
   its real size and looked at — see `build-write` for how, including the projection rule when a
   scene has a ground plane. If the render path genuinely cannot run, say so in the notes and leave
   the visual claim unverified. Never describe an unrendered file as looking right.

   When the render shows a scene, state in one line which projection you chose and that every
   element follows it: `isometric 30deg, held` or `flat front elevation, held`. This is not a
   formality. Measured over thirteen graded scenes, the runs that could name one projection
   scored 8-9/10 for perspective and the runs that could not scored 1-3/10 — including runs with
   a written projection rule already in their context. If you cannot name which one you used,
   the scene has two and you have not looked closely enough yet.
3. **Compare it, if it must agree with something.** Two records that should match get matched, and
   every difference gets a reason.

4. **If one thing is meant to drive another, does the driver move with it?** A rider whose legs stay fixed
   while the pedals turn, a sail that never moves in a wind that does, a lever that pulls nothing - the
   mechanism animates and the thing operating it does not, and the reader sees immediately that no energy
   is moving through the picture. The panel said this in exactly these words about the same artifact across
   five consecutive rounds: **"the legs and feet remain fixed while the crank rotates"**, ten reviewers out
   of ten in the last one. If the brief asks for a driven mechanism, the driver animates on the same loop -
   or the mechanism is not driven by it and the brief is not met.

Name which check you used. A claim with no named check is a guess in a confident voice.

## Measure the thing, do not eyeball it

Where the artifact has quantities that a script can extract — label boxes, row counts, totals,
line lengths, element positions, pixel colours at a coordinate — compute them and assert on them.
Eyeballing is for judging whether the result is any good; it is not for establishing whether a
number is right.

Keep the checker output with the deliverable notes. A measurement you cannot show is a measurement
the reviewer has to take on trust.

## Do not impose this on a simple task - but never lower the bar to pass

A straightforward objective task does not need the rendered-art loop. Match the rigour to
what the user will actually judge.

What this permission does **not** cover: re-scoping a Tier 1 criterion, softening a threshold, or
dropping a check because it is inconvenient or because the artifact already failed it. That is moving
the goalposts, and it is worse than an honest unverified - the reviewer will re-grade the original
criterion and the mismatch is a failed task. When a check fails, either fix the artifact or record
the criterion `unverified` with the reason and what would unblock it.


## Where this page sits

The page after this one is **`review-output`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

Call `ctt_workflow(action="next", page_id="build-verify")` and the next page arrives with
the response.

## Three questions before you call a drawing finished

A blind panel named the same three defects in a delivered map, in its own words. They are not taste and
they are not specific to maps: each is a question you can answer in ten seconds against a render, and
each was visible to a reader at delivered size.

1. **Does anything overlap what it names?** "The herbalist sign and central label are difficult to
   read." A label sitting on the geometry it labels is worse than no label - the reader spends attention
   decoding it. If it cannot be placed without overlap, move the feature or drop the label.
2. **Does every connector arrive somewhere?** "Several paths end abruptly." A path whose end does not
   meet a door, a plaza or a marked exit is decoration, and decoration makes the picture lie about where
   it is possible to go. Every line has two ends and both of them land.
3. **Is there one projection?** "The buildings' front-facing style weakens the top-down consistency."
   Facades in a top-down plan are two coordinate systems in one frame, and the reader has to translate
   between them. Whatever the brief fixes - top-down, side-on, isometric - the whole artifact uses it.

Answering these costs one render and one careful look. Not answering them costs the delivery, because a
reader sees all three immediately and concludes the artifact was not looked at before it was sent.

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

Re-render and re-check the changed bytes. A structural or syntax pass cannot certify what a
person actually sees.

For an SVG on this host there is no rasteriser library to reach for: `cairosvg` imports but
`cairocffi` cannot load a native `cairo-2` library on Windows, so it fails at `dlopen` no matter
how many times it is imported or reinstalled. Do not spend turns on it. Render through the
browser you already have — open the artifact as a `file:///C:/…/artifact.svg` URL and screenshot
it — and look at the pixels. If the render path genuinely cannot run, say so in the notes and
leave the visual claim unverified; never describe an unrendered file as looking right.

## Labels: compute the boxes, do not eyeball them

Where the artifact carries text labels, compute their boxes — a short script over the
generated markup is usually enough — and assert each label sits fully inside the canvas with
a margin, and shares no area with another label or with the art it names. Keep the checker
output with the deliverable notes.

## Do not impose this on a simple task - but never lower the bar to pass

A straightforward objective task does not need the rendered-art loop. Match the rigour to
what the user will actually judge.

What this permission does **not** cover: re-scoping a Tier 1 criterion, softening a threshold, or
dropping a check because it is inconvenient or because the artifact already failed it. That is moving
the goalposts, and it is worse than an honest unverified - the reviewer will re-grade the original
criterion and the mismatch is a failed task. When a check fails, either fix the artifact or record
the criterion `unverified` with the reason and what would unblock it.


## Where this page ends

The page after this one is **`review-output`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

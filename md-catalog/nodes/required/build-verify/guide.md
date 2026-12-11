# Build: prove the artifact works before claiming it

> **Before you leave this node, append one block to the mission file at**
> `<the mission file you opened in row 1, beside the artifact>` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

## Read `verify-claim` at this row, in this node

The checks below are what you run. `nodes/required/verify-claim` is how you write the result down, and
the two are one act: a check whose output never reaches the record is a check the next reader cannot
see, and a record whose `output:` field holds a summary instead of an observation is a claim the next
reader will trust and shouldn't.

Open `verify-claim` before the first check in this node. Its four lines — `ran:`, `output:`, `verdict:`,
`residual:` — are the shape every block you append here takes. It costs one file read, and it is the
difference between a row that records a measurement and a row that records an intention.

## Leave evidence, not impressions

Leave observable evidence of the write and of the check. Mark an outcome unverified until its
essential checks run — an unrun check is not a passing check.

For substantial work, inspect the real consumption surface. Link a weakness to an
observation, or record an evidence-backed no-change decision. Repair essential weakness within
a bounded budget, and obtain a fresh observation of changed bytes before claiming a
user-visible improvement.

## If the deliverable is meant to be seen

Open the final artifact at its real display size — the real player, page or export — and
repair visible defects before delivery. The exact command that works on this machine, the flags that
hang it, and how to pin a frame of an animation are in `nodes/optional/render-and-look`; open that
before inventing a renderer, because a timeout on a bad flag reads exactly like a machine that cannot
render and it is not the same thing:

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

   **No browser tool is not an excuse and it is the normal case.** Chrome and Edge are on disk and both
   take `--headless=new --screenshot=`; the exact command is in `build-write` step 1. A run that writes
   "no renderer available" has usually not looked. Measured over eighteen runs, every one recorded that
   sentence and none had rendered a single file.

   When the render shows a scene, state in one line which projection you chose and that every
   element follows it: `isometric 30deg, held` or `flat front elevation, held`. This is not a
   formality. Measured over thirteen graded scenes, the runs that could name one projection
   scored 8-9/10 for perspective and the runs that could not scored 1-3/10 — including runs with
   a written projection rule already in their context. If you cannot name which one you used,
   the scene has two and you have not looked closely enough yet.
3. **Compare it, if it must agree with something.** Two records that should match get matched, and
   every difference gets a reason.

4. **If one thing is meant to drive another, does the driver actually drive it?** The driven part moves and
   the driver does not: an animation cycle with an operator that stays frozen, a callback that fires while
   the input it should read never changes, a report whose figure is not the one the query returns, a
   procedure whose step 4 assumes what step 2 was supposed to produce. The artifact looks finished and
   nothing flows through it. Check the link, not just the two ends.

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

The page after this one is **`review-output`**. Advance only when what this page asked for is recorded,
and the artifact it verifies actually exists. A page that was read but not acted on is not progress.

## Three questions before you call it finished

A blind panel named the same three defects in a delivered artifact, in its own words. They are not taste
and they are not about that medium: each is a question you can answer in ten seconds, and each was
visible to a reader at delivered size. The medium column is one instance, not the rule.

**1. Does anything collide with what it sits on?**
A label placed on the geometry it labels; a tooltip covering the control it describes; a log line
interleaved with the record it explains; two sections of a report making the same point twice; a
segment in a diagram crossed by a line that means something else. The reader spends attention decoding
the collision instead of reading the thing. *If it cannot be placed without collision, move the feature
or drop the addition.*

**2. Does every connection arrive somewhere?**
A path whose end meets nothing; a link that opens a 404; a reference to a function that does not exist;
a citation to a source that does not say that; a heading with no content under it; a variable assigned
and never read. Every line has two ends and both must land. *A connector that arrives nowhere is
decoration, and decoration makes the artifact lie about what it does.*

**3. Is there one frame of reference?**
Facades drawn onto a top-down plan; two units mixed in one column; a document that switches between
past and present tense without reason; a codebase using two coordinate conventions in one module; a
report citing one currency and totaling in another. The reader has to translate between systems, and
translation is where they stop trusting you. *Whatever the brief fixes, the whole artifact holds it —
and you can name which one you used.*

Answering these costs one careful look. Not answering them costs the delivery, because a reader sees
all three immediately and concludes the artifact was not looked at before it was sent.

## A repair is verified by a new render, not by the diff

The check that matters is the one after the change. A render proves what the artifact *was*; the edit
proves what the source now *says*; neither proves the artifact now looks repaired, and they diverge
exactly where a repair is most likely to go wrong — a path moved into the wrong group, a transform
inherited from a parent, a stroke drawn under the fill, an element pushed outside the viewBox.

So every repair re-enters the render. Write it as a loop, not a step:

1. render, look, name the defect in the artifact's own terms
2. change the source
3. **render again and look at the new picture** — not at the diff, not at the source
4. if the defect is still there, the change did not address it; say so rather than moving on

Measured across three runs that rendered: one rendered, found the defect, repaired it and rendered
again — the repaired artifact is the only one in the set with the part its criteria asked for. The two
that rendered once did not repair, and the run that followed them did not render at all and then wrote
`gap: no actual rendered visual inspection was performed` while ticking the row done.

**A `gap:` saying you did not look is not a check, it is a confession with a tick beside it.** If the
render did not happen, the row is not done.

## A failing verdict blocks the tick, and schedules the repair

`verdict: fail` is not a note you attach to a row you are closing. It has two consequences and both
are required:

- **The tick comes off.** A row whose own record says a criterion failed is not `- [x]`, and a ladder
  that shows it ticked is a ladder that lies. Write the block without the tick, name the failed
  criterion in `verdict:` and what repair it needs in `residual:`.
- **Step 3 runs before you consider the row finished.** The repair loop above ends at a second render,
  not at an edit. An edited source with no new look is an unverified change, and it is the exact state
  that gets delivered as if it were repaired.

Measured: a run recorded `verdict: initial-render bicycle-assembly fail (pedals unclear)`, added pedal
bars, a saddle cap and a reshaped wingtip, wrote `residual: the revised SVG was not re-rendered`, then
answered the user and stopped — five rows short of the delivery, with the failing verdict still
sitting in its own record. Its budget had 1,924 s left. The failure was not that it could not finish;
it was that a fail was treated as a closing remark.

If the repair cannot be made within the row's budget, the row stays unticked and the `residual:` says
what a later row would need. That is an honest unfinished row and the next row is where it gets
picked up. What is not available is a ticked row whose `verdict:` reads `fail`.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one. This
node's block carries the four lines `verify-claim` defines, because the checks above are what makes
them fillable:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
ran: <the command, render or inspection that produced the evidence>
output: <what it returned — counts, ids, exact strings, never a summary like "looks correct">
verdict: <pass|fail> <which criterion ids, and for a fail what defect was named>
residual: <what is still open after this row, or "none">
```

A block here without `ran:` and `output:` is the intention this node exists to replace.

Take the number and name from the workflow's node table, since the same node sits at a different
number in different workflows. Append with `patch` (anchor on the file's last line and replace it with
that line plus this block) so earlier records are never truncated: `write_file` refuses to overwrite a
file it has not just read, and an overwrite is how a run loses every record above it.
See `nodes/required/checkpoint/guide.md` for the full rule.

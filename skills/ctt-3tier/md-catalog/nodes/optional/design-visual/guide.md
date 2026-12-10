# Design: what a visual deliverable needs

> **Before you leave this node, append one block to the mission file at**
> `<the mission file you opened in row 1, beside the artifact>` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Read this when the deliverable is meant to be looked at — an illustration, map, poster,
scene or UI — and before you plan the build.

## Art direction first

State the art direction (palette, depth, lighting, texture, density) and the concrete
visible criteria you will judge by.

A flat diagram that only enumerates the required items is not equivalent to the illustrated
playfield, map, poster or asset the brief asks for.

## Density and integration

Plan a density and integration pass for scenes:

- secondary props per zone — fences, carts, barrels, plants, signage, figures — varied
  rather than cloned repeats
- worn ground or aprons where structures meet terrain
- lighting that separates foreground from background

Density is not item count. Twenty identical <items> do not make <place> busier than five
varied ones in the right places.


## Commit the look before you build it

A visual decision made only in your head cannot be reviewed, and by build time it is invisible. Put it in
the plan now, while it costs one call to change: name the subject, the composition, the palette, and the
size the thing is drawn for.

The `subject` line is the one to get right: name the parts that make it identifiable — not the category
it belongs to. "A <object class>" fails review; "<the specific thing, with the parts that distinguish it,
below it" can be checked against the picture.

## A contact that measures right can still read wrong

Geometry and legibility are different tests, and passing the first does not pass the second. Two parts
can overlap by the required margin — every distance correct in the source — and still read as two shapes
colliding rather than one part holding another.

Measured case: a figure's limb was drawn to within 6 px of the part it was supposed to grip, the
criterion said `overlap ≥ 2 px`, every coordinate checked out, and two independent looks at the rendered
image both reported "two shapes colliding, the limb simply cuts across the bar." The numbers were right
and the picture was wrong, because a correct overlap has no shape that shows *holding*: no taper toward
the contact, no warp around the gripped part, no occlusion in the right order.

So write the criterion to name the **read**, not only the distance:

- not *"the limb overlaps the bar by ≥ 6 px"* but *"the limb narrows to meet the bar and the bar passes
  behind it, so the picture reads as a hand on a grip rather than two shapes crossing"*
- not *"the limb reaches the part it acts on"* but *"the limb is drawn as a limb — origin, joint, taper —
  and is not mistakable for a structural member of the thing it stands on"*

`observable` can still carry the numbers. It must also carry the one word a grader cannot get from the
numbers: *what the shape has to look like for the contact to be believed*.

**The test:** describe the region out loud without naming the objects — "a tapered form meeting a
cylinder, the cylinder passing behind it" versus "a pointed shape ending against a line". If the
description fits both the right and the wrong drawing, the criterion is measuring position and not
legibility, and a correct score will hide the defect.

## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, record it in the same mission and move to the next row.

A page read and not acted on is not progress. Reading is necessary and it is not the work.

## Where this node ends

The next node is the row **below this one** in the workflow's node table — open the table, take that
row, and open its node. Do not stop here because the artifact exists or the page was read: a page read
and not acted on is not progress.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: <what you actually did, in one sentence>
saw: <what you observed, not what you expect>
gap: <what is still open, or "none">
```

Take the number and name from the workflow's node table, since the same node sits at a different
number in different workflows. Append with `patch` (anchor on the file's last line and replace it with
that line plus this block) so earlier records are never truncated: `write_file` refuses to overwrite a
file it has not just read, and an overwrite is how a run loses every record above it.
See `nodes/required/checkpoint/guide.md` for the full rule.

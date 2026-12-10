# Design: one projection, and ground that answers to it

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Read this before drawing any scene, map or playfield, and again before delivery.

## Choose one projection and hold it

Choose a single projection and hold it for every element — including props, labels and the
paths between them.

The recurring defect in generated map art is not missing detail but a clash inside one
frame: streets and plazas drawn flat and top-down while buildings stand in side profile, so
nothing agrees about where the ground plane is and the scene reads as stickers on a board
rather than a place.

State the projection in one sentence before building — top-down with roofs only, true side
elevation, or a fixed oblique/isometric angle with one stated axis pair — and treat every
element that violates it as a defect.

## Then make the ground answer

- A path must end at a threshold a person could cross — a door, gate, step, quay or dock.
  Never in open ground beside a building.
- A structure must sit on something, with worn ground, apron or shadow where it meets the
  terrain, so it is not floating over the background.

## Make it concrete, not aspirational

"Keep one projection" fails in practice because the easiest way to draw a building is a
rectangle with windows and a door — an elevation — even when the ground beneath it is a
plan. Naming the projection is not enough; name what each element may be drawn as.

- **Top-down (plan).** A building is its **footprint plus roof**: an outline in plan, roof
  ridge or hatch, maybe a chimney or skylight seen from above. No front facade, no row of
  windows along a wall, no shop door standing upright. A person, cart or boat is a small plan
  silhouette or a simple dot, not a front-facing figure. Paths are lines in the same plane as
  the streets.
- **Oblique / isometric.** Every element shifts along the same two axes. A building shows the
  same two faces as its neighbours, and verticals all stay parallel to one another.
- **True elevation.** Nothing has a plan: no roads seen from above, no plazas as areas.

## The two giveaways

Both visible at a glance:

- a row of windows or a doorway drawn as an upright rectangle on a building whose neighbours
  are seen from above
- a vehicle, person or crate drawn from the front while the ground under it is a plan

Counting items is not the test; agreeing about the ground plane is. If the frame mixes,
rebuild the odd elements in the chosen projection rather than adding more detail.

## Self-check before delivery

By looking at the render: pick any two adjacent structures and ask which way each one faces.
If the answer differs, the frame has a projection clash and the piece is not finished.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

             payload={"plan": {"projection": ...}})

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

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

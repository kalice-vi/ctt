# Review: reading a rendered artifact

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Read this when the deliverable is meant to be seen, and review it at its real display size.

## Name concrete visible defects before closing

- text or marks clipped by an edge
- labels overlapping other labels, or sitting on busy art
- illegible contrast
- dead zones the brief expected to be used
- paths or routes that stop short, or cut through structures
- inconsistent depth or lighting
- parts that must meet but do not: a rider that never touches the vehicle, a limb with no
  body, a connector that does not reach its surface, an arrow that stops beside its target, a
  label sitting off the thing it names, a joint drawn open where the drawing implies contact

Repair what you can, re-render, and re-check the changed bytes. Report any defect that
remains instead of calling the artifact polished.

## Check the frame as a composition, not as a list of pieces

Required items can all be present while the image still fails as a picture. Look at the
render and ask these in order, naming the location of each answer:

- **Projection.** Does every element agree on where the ground plane is? Streets and plazas
  flat while buildings stand in profile is a clash inside one frame, not a style. Name the
  two disagreeing elements.
- **Grounding.** Does every path end at something a person could cross rather than in open
  space beside a structure? Does every structure sit on the terrain, rather than float over
  it?
- **Legibility.** Is each label fully inside the frame, clear of the art it names and clear
  of every other label, at final display size?
- **One light story.** Is there a single consistent light direction, or do some elements
  carry shadows while others carry none?

A finding is blocking when a viewer can point at it without being told; polish when it only
shows at magnification. Do not trade these away for item count.

## The projection tell

A mixed frame has a specific signature, and finding it takes one look rather than an
argument: **an upright rectangle of windows, or a standing doorway, on a building whose
neighbours are seen from above.** If the roads are a plan and any building shows its front
wall, the frame is mixed — blocking, not style, because it makes the ground plane ambiguous
everywhere.

Check the props too, since they are drawn last and copied from wherever: a tram, cart, boat
or figure seen from the front on plan ground is the same defect at smaller scale.

Report it as: which two elements disagree, and what the chosen projection actually is.
"Mixed perspective" alone tells the builder nothing to rebuild.


## Look at it the way the user will

A visual claim made without looking at the rendering is a guess. Record what you actually saw:

             payload={"plan": {"review_loops": {"output": {"planned": 1, "ran": 1, "size": "<w>x<h>",
                 "verdict": "PASS|FAIL",
                 "findings": [{"id": "<criterion id>", "saw": "<what is in the rendering>",
                               "expected": "<what the criterion asks>"}]}}}})

Open the artifact at the size the user will see it, not at the size that makes it look right. Copy the
findings in as `saw` and `expected` side by side: a finding with no `saw` is an opinion about a file you
did not open.

## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

             payload={"plan": {"review_loops": ...}})

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Mandatory: look at the artifact, then record the loop

- Review the **artifact you produced**, with an independent sub-agent (`delegate_task`), and give it
  the render: capture the picture with the browser tool, or with Chrome headless when there is no
  browser tool (command in `build-write`, step 1 — it is the case that actually happens in a CLI run).
  **A render that was not taken is not a render that showed nothing wrong.** Measured over eighteen
  runs: every `build-verify` record said "no renderer available" and every `review-output` graded from
  the XML, so no run in that set had ever seen its own artifact. Reading the source is not looking at it —
  the best review recorded so far found a leg-phase bug in the animation and missed that the
  assembly had **no fastener at all**, because a missing fastener is invisible in code and obvious in the
  image.
- Check the **contact** a criterion names, not the presence of two objects: the part resting on the
  part that supports it, the connector seated in its socket, the label attached to what it names. Two
  objects side by side is the
  failure this rule exists to catch.
- **Follow every line to both of its ends before you grade.** Not *is the part there* — *does each end
  land on something*. Measured: the highest-scoring artifact in a set of twenty-three, graded 5/5 Tier 1 by
  a reviewer that had rendered and looked, had a part connected to nothing, with a stroke running out to that orphan end. Every part the criteria listed was present. The reviewer counted
  parts, as the criteria told it to.

  For each connector, say where end A sits and where end B sits, out loud, in the record. A stroke whose
  second end arrives nowhere is the failure this rule exists to catch, and it survives a part-count.

- A verdict reached without looking is `UNVERIFIED`, not `PASS` — and an `UNVERIFIED` row is not a
  finished row. Render, look, then record. `gap: no actual rendered visual inspection was performed`
  under a tick is a record of not doing the node.

- **After a repair, render again and look at the new picture.** The repair is not verified by the diff.
  Measured across the runs that rendered at all: the one that re-rendered after repairing is the only
  artifact in the set that carries the part its criteria named; the ones that rendered once never
  repaired, and the one that skipped rendering graded the source.

- Then **write the loop**, and put the render path in `artifact` so the loop is checkable:

                payload={"plan": {"review_loops": {"output": {"planned": 1, "ran": 1,
                           "loops": [{"n": 1, "reviewer": "<sub-agent>", "verdict": "PASS|FAIL|UNVERIFIED",
                                      "artifact": "<path opened> via <tool call id>",
                                      "findings": [...], "repaired": [...]}]}}}})

- Fix what the review finds before you deliver; an unaddressed finding is scored as a failed task.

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

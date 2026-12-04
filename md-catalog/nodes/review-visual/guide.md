# Review: reading a rendered artifact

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

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="review-visual",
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

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="review-visual",
             payload={"plan": {"review_loops": ...}})
    ctt_workflow(action="next", page_id="review-visual", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Mandatory: look at the artifact, then record the loop

- Review the **artifact you produced**, as an independent sub-agent **on this mission** (`delegate_task`), and give it
  the render: capture the picture with the browser tool. Reading the source is not looking at it —
  the best review recorded so far found a leg-phase bug in the animation and missed that the
  bicycle had **no chain at all**, because a missing chain is invisible in code and obvious in the
  image.
- Check the **contact** a criterion names, not the presence of two objects: feet on the pedals,
  body on the saddle, hand on the handle, plug in the socket. Two objects side by side is the
  failure this rule exists to catch.
- A verdict reached without looking is `UNVERIFIED`, not `PASS`. Then **write the loop**:

      ctt_task(action="checkpoint", mission_id="<id>", event_key="review-loops",
                payload={"plan": {"review_loops": {"output": {"planned": 1, "ran": 1,
                           "loops": [{"n": 1, "reviewer": "<sub-agent>", "verdict": "PASS|FAIL|UNVERIFIED",
                                      "artifact": "<path opened> via <tool call id>",
                                      "findings": [...], "repaired": [...]}]}}}})

- Fix what the review finds before you deliver; an unaddressed finding is scored as a failed task.

## Where this page ends

The page after this one is **`review-output` — the capture you just took is its first input**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

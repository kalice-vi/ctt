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

## Labels: compute the boxes, do not eyeball them

Where the artifact carries text labels, compute their boxes — a short script over the
generated markup is usually enough — and assert each label sits fully inside the canvas with
a margin, and shares no area with another label or with the art it names. Keep the checker
output with the deliverable notes.

## Do not impose this on a simple task

A straightforward objective task does not need the rendered-art loop. Match the rigour to
what the user will actually judge.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done that, advance:

`ctt_workflow(action="next", page_id=<this page>, source_tool_call_ids=[...])`

and read the page it names. Do not start the artifact from this page alone: the pages after
it carry the plan, the three tiers of criteria and the two review loops, and stopping here
leaves all of that unwritten.

## This is not the end of the task

The page after this one is `review-output`: review what you just produced before you deliver.
Ending the run here — artifact written, no output review — fails this task, and in a measured
round it was the difference between a 6.5 and a 3 out of 10. After the artifact exists:

1. read `review-output` and do what it says, as a **separate sub-agent** (`delegate_task`),
   and give it the render: capture the artifact with the browser tool and look at the image, because
   a chain that is missing is invisible in source and obvious in the picture;
2. `checkpoint` the loop into `plan.review_loops.output` — a review that is not written is scored
   as a review that never ran;
3. fix what the review finds, then deliver.

## Checkpoint the checks, then leave

A check you ran and did not record is a check nobody can weigh. Write what you observed into the plan,
in this mission, before advancing:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="build-verify",
             payload={"plan": {"checks": [
                 {"id": "<what it proves>", "command": "<the exact command or action>",
                  "observed": "<the real output, quoted>", "pass": true}]}})

Rules for the list: one entry per decisive check; `observed` quotes the output, not your conclusion;
a check you could not run is `"pass": false` with the reason, never omitted. A criterion whose check is
not in this list is unverified, and the output reviewer will say so.

Then advance to the next page and keep going - writing the artifact was never the end of the task.

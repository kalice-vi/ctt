# Build: write the artifact

Read this when you are about to write. Read `build-verify` before you claim it works.

## Own exactly what you change

Edit only owned files. Keep the change reviewable. Do not modify runtime authority,
credentials or shipped catalog material during an ordinary task.

## Serve the whole request, not one label

The main model executes all requested outcomes, not merely the artifact implied by one
routing label. Independent outputs stay in its inventory until checked, and large lists can
be completed in batches.

A routing label is a hint about the shape of the work, never a reason to drop a deliverable
the user asked for.

## Check the plan before deepening

Check the core, frame and relationship contracts from the plan before going deeper into a
branch. A changed assumption, or a failed cross-part integration, needs a checkpoint and a
replan — not a cosmetic local patch.

## A Decision is advice

A Decision result is a recommendation, not an instruction to abandon a better-supported
approach. If you disagree, record the reason and continue safely within user/host authority
and side-effect limits.

Guidance does not make a rejected runtime gate usable. Report that separately instead of
claiming CTT selected a workflow.

## Build order

Aim for a first usable artifact or end-to-end slice, check its core behaviour, then polish or
expand within the recorded budget. Prefer a vetted reusable component to duplicate work, and
record its source and licence.

## When a tool fails

Diagnose, then try one bounded different route. Do not repeat an unchanged call and call the
failure a limitation.

## This is not the end of the task

The page after this one is `review-output`: review what you just produced before you deliver.
Ending the run here — artifact written, no output review — fails this task, and in a measured
round it was the difference between a 6.5 and a 3 out of 10. After the artifact exists:

1. read `review-output` and do what it says, as an independent sub-agent (`delegate_task`) **on this mission**,
   and give it the render: capture the artifact with the browser tool and look at the image, because
   a chain that is missing is invisible in source and obvious in the picture;
2. `checkpoint` the loop into `plan.review_loops.output` — a review that is not written is scored
   as a review that never ran;
3. fix what the review finds, then deliver.

# Build: write the artifact

Read this when you are about to write. Read `build-verify` before you claim it works.

## Own exactly what you change

Edit only owned files. Keep the change reviewable. Do not modify runtime authority,
credentials or shipped catalog material during an ordinary task.

The first write is the threshold this page exists for: before it, nothing has happened no
matter how much was read or planned. Reach it with a real file-writing tool — `write_file`, a
redirect, an editor — not with a command that states an intention. A run that reaches
`build-verify` without one write has not built anything, and no amount of verification prose
turns that into an artifact.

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

The artifact exists before this page is cleared. Clearing `build-write` is a claim that
something was written to disk, so write first and checkpoint the write second: a run that
walks every page without a file on disk has produced a record of reading, not a deliverable.
In a measured round one arm cleared this page nine seconds after opening it, called `pwd` six
times over the whole run, and never invoked a write tool - the walk looked complete while the
directory held only the brief.

Checkpoint the loop once, at the end of the build, not after each step. Every checkpoint is a
turn the main model does not get back; eighteen of them in a twenty-nine-call run leaves too
few turns to draw anything at depth, and depth is what the artifact is judged on.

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

## Write the artifact, then say what you wrote

The file existing is not a fact anyone can check until you name it. Record the write itself:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="build-write",
             payload={"plan": {"artifacts": [
                 {"path": "<absolute path>", "bytes": <size>, "serves": ["<criterion id>", ...],
                  "what_it_is": "<one line: what a reader opens this file for>"}]}})

Every requested output gets an entry - if the brief asked for two files and you wrote one, the list has
one entry and that gap is visible from here. `serves` is what stops an artifact from being graded
against nothing.

Then advance to `build-verify` and prove it works. Writing it was step eight of the job, not the end of
it.

## Where this page sits

Step eight of the walk. The next page is **`build-verify`** - the artifact you just recorded has to be
proven before anything else happens to it:

    ctt_workflow(action="next", page_id="build-write", source_tool_call_ids=["<the checkpoint call id>"])

## Where this page ends

The page after this one is **`build-verify`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

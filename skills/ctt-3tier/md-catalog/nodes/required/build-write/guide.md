# Build: write the artifact

Read this when you are about to write. Read `build-verify` before you claim it works.

## Write the file with the file tool, not with a shell

Use `write_file` for the artifact. A shell heredoc — `cat > artifact.svg <<'EOF'` — is the wrong
tool and fails in a way that looks like a content problem instead of a shell problem. Markup
carries quotes, and a heredoc nested inside a quoted shell argument terminates the wrong `'`,
producing `unexpected EOF while looking for matching '` with `exit_code: 2`.

That failure is worth recognising because it is easy to misread: the command returns, no file
exists, and the next turn writes the same thing again. In a measured round an arm lost its entire
artifact to exactly this — two identical heredoc attempts, both `exit_code: 2`, no file, and a
final answer that described a scene it never wrote.

If you must use a shell for a genuinely shell-shaped job, quote nothing that contains markup. For
writing a file, `write_file` needs no quoting and confirms `bytes_written` and `verified`.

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

## If the artifact is looked at, look at it before you hand it over

This applies to anything a person sees rather than queries: a page, a chart, a diagram, a scene, a
map, a slide, a poster, a rendered video frame. Source that is internally consistent can still be
wrong on screen, and the screen is what was asked for.

1. **Render it at the size it will be used.** Open the artifact in the browser tool and capture it,
   full frame, at the width the brief implies. Do not judge a 1200px scene from a 300px thumbnail
   and do not judge it from the source at all.
2. **Look at the image.** Call the vision tool on the capture and ask it what is actually in the
   picture: how many of each thing the brief named, whether they are where they should be, whether
   anything overlaps, collides, is clipped at an edge, or carries text that is broken. A missing
   element and a misplaced element look identical in source and obvious in the picture.
3. **Only then claim it works.** The render is the check. "It should be there" is not a check.

Three failure modes this catches that reading the source never will: an object that exists in the
document but renders outside the viewport; a label that overlaps the thing it names; and text that
is subtly corrupted, which reads fine as a string and wrong as pixels.

If the deliverable moves — an animation, a transition — capture at least the first, middle and last
frame. One frame proves a still, not an animation.

### When the scene has a ground plane

A map, a room, a board, a field, a landscape: anything where things sit on a surface and recede.
Decide the projection **once, before the first shape**, and hold it for every element:

- **Pick one.** Straight-down plan, a fixed isometric, or a flat elevation. Name it in the plan.
- **Buildings take the projection; they do not each pick their own.** Two huts seen from above
  beside one hut seen from the side is the single most common way a drawn scene reads as broken,
  and it is invisible in a coordinate list because every element is individually correct.
- **A path goes somewhere.** It starts at a door, a gate, a quay or an edge, and it ends at a real
  threshold. Lines that stop in open ground, or that cross a wall instead of meeting its opening,
  read as decorative noise rather than as a route.
- **Depth order is the projection's job, not the sort order's.** In a fixed projection, what is
  lower on the canvas is nearer; size and shadow follow the same rule. If the near thing overlaps
  the far thing and the sizes disagree, the eye rejects it before the mind names why.

If you cannot draw the projection consistently, draw fewer elements in one projection rather than
more in two.

## This is not the end of the task

The page after this one is `review-output`: review what you just produced before you deliver.
Ending the run here — artifact written, no output review — fails this task, and in a measured
round it was the difference between a 6.5 and a 3 out of 10. After the artifact exists:

1. read `review-output` and do what it says, with an independent sub-agent (`delegate_task`) handed the artifact and criteria as text,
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

## Where this page ends

The page after this one is **`build-verify`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

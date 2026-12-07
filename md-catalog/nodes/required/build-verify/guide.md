# Build: prove the artifact works before claiming it

## Leave evidence, not impressions

Leave observable evidence of the write and of the check. Mark an outcome unverified until its
essential checks run — an unrun check is not a passing check.

Evidence means the artifact's own bytes or output, read back from disk. A command whose only
effect is to print a sentence about the artifact is not evidence: `python3 -c "print('x.svg
not found')"` produces a clean exit code and no information about x.svg. Measured cost of
reading that as evidence is high — one arm spent 25 of its 34 tool calls printing statements
about an artifact it never wrote, and finished with zero files. If your last several calls
only said something about the work, stop calling tools that say it and write the file.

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


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="build-verify",
             payload={"plan": {"checks": ...}})
    ctt_workflow(action="next", page_id="build-verify", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## This is not the end of the task

The page after this one is `review-output`: review what you just produced before you deliver.
Ending the run here — artifact written, no output review — fails this task, and in a measured
round it was the difference between a 6.5 and a 3 out of 10. After the artifact exists:

1. read `review-output` and do what it says, as an independent sub-agent **on this mission** (`delegate_task`),
   and give it the render: capture the artifact with the browser tool and look at the image, because
   a chain that is missing is invisible in source and obvious in the picture;
2. `checkpoint` the loop into `plan.review_loops.output` — a review that is not written is scored
   as a review that never ran;
3. fix what the review finds, then deliver.

## Check the real thing, not a proxy

Run the decisive command against the **actual** artifact and the criterion the user stated - not just
its parseability. Syntax and structure do not establish taste, usability or correctness for a person.

- **Cover the whole request.** Map every requested outcome, including independent ones, to observed
  evidence. A single routing label cannot certify that a whole goal is complete. For a long list, batch
  the checks and reconcile the count and the identities before reporting completion.
- **Try to break your own pass.** Challenge it with a counterexample or an independent review when an
  important failure could hide behind a proxy. For a consequential side effect, confirm the target
  independently of any score.
- **Technical validity, workflow completion and perceived quality are three different claims.** Say
  which one your evidence supports.

## When a decisive check is unavailable

This is the honest exit, not a failure, and it is never a pass.

1. Try **one distinct permitted route** first. Repeating the same unavailable check is not a second
   attempt.
2. If it still cannot be run, mark that criterion **unverified** - blocking when the criterion is
   essential, non-blocking when it is polish.
3. Say which check was missing and what would unblock it. An unverified criterion is never reported as
   passed.

## Checkpoint the checks, then leave

A check you ran and did not record is a check nobody can weigh. Write what you observed into the plan,
in this mission, before advancing:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="build-verify",
             payload={"plan": {"checks": [
                 {"id": "<the criterion id it serves>", "command": "<the exact command or action>",
                  "observed": "<the real output, quoted>", "pass": true},
                 {"id": "visual-contact", "command": "open at default size, compare to the criterion",
                  "observed": "<what you saw, or why you could not look>", "pass": false,
                  "unverified": "<the route you tried, and what would unblock it>"}]}})

One entry per decisive check; `observed` quotes the output, not your conclusion; a check you could not
run is `"pass": false` with `unverified` filled in, never omitted. A criterion with no entry here is
unverified, and the output reviewer will say so.

Then advance to `review-output`, the page this workflow puts next - writing the artifact was never
the end of the task. (Where a workflow lists `review-process` before it, that page comes first; the
table in the workflow you are walking is the order, and no workflow ends without `review-output`.)

## Where this page ends

The page after this one is **`review-output`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

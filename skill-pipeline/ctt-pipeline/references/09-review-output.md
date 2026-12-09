# Output review: inspect the artifact against fixed criteria

Read this after the artifact exists and its build checks are complete. Review the artifact itself, not the build log or the author's confidence. Use a reviewer independent of the builder where available; it cannot read mission state, so give it the artifact and criteria as text.

Spawn that reviewer with `delegate_task` and tell it in the goal that it is a **reader, not the
mission owner**: it must not call `ctt_workflow`/`ctt_task`, and it must not advance the mission or
write a grade into the plan. It **must** return a verdict for every criterion, as JSON, in its reply.
Those are different things and the wording matters: a brief saying "must not grade" has been answered
with *"I can't mark Tier 1 done-review: the original task explicitly prohibits grading an artifact"*,
which is a reader obeying the sentence it was given. A child inheriting this plugin otherwise answers
with workflow status instead of a review. You - the mission owner - stamp `done-review` yourself from
its findings; the reviewer never writes the grade.

Name the two files it is allowed to touch: the artifact path and the render you produced. Tell it
that those two — with the criteria and brief pasted in the goal — are the whole of its input: it
may call `read_file` on the artifact and `vision_analyze` on the render, and nothing else. No
`tool_search`, no `tool_describe`, no `terminal`, no listing a directory, and no looking for the
plugin's tools.

**A grade is text, and needs no interface.** A delegated reader has no CTT tool, and is not supposed
to: it writes its verdicts in its own reply. Say this in the goal in those words, because a reviewer
told only "you must not grade" has answered *"no output-reviewer interface available to issue reviewer
grades"* and abstained - three times, on three topics, while the artifact and criteria were in front of
it. The distinction to state is: you do not write the grade into the plan; you do return a verdict per
criterion, as JSON, in your final message.

Paste this into the reviewer's goal, filled in, and nothing else is needed from you:

```
You are a reader, not the mission owner. You have no CTT tools and need none. Do not call any tool
except read_file on <artifact path> and vision_analyze on the attached render.

Return only this JSON, with one entry per criterion below:
{"grades":[{"id":"<criterion id>","verdict":"met|failed|unverified",
            "evidence":"what you saw, and where on the artifact"}],
 "notes":"anything that does not fit a criterion"}

Criteria (verbatim): <paste the criteria as text>

Brief (verbatim): <paste the request>
```

Measured, and it is the difference between a review and a stall. An output reviewer spent 285
seconds in `tool_search` and 7 seconds in `vision_analyze`; another spent 134 seconds searching and
91 looking. Across two rounds the delegated reviewers took 61% and 75% of the arm's entire wall
clock, which is what drove the arms into the 1800-second ceiling while the artifact work itself was
minutes. The reviewer was not slow at reviewing — it was searching for a way in.

If the render does not exist, say so in the goal and require
`"refusal": {"missing_input": "a rendered image of <artifact>"}` rather than a verdict: a visual
criterion cannot be judged from markup, and a reviewer that improvises one is guessing.

**Give it the picture, not the path to the picture.** Attach the render to the `delegate_task` call
itself (`images=[<png>]`), because a path written into the goal is a string, not an image. Measured
both ways: a reviewer handed the path and told the file existed returned `unverified` on every
visual criterion - "its vision tool could not access the provided image/path" - and the run then
correctly refused to call the work done; ten reviewers given a goal that only described four PNGs
answered "the rendered image is not available here" eight times, and one of the ten invented
specific defects for images it had never seen, which is the worse failure. A reviewer handed the
actual PNG returned verdicts in 45 seconds and caught three real defects the author's own notes had
called verified.

## Inspect and gather evidence

Open or run the exact artifact and record the path/handle plus the inspection tool call as observed evidence. For visual work, inspect a captured render at its real display size; reading source alone cannot establish what is visible. For other work, inspect the actual file, running behavior, or command output. Each verdict must cite observed evidence and a location: frame/region, file and line, row, or measured value. If the artifact or check could not be opened/run, mark the affected criterion `unverified`, give the reason and the condition needed to verify it. Never convert unverified to pass.

Give the reviewer the original request verbatim, the complete three-tier criteria and relations as currently recorded, relevant prior findings and repair history, plus the artifact and strongest direct evidence. Do not substitute a description for the artifact.

## Verdicts by criterion

For every agreed criterion, record one verdict (`met`, `failed`, or `unverified`) and the observed location and result. Test the relation, not merely the presence of its components: if a person must sit on a seat, inspect the contact; two nearby objects do not satisfy the relation. For each relation in the plan, say where its contract was observed. Tier 3 is informational and never grounds a failure.

Criteria are immutable once agreed: do not weaken, merge, edit, or delete them to make the work pass. A new Tier 1/2 criterion may be added only with a label: `apply_now` if it is derivable from the original request, or `next_run` if it arose from inspecting this artifact and must not fail this run.

## Record the loop

Update each criterion's status and append a finding with its loop, reviewer, verdict, location (`where`), and note. Record the overall loop in `plan.review_loops.output`:

```json
{
  "planned": 2,
  "ran": 1,
  "why_stopped": "<why planned and actual loops differ or why review converged>",
  "loops": [
    {
      "n": 1,
      "reviewer": "<reviewer>",
      "independent": true,
      "verdict": "FAIL",
      "artifact": "<exact opened path/handle and inspection call>",
      "findings": [
        {"id": "<criterion id>", "verdict": "failed",
         "where": "<observed location>", "note": "<evidence>"}
      ],
      "repaired": [],
      "rebutted": []
    }
  ]
}
```

Never drop a finding; repair it or record an evidence-based rebuttal. A recorded `PASS` needs observations for every criterion; absent evidence is not a pass.

## Stop or repair

If any Tier 1 criterion fails or is unverified, the review verdict is not `PASS`: repair what can be repaired and run another review loop, or report the unresolved limitation honestly. Do not deliver a failed artifact as passed. Keep a revision only when findings strictly decrease; otherwise restore the previous snapshot. Stop iterating when all Tier 1 criteria are met and the Tier 2 score no longer improves; explain the stop reason. Do not continue indefinitely for new `next_run` criteria.

## Stamp the grade — this is what closes the goal

`done-review` is the checkpoint the task goal reads, and **you - the mission owner - write it**. Not
the delegated reviewer: it returns verdicts as text in its reply, and you copy them here with the
evidence they cited. An earlier wording of this heading called it "this page's reviewer", which a
reader reasonably took to mean the sub-agent, and one arm then tried to have the reviewer call the
tool. The reviewer's boundary is that it reads and answers; writing into the plan is yours.

Record the loop above, then stamp it with one call:

```
ctt_workflow(action="grade", reviewer="<which model or agent reviewed>",
             criteria=[{"criterion_id": "c1", "verdict": "done-review",
                        "source_tool_call_id": "<observation id the verdict rests on>",
                        "evidence": "<what it saw, and where>"},
                       {"criterion_id": "c2", "verdict": "unverified",
                        "evidence": "<why it could not be shown>"}])
```

Four rules the call enforces, and the reason each one exists:

- **A named reviewer.** An unattributed grade is refused. Your own build checks are not a grade — they record what you ran, not what an independent reader concluded. A run certifying its own artifact is the failure this split exists to remove.
- **Only agreed criteria.** A grade against an id the plan does not hold is refused. A criterion is added *before* the artifact exists; one invented while looking at it is `next_run`, and grading it towards this run would count progress that did not happen.
- **`done-review`, `failed`, or `unverified` only.** Nothing else is a state. `failed` and `unverified` are real, they stay visible in the goal, and neither can be written down as met.
- **Newest grade wins outright.** A later review replaces the earlier one rather than merging, so a criterion graded `failed` cannot stay counted after it is graded again.

Then read the goal back — `ctt_workflow(action="page")` returns it:

- `goal.tier1_met / goal.tier1` and `goal.tier1_open` — what still stands between you and a met goal.
- `goal.goal_met` — every page opened **and** every Tier 1 criterion `done-review`.
- `goal.trigger` — whether you may stop. On a met goal it says tier 1 is complete and invites tiers 2 and 3; on an unmet one it sends you back through the unread pages.

Tier 2 never blocks the goal, and Tier 3 never does either: an unapproved Tier 3 item is not owed, and a Tier 2 criterion the artifact cannot honestly carry is graded `unverified` rather than deleted or claimed.

## Where this page sits

The artifact has been checked against all three tiers by someone who did not build it. Any
serious or structural error found here must go back to build, not into the delivery notes.

Next: **delivery**. Call `ctt_workflow(action="next")` and the delivery guide arrives with
the response.

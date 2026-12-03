# Design: plan the work before writing it

## Fixed order, and it is not optional

select the workflow -> read that workflow's own guidance -> research -> write the plan
(Tier 1 and Tier 2, each with a pass condition) -> input review -> user decision on Tier 3
-> build.

Writing the artifact before reading the guidance wastes the guidance. A run that wrote its
file at tool call 3 and loaded the node guide at call 4 could not have been helped by
anything in that guide.

## Mandatory: an empty criteria list fails this task

These are requirements, not advice:

- You **must** write `plan.criteria` with at least one Tier 1 and one Tier 2 criterion **before any
  artifact exists**. `criteria_count: 0` is not a small plan - it is a failed step, and the task is
  scored as failed at review however good the artifact turns out.
- Every criterion **must** carry all six fields of the canonical schema below. A criterion missing
  `observable`, `evidence` or `relation_and_falsifier` cannot be judged and does not count.
- If the answer to the write reports `criteria_count` below 2, or `by_tier` missing a tier, that is an
  error in your own payload: fix it and write again. Do **not** advance, and do **not** start building.
- If a tool refuses or errors while you write the plan, **find the cause and report it**. Do not stop
  early, do not skip the step, and do not leave the plan empty - a silent skip is a failed task.

### Record it with this call, before you advance

**The only schema.** Six fields, none omitted, no synonyms:

| field | holds | example (`offline`) |
|---|---|---|
| `id` | stable slug, cited by every review | `offline` |
| `tier` | 1 = promise to the user, 2 = quality bar | `1` |
| `statement` | one outcome, no comparatives, no "and" | `the page renders with no network access` |
| `observable` | where to look, and what a wrong artifact shows there | `open the file with the network disabled: every shape is drawn, no blank region, no console fetch error` |
| `relation_and_falsifier` | the parts and how they must meet, or the wrong artifact this rejects | `inline SVG only - a script src, a remote font or a remote image href fails it` |
| `evidence` | what a second party opens to check it | `index.html and the console output of the offline load` |

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="plan-frame",
             payload={"plan": {
      "frame": ["the page", "the notes"],
      "core": "one offline page that shows the thing moving, and notes that say how",
      "criteria": [
        {"id": "offline", "tier": 1,
         "statement": "the page renders with no network access",
         "observable": "open it with the network disabled: every shape is drawn, no blank region, no console fetch error",
         "relation_and_falsifier": "inline SVG only - a script src, a remote font or a remote image href fails it",
         "evidence": "index.html and the console output of the offline load"},
        {"id": "recognizable", "tier": 1,
         "statement": "the subject and what it rides are both identifiable, and the rider touches it",
         "observable": "look at the rendered page: the subject's bill, body and legs are distinct; the vehicle has two wheels, a frame and handlebars; body on saddle, feet on pedals, wing on handlebars",
         "relation_and_falsifier": "the contacts must exist - a rider floating above the saddle, or a drivetrain with no chain from crank to rear hub, fails this",
         "evidence": "the rendered page at default size"},
        {"id": "notes-accuracy", "tier": 2,
         "statement": "the notes describe what was actually built",
         "observable": "compare each note line against the artifact",
         "relation_and_falsifier": "a claim the file does not support fails this",
         "evidence": "NOTES.md, line by line against index.html"}],
      "relations": [{"from": "the page", "to": "the notes", "type": "handoff",
                     "check": "every behaviour the notes describe exists in the page"}]
    }})

Then read the answer: `criteria_count` must be at least 2 and `by_tier` must show both tiers. If not,
the write did not land - fix the payload, write again, and only then advance.

## Write the criteria so they can fail

A criterion no wrong artifact can violate is not a criterion. Write each one so that a person who
cannot see the artifact can decide pass or fail from `observable` alone, and knows exactly what to open
from `evidence`.

What that rules out, and the failure each rule prevents:

- **Adjectives cannot fail.** "identifiable", "smooth", "clean" - name the visible features instead.
  *Prevents a threshold nobody can measure.*
- **"on/over", "near", "around" are not contacts.** Say which part touches which. *Prevents a rider
  hovering above the saddle from passing.*
- **One outcome per criterion.** "and" joins two criteria - write two. *Prevents a pass on the easy half.*
- **No implementation.** The criterion says what is observable, never how to build it. *Prevents a plan
  that grades its own technique.*
- **Concrete values, not comparatives.** "loops in under 2 s at 60 fps" beats "loops cleanly". *Prevents
  a threshold that cannot be checked.*
- **Anything that happens over time gets a when/then.** *When <trigger>, <subject> shall <response>.*
  *Prevents motion, order and looping from being asserted instead of observed.*
- **Every criterion carries evidence** - something a second party could open. A criterion with no
  evidence is a wish, and a review of it is an opinion.
- **Each criterion must be killable**: name the wrong artifact it rejects. If you cannot, delete it or
  rewrite it until you can.

## Anything that acts on something else is a relation

Parts are not enough. A picture with a rider, a bicycle and a road can still be wrong because the parts
do not meet. For every "X does something to Y" in the goal, write one criterion about the **relation**,
not about each part:

| relation | what must hold | fails when |
|---|---|---|
| contact / attachment | the named points touch | a rider floats above the saddle; a wheel is offset from its fork |
| containment | the inner thing stays inside the outer | something spills outside its frame |
| sequence | step N happens after N-1, once | a loop restarts mid-cycle, or plays backwards |
| continuity | no jump between the end and the start | the loop seams: position or colour snaps |
| alignment | things that must line up do | a crank does not meet its pedal, a label points at nothing |

Each row you use becomes its own criterion, with `observable` naming both parts and the place they meet.

## The plan is the checkpoint

The plan is not prose in your reply - it is state, and it is what the reviewer reads. The answer to the
write carries `criteria_count`, `by_tier`, `criteria_ids` and `relations`: read those fields, not your
own memory of what you typed. A plan that exists only in the reply does not exist.

## First slice, then polish

Plan the first usable artifact or smallest end-to-end slice, check it against the core user
outcome, and only then polish or expand. Design an opposing case that might disprove
success, a bounded repair budget, and a stopping rule; revise the affected higher layer for
structural failures.

For substantial or subjective work, name a decisive user-visible criterion, a materially
different alternative only where there is a real tradeoff, and a falsifier: what observation
would make the choice wrong. Do not force alternatives into a clear one-step task.

## Input review, before any artifact exists

Spawn one reviewer over the plan alone, not over the artifact:

- **Inputs:** the user's brief verbatim and the plan. Nothing else — not your notes, not
  your reasoning, not the artifact.
- **Ask for:** missing criteria, redundant criteria, criteria that cannot be measured, and
  plan steps that cannot produce the outcome they claim.
- **Loop rule:** the only legitimate answer to a failed criterion is a better criterion or a
  better plan. Keep looping while each pass strictly reduces the findings; a pass that
  changes nothing ends it.
- If no subagent is available, say so in your first progress line and mark the review
  self-assessed. Silence is the only answer not allowed.

Do not start building until this review passes. It is a checkpoint on the plan, not a stop on
the task: you keep working — you fix the plan — you simply do not spend the build budget
against criteria you already know are weak.

## Where this page sits

This page is step four of seven. The next page is **`review-input`** — not the build, and not the
artifact.

Do both, in this order: record the plan, then advance.

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="plan-frame",
             payload={"plan": {"criteria": [...], "relations": [...]}})
    ctt_workflow(action="next", page_id="design-plan", source_tool_call_ids=["<checkpoint call id>"])

Then read `review-input` and run the criteria review it asks for. The remaining pages carry the
criteria review, the build with its checks, and the artifact review. Writing the artifact before
reaching them is allowed and is scored as an incomplete task, not as a blocked one — a file with no
criteria, no input review and no output review is not the task that was asked for.

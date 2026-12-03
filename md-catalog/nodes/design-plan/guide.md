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
  artifact exists**. `criteria_count: 0` is not a small plan — it is a failed step, and the task is
  scored as failed at review however good the artifact turns out.
- Every criterion **must** carry all six fields in the canonical schema below. A criterion missing
  `observable`, `evidence` or `relation_and_falsifier` cannot be judged, and does not count.
- If the checkpoint answer reports `criteria_count: 0`, or a criterion missing a part, that is an
  error in your own write: read the answer, fix the payload, write it again. Do **not** advance and
  do **not** start building on top of it.
- If a tool refuses or errors while you are writing the plan, **find the cause and report it**. Do
  not stop early, do not skip the step, and do not leave the plan empty — a silent skip is a failed
  task, never a shortcut.

### Record it with this call, before you advance

This is the only schema. Every criterion carries these six fields - no others, and none omitted:

| field | holds | example (`offline`) |
|---|---|---|
| `id` | stable slug, cited by reviews | `offline` |
| `tier` | 1 = promise to the user, 2 = quality bar | `1` |
| `statement` | one outcome, no comparatives, no "and" | `the page renders with no network access` |
| `observable` | where to look, and what a wrong artifact shows there | `open the file with the network disabled: every shape is drawn, no blank region, no console fetch error` |
| `relation_and_falsifier` | the parts and how they must meet, or the wrong artifact this rejects | `inline SVG only: a `<script src>`, a remote font or an `<img href>` fails it` |
| `evidence` | what a second party opens to check it | `index.html + the browser console output from the offline load` |

Write every criterion, including the Tier 2 ones, in exactly this shape. Then record them:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="plan-criteria",
             payload={"plan": {"criteria": [
                 {"id": "offline", "tier": 1,
                  "statement": "the page renders with no network access",
                  "observable": "open the file with the network disabled: every shape is drawn, no blank region, no console fetch error",
                  "relation_and_falsifier": "inline SVG only: a script src, a remote font or a remote image href fails it",
                  "evidence": "index.html and the console output of the offline load"},
                 {"id": "notes-accuracy", "tier": 2,
                  "statement": "the notes describe what was actually built",
                  "observable": "compare each note line against the artifact",
                  "relation_and_falsifier": "a note claiming a feature the file does not contain fails it",
                  "evidence": "NOTES.md, line by line against index.html"}]}})

Then read the answer. If `criteria_count` is below 2, or `by_tier` is missing either tier, the write
did not land - fix the payload and write it again. Do not advance on an empty or partial plan, and do
not write the artifact first.

## Write the criteria so they can fail

The plan is not done until every criterion can be shown false by an observation. Three tiers, and
they are not interchangeable:

- **Tier 1 — core logic.** The requirements without which the task is not the task: what it must
  do, for whom, end to end, without breaking on the ordinary path. Mandatory. One unmet Tier 1
  criterion is a failed task, whatever else succeeded.
- **Tier 2 — quality.** Not required for the task to work, required for it to be worth using.
  Research the domain and add the criteria that separate competent from good. This tier is scored
  by deduction: the artifact starts full and loses points per miss, so the goal is the fewest
  deductions, not a longer list.
- **Tier 3 — extensions.** Additions that are nice to have and cost something. Encouraged, never
  assumed, never used to fail the work.

Each criterion is one line with five parts, in the plan's `criteria` list:

    { id, tier, statement, observe, threshold, status }

`observe` is the check, not the intention: which frame, which file, which command, which row.
`threshold` is what separates met from unmet, in the same units as the observation. A criterion
whose `threshold` you cannot write is not yet a criterion — rewrite it until you can, or drop it.

## Anything that acts on something else is a relation

When the requirement says one part sits on, connects to, points at, contains, controls, feeds,
equals or precedes another part, that is a typed edge, not two separate items:

    A -> B: handoff / dependency / constraint / feedback; contract; integration check

Name both endpoints in `frame`, and give the edge a check that fails visibly when the contact is
missing. A build can contain every required object and still be wrong, because the objects do not
actually meet. Item counts do not catch that; edges do.

## The plan is the checkpoint

The plan is not a message you send once. It lives in the task's state, it survives compaction, and
it is the thing every later page and every reviewer sub-agent actually reads. So the plan is where
results go, and prose in the conversation is where they evaporate.

- Write each page's outcome back into the plan instead of only saying it. A review that exists
  only as a paragraph did not happen, as far as the next loop is concerned.
- The runtime owns `revision` and `history` and maintains them itself; do not try to set them.
  Everything else in the plan is yours: `criteria`, `relations`, `reviews`, `review_loops`.
- Because the runtime keeps the revision trail, one plan update is a real checkpoint. That is the
  cheapest durable state you have — use it instead of re-deriving what you already concluded.

## Write it with the call, not with a description of the call

    ctt_task(action="checkpoint", payload={
      "frame": ["the page", "the notes"],
      "core": "one offline page that shows the thing moving, and notes that say how",
      "criteria": [
        {"id": "c1", "tier": 1, "statement": "the page shows the thing moving",
         "observe": "file://index.html rendered; the element is present over time",
         "threshold": "the motion is visible at the default size", "status": "open"},
        {"id": "c2", "tier": 2, "statement": "the notes match what the page does",
         "observe": "each claim in the notes checked against the page",
         "threshold": "no claim in the notes is unsupported", "status": "open"}
      ],
      "relations": [{"from": "the page", "to": "the notes", "type": "handoff",
                     "contract": "the notes describe this page and no other",
                     "check": "the notes name the file and its parts"}],
      "next_action": "input review over these criteria"
    })

`from` and `to` must be entries of `frame`; an edge that is not gets dropped and named under
`ignored_top_level.relations` - the criteria beside it still land. The answer carries a `plan`
summary - `criteria_count`, `criteria_ids`, `by_tier`, `relations`, `review_loops`. If
`criteria_count` is 0 the plan did not land; write it again before advancing. A page's outcome
that exists only in your reply did not happen: the reviewers read the plan.

## Plan top-down

Plan one core outcome plus separate criteria and unknowns; then a whole-result frame covering
all requested outcomes; then only consequential typed relationships between parts
(`A -> B: handoff / dependency / constraint / feedback; contract; integration check`).

A single routing label is a starting hint, never a reason to discard independent
deliverables. A step list alone is not a frame.

- Checkpoint `core` and `frame` together and read the state back before the first artifact.
- Independent parts need no invented arrow. Preserve dependency and order where specified.
- For many outcomes, group a durable checklist into batches and reconcile the inventory
  before declaring the whole task done.
- Detail the next branch's input, output, risks and exit check — not distant speculative
  leaves. Probe a frame-invalidating uncertainty early.
- Prefer a proven shared node, tool or artifact after checking suitability.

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

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done that, advance:

`ctt_workflow(action="next", page_id=<this page>, source_tool_call_ids=[...])`

and read the page it names. Do not start the artifact from this page alone: the pages after
it carry the plan, the three tiers of criteria and the two review loops, and stopping here
leaves all of that unwritten.

### A Tier 1 threshold must be falsifiable by looking, and must name the contacts

A threshold no wrong artifact can fail is not a threshold. Two measured rules:

**1. No adjectives as thresholds.** "Identifiable", "recognisable", "looks good", "works well" cannot be
observed, so they cannot fail. State the observable instead: what must be present, and what its
absence proves.

**2. Where parts must touch, name the contacts.** A subject that sits, stands, holds or rides has
contacts, and each one is a separate threshold because each can be missing on its own:

    feet -> pedals          body -> saddle          wing/hand -> handlebars
    crankset -> chain -> rear hub                   wheels -> axles

**The measured failure.** A run wrote, as its Tier 1 threshold for recognition:

> Pelican shows bill, body, legs; bicycle has two wheels, frame, handlebars; rider is visibly
> **on/over** the bicycle.

"That rider is on **or over** the bicycle" admits a pelican floating a hand's width above the saddle,
which is what was delivered: no pedals, no saddle, no chain, no contact anywhere. Its reviewer looked
at the render and answered that the subjects were *recognisable* - a correct answer to that
threshold. The plan, not the review, was the defect: nothing in the criteria could be false.

**The test to apply before you write the plan:** hand the threshold to someone who cannot see the
artifact. They must be able to say, from your words alone, **what they will look at and what they
will see if it is wrong**. If they cannot fail it by looking, rewrite it - and if the subject has
contacts, the contacts are the threshold.

### Relations, not only parts

A plan that lists the parts it expects has not yet described the artifact. Parts can all be present
and the artifact still be wrong, because what makes parts into an artifact is **how they relate**.
A missing part is usually obvious; a broken relation is not. So every relation the task depends on is
its own Tier 1 criterion, and it is the one that catches the failure.

Write a relation as **two things plus the relation**, then the place at which it is visible:

| relation kind | what the threshold names | what its absence looks like |
|---|---|---|
| contact / attachment | A touches or is fixed to B, at a named place | a gap where the two should meet |
| containment / inclusion | A lies inside, on or under B, overlap visible | A beside B, or B empty |
| sequence / order | A completes before B begins, in one run | B finished before A started |
| continuity / loop | the cycle returns to the state it began in | drift that grows each cycle |
| alignment / coincidence | A's axis, edge or level matches B's | visible offset or tilt |
| conservation | what enters equals what leaves (count, sum, mass, bytes) | an unexplained difference |

For **each** relation, also write its **falsifier**: what is visible when the relation is broken.
A threshold that cannot describe the broken version cannot fail, and a criterion that cannot fail
is not a criterion.

Measured example, kept because it is compact: a plan wrote *"the rider is on or over the vehicle"*.
"Or over" admits no contact at all, and the artifact delivered a rider floating above the seat with
no feet on the pedals and no drive connecting the crank to the wheel - a correct pass for that
threshold. Written as relations it could not have passed: *body in contact with the seat, feet with
the pedals, hands with the bars; crank connected to the rear hub by a visible drive*. Nothing in that
sentence is specific to the example; any task with parts that must meet has the same shape.

### Three rehearsals before you record the plan

1. **Coverage.** List every requirement the brief makes mandatory. Each one maps to at least one
   criterion id. A requirement with no criterion is an unplanned gap - write the criterion or say
   plainly in the plan that it is out of scope and why.
2. **Wrong artifacts.** Describe three plausible wrong artifacts that a careless run would produce.
   For each, name the criterion that rejects it. If any of the three passes, the plan is not ready.
3. **Relations.** For each pair of parts that must meet, be inside one another, follow one another,
   loop, align or balance, confirm a criterion names **both** parts **and** the relation - not just
   both parts.

### The anatomy of a criterion, borrowed from requirements practice

Standards for individual requirements exist because prose hides unfalsifiable promises. The useful
part of ISO/IEC/IEEE 29148 for a plan is its checklist for one requirement: it must be **necessary**
(would something real break without it), **unambiguous** (one reading), **complete** (no open terms),
**singular** (one outcome, not two joined by "and"), **feasible** (checkable with what the run has),
**verifiable** (a check exists that can fail), **correct** (it describes the artifact, not the
process) and **conforming** (it uses the brief's vocabulary). Acceptance-criteria practice adds the
decisive test: **someone who did not write the criterion can decide pass or fail without asking its
author.** If they cannot, the words - not the artifact - are the defect.

Write every Tier 1 and Tier 2 criterion with these seven fields, and no others:

Rules that follow from those fields, each with the failure it prevents:

- **One outcome per criterion.** "and" joins two criteria; write two. *Prevents a pass on the easy half.*
- **No implementation.** The criterion says what is observable, never how to build it. *Prevents a plan that grades its own technique.*
- **Concrete values, not comparatives.** "loops cleanly in under 2 s at 60 fps" beats "smooth". *Prevents a threshold nobody can measure.*
- **`given_when_then` for anything that happens over time**, in the EARS shape: *When <trigger>, <subject> shall <response>*. *Prevents motion, order and looping from being asserted instead of observed.*
- **Every criterion carries evidence** - the artifact of proof a second party could open. A criterion with no evidence field is a wish, and a review of it is an opinion.
- **Each criterion must be killable**: name the wrong artifact it rejects. If you cannot name one, delete the criterion or rewrite it until you can.

## Phases are pages, not missions

A goal with several phases - research, then a plan, then a build, then a review, then a delivery - is
still **one mission**. The phases are pages of one workflow, walked in order, on one mission, so the
criteria written on `design-plan` are the criteria the review on `review-output` grades.

Do not split a phase into a new mission to keep a page short or to get a fresh context. A fresh context
is what `delegate_task` is for, and a delegated reviewer still records back onto this mission. Splitting
the goal splits the evidence; that is the failure this rule exists to prevent.

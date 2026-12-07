# Authority: who decides, and what a gate can and cannot do

Read this once at the start of any substantial task.

## First action: write the brief

Write the brief before you open any other page, in every workflow, however small the request.
This is the step that turns one line from the user into requirements someone else could check.

Write it into the mission folder as `brief.md`. Use your `write_file` tool for this — the
mission brief is an ordinary file write, not a shell task, and a shell heredoc or `python -c`
is unnecessary and may be refused as dangerous script execution:

- **Deliverables** - every output the request names or needs, one line each, with the form it
  takes: file, count, format. "A landing page" is not a requirement; "one self-contained
  `index.html`, opened from the file system, no build step" is.
- **Constraints** - what the request fixes: stack, language, size, deadline, what must not be
  touched, what must keep working when you are done.
- **Assumptions** - every requirement you had to infer, marked as an inference. A guessed
  requirement written down is one the user can correct; the same guess kept in your head is
  one nobody can see.
- **Done means** - the Tier 1 sentence plus how you will check it, so the output review has
  something fixed to grade against.

Read it back once before you move on. If the request really is one output with no ambiguity,
three lines is a complete brief. Short is correct; missing is not.

## Decide the shared convention before the first shape

If the artifact has parts that must agree on a spatial or structural convention, name that
convention in the brief, before you draw or write the first element. This is the one design
decision that cannot be recovered later: each element you add without it is drawn against
whatever felt local at that moment, and the result reads as inconsistent no matter how good the
individual pieces are.

Name it concretely: `straight-down plan`, `fixed isometric at 30 degrees`, `flat front elevation`,
or for a non-visual artifact the equivalent — one schema, one naming pattern, one unit system.

Then hold it. Every element takes the convention the brief names and no element picks its own.
The specific failure to avoid is mixing a top-down ground with front-facing objects: the ground
says you are looking down, the buildings say you are standing in front of them, and the eye
cannot resolve which. This is measurable — a mimic arm that held one projection scored 8/10 for
perspective consistency on all three scenes, while runs that mixed the two scored 1-3/10 and were
graded "programmer art" despite being more detailed.

For a visual artifact, also decide at the same moment which direction is "away" and make every
path, road or connector end where it meets something, rather than stopping in open space.

You do not need a page for this. You need one sentence in the brief and the discipline to reread
it before each new element. The build page states the same rule in more detail; reading it later
is normal, and this paragraph is what keeps the first draft from needing that page retroactively.

## The three tiers

Every non-trivial plan is built in three tiers, and each one has a pass condition:

- **Tier 1 — the core outcome.** One sentence: what must be true for the user to call this
  done. Not a list of deliverables; the outcome they want to see.
- **Tier 2 — the criteria that test it.** Observable, measurable, each with a pass
  condition. "Recognisable" is not a criterion until you say what would make it false.
- **Tier 3 — the additions that cost something.** Extra polish, extra scope, extra
  variants. These go to the user with their cost, never assumed.

Tier 1 and Tier 2 are yours to decide and build. Tier 3 needs approval, and if no approval
arrives by the deadline you set, proceed without it and record that it lapsed. The task
never stalls waiting for an answer.

## What this run is scored on

The artifact is not the deliverable on its own. A run is scored on three things that have to
exist **in the plan** when you finish, and each has exactly one call:

| what | call |
|---|---|
| `plan.criteria` — at least one Tier 1 and one Tier 2; write them as soon as you can name them, which is often after the first artifact draft tells you what the work actually is | `ctt_task(action="checkpoint", mission_id="<id>", event_key="plan-criteria", payload={"plan": {"criteria": [...]}})` |
| `review_loops.input` — reviewed by an independent sub-agent (`delegate_task`) that was given the plan as **text**, since it cannot read mission state | `ctt_task(action="checkpoint", ..., event_key="review-loops", payload={"plan": {"review_loops": {"input": {...}}}})` |
| `review_loops.output` — reviewed by an independent sub-agent that was given the **artifact and criteria as text** and looked at the artifact itself | same call, key `"review_loops": {"output": {...}}` |

### The two reviews scale to the task; the criteria never do

`plan.criteria` is owed on **every** run, however small. Writing two honest criteria costs one call
and is what stops a run from grading itself against a feeling.

The two review loops are **not** owed on every run. They exist to catch a wrong artifact before a
user sees it, and they earn their cost when the work is large, independent, or hard to reverse.
Match them to the stakes:

- **Both loops** — the deliverable is an artifact someone will act on, the work is multi-file, or a
  mistake is expensive to undo. This is the default for building anything.
- **Output review only** — a single artifact whose criteria you can check yourself, where a second
  reader still catches what you cannot see. Common for one document or one render.
- **Neither** — a question to answer, a lookup, a one-line fix, a calculation you can verify
  directly. Say in the plan that you are skipping them and why; a skipped review that was named is
  honest, and a review that was performed on nothing is not.

Never fabricate a review to fill the field. If the work did not warrant one, record that decision.
A `review_loops` entry describing a review that did not happen is worse than an empty one, because
it is a claim about evidence that does not exist.

Two things are true at once, and this page exists to say both:

- **No gate refuses your write, and no step is a permission.** The artifact comes first when the
  task needs it: write it, ship it, and then come back and record the plan, the criteria and the
  reviews against what you actually built. A run that never produces the file, in order to keep
  the bookkeeping tidy, has the order backwards.
- **A missing record is a gap you state, not a failure you dodge.** If turns, budget or reviewer
  capability run out before the plan and the two reviews are in, deliver the artifact and say
  plainly what was not recorded and why. That is an honest delivery. Withholding the file is not.

The pages that record these are named in the workflow's step table, in order. Read them the way
you read this one, and keep the plan current as you go.

## The main model owns the work

You — the model reading this — own the plan, the reasoning, the execution and the judgement
of whether the goal is met. CTT is a guidance layer: it supplies task-relevant nodes and can
speed up a branch choice. It does not take ownership of your work.

A Decision result is a recommendation about the next branch, not a verdict on the task and
not authority over the artifact. If you disagree with it, compare it against the user goal,
the evidence and the costs, record why you chose otherwise, and continue with safe
authorised work. Low confidence is a signal to inspect an assumption — on its own it is
never a veto, and it never means the work stops.

## What a gate may and may not do

A gate may **withhold approval**. It may not **halt work**.

- A refused selection, a weak Decision, a missing review — these withhold a *claim* of
  completion. They do not forbid you to keep working.
- If the runtime refuses something, report that as a limitation in your own words and keep
  any permitted work separate from a claimed CTT completion. Never fabricate a selection to
  get past a gate, and never present an unreachable claim as reached.
- User and host authority, privacy and side-effect boundaries are independent of any
  model's preference. Neither model may widen them.

## Objective review is not optional

Independence beats self-assessment. A run that only ever graded its own work has not been
reviewed at all, and a deliverable whose review was never independent must carry that label
where the user will read it.

Note whether an independent reviewer is actually available — subagent, vision, reachable
path — while you work, and name it in your progress line. Do not spawn one here: at step
one there is nothing to review yet, and a reviewer asked to grade an artifact that does not
exist returns nothing usable.

## Where this page sits

The page after this one is **`contract` when the brief is ambiguous or asks for more than one output, otherwise `policy`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

Call `ctt_workflow(action="next", page_id="authority")` and the next page arrives with
the response.

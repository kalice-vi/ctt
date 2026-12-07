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
| `review_loops.input` — reviewed by an independent sub-agent **on this mission** (`delegate_task`) | `ctt_task(action="checkpoint", ..., event_key="review-loops", payload={"plan": {"review_loops": {"input": {...}}}})` |
| `review_loops.output` — reviewed by a independent sub-agent on this mission that **looked at the artifact** | same call, key `"review_loops": {"output": {...}}` |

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

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done that, advance:

`ctt_workflow(action="next", page_id=authority, source_tool_call_ids=[...])`

and read the page it names. The pages after this one carry the plan, the three tiers of criteria
and the two review loops. Do not write the artifact before the plan exists. The runtime will not stop you, which is why this
is stated as a rule and not a warning: a file produced before the criteria exist is graded against
nothing, by a reviewer with nothing to read, so it counts for zero however good it looks. Keep going,
in this order.

## One goal is one mission, and delegation inherits it

The plan, the criteria and the review loops belong to the **mission that owns the goal**. A mission is
the unit the runtime can hold evidence for: `ctt_task(action="status")` on it shows the criteria, the
loops and the verification checks, and the output review grades that artifact against them.

So when a goal needs a second pair of eyes - and the review pages require one - the reviewer **joins
the mission that owns the goal**. It reads the pages it needs on that mission and records its loop on
that mission's plan. A second mission with the same goal is not a second opinion; it is a fork.

What a fork costs, concretely:

- the criteria recorded in the first mission are invisible to the reviewer in the second, so the review
  has nothing to grade and the artifact is certified against a list nobody wrote;
- `review_loops` stays empty on **both** missions, so the loop count the plan depends on is never
  recorded;
- the walk splits: one mission reads `authority, policy, research, design-plan` and the next reads
  `authority` and stops, and the pages that hold the review are never read in either.

This is why a run can look busy and score zero. Three missions, each briefly on a page, is worse
evidence than one mission walked to the end.

**The test before you delegate:** the sub-task you are about to hand off must be answerable from the
mission you are already in. If the honest answer is "the reviewer needs the goal and the criteria",
then pass *this mission's* id, page and criteria to the reviewer and have it record its loop back onto
this mission. If you cannot do that, you are not delegating a task - you are starting a second one, and
the evidence you already produced will not transfer.

A sub-agent that calls `ctt_task(action="begin", force_new=true, ...)` has forked the evidence. That is
permitted, and it is recorded as a separate mission - but it is never a step of this goal, and it never
counts as the review of this artifact.

## Your move: open the next page

You have authority. The work still has to be walked, and the next page is **`policy`** — read it
before you research and before you write the plan. Open it now:

    ctt_workflow(action="next", page_id="authority", source_tool_call_ids=["<the call id of the tool call you just made>"])

A run that reads this page and then goes straight to the artifact has authority it never used. The
plan, the criteria and the two reviews are the reason the artifact is worth anything.

## Where this page ends

The page after this one is **`contract` when the brief is ambiguous or asks for more than one output, otherwise `policy`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

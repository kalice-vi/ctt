# Contract: what the task actually asks for

Read this once, before planning. The contract is the floor everything else is graded against.

## State the outcomes

State all requested outcomes, their intended formats, acceptance checks and explicit constraints. Treat a document followed by a code edit, or a report and a data export, as additive work unless the user actually offered alternatives. A one routing label describes where to begin; it is not the whole task. The main model interprets the user's own language and keeps independent outcomes in the contract, even if their number exceeds a menu or parser limit. For a long list, keep a compact durable inventory and work in batches without silently dropping items. Record the evidence each outcome needs and mark any unavailable essential check unverified. Keep the contract neutral and short; do not invent domain authority or side-effect approval.

## The mandatory floor

List the criteria the user's own words make mandatory and mark them required: they are the floor, and you may not drop, relax or silently reinterpret one. The rest of the quality bar is allowed to grow as you learn: add a criterion only with its reason (an ambiguity resolved, research, a user clarification), write it before the next attempt, and never add one that merely describes what you have already produced. A comparative or experiential goal ("better than what exists", "feels premium", "holds a viewer") needs a measurable proxy and the observation that would falsify it. Criteria can be added, never quietly removed; relaxing a required criterion is the user's decision, not yours.


## Three tiers of criteria

Write the criteria in three explicitly labelled tiers; never blend them.

- **Tier 1 — mandatory.** Every criterion the user's own words make necessary. A
  violation is a failure, not a deduction. You may not drop, relax or reinterpret one.
- **Tier 2 — quality.** What the craft itself requires for this kind of artifact to
  be acceptable to a professional, even though the user did not spell it out. Each
  needs a pass condition, not an adjective: "wheels have spokes", not "looks good".
- **Tier 3 — proposed extension.** What the artifact would need in order to be
  genuinely usable, lawful and complete, that the user did not ask for. Every item
  carries an estimated cost (time, size, risk, dependency) and is proposed, never
  assumed.

Research exists to fill Tier 2 and to generate Tier 3: what does this class of
artifact actually require in practice — standards, law, established craft — that a
literal reading of the brief would miss. "Build me a shop that sells and takes
payment" is satisfied by a demo and equally satisfied by something illegal; the
difference lives entirely in Tier 3.

Tier 1 and Tier 2 go to the input review. Tier 3 is a proposal for the user to
accept or reject item by item, with cost attached. Never expand scope silently,
and never present a Tier 3 list without prices: an unbudgeted extension turns a
bounded task into an open project.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="plan-contract",
             payload={"plan": {"contract": ...}})
    ctt_workflow(action="next", page_id="contract", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Where this page ends

In `fix-app` the next step is **`policy`**; in a plan that puts `policy` earlier it is the next
unread page after this one. Advance only when what this page asked for is recorded, and name the
page in the `next` call — if you name one the run already holds, the walk passes over it and hands
you the next one it does not, which is not an error and not a reason to re-read. Do not guess the
page from the table, and do not stop here on the grounds that the artifact already exists. A page
that was read but not acted on is not progress.

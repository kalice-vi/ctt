# Research: when the sources are not there

## Record the gap, do not declare impossibility

If sources are unavailable, record the gap explicitly and test a different permitted route.
"Impossible" is a conclusion that needs evidence, and one blocked route is not evidence.

## Say what the gap costs

Name which criterion the missing source blocks: blocking if the claim cannot be made at all,
polish if it only weakens support. Never fill the gap with a plausible guess presented as a
fact.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="plan-research-unavailable",
             payload={"plan": {"research_unavailable": ...}})
    ctt_workflow(action="next", page_id="research-unavailable", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Where this page ends

The page after this one is **`source-work` when that row's condition holds, then `design-plan` — with the blocker recorded, not as a reason to stop**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

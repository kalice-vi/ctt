# Delivery: hand over honestly

## Judge before you present

Compare the finished artifact against every item the brief asked for, and against the visible
criteria you named. Report any criterion you could not judge as **unverified** rather than
passing it silently.

Distinguish incomplete work from an actually completed user goal. Distinguish a runtime
workflow-selection limitation from work the main model could still safely continue.

For a consequential side effect, confirm the exact target and the approval independently of
any model score.

## The plan must show the review that happened

Before you present anything, read the plan back and check it carries the record of both reviews:

- `review_loops.input` — how many criteria loops were planned, how many ran, why it stopped.
- `review_loops.output` — the same for the artifact loops, plus per-criterion `status` and the
  `findings` that justify each verdict.
- any criterion still `open` or `unverified`, with the reason.

If those are missing, the review was self-assessed no matter how it felt: say so in the handover,
and say which criteria therefore have no independent verdict. An absent record is the honest
signal that nothing independent happened — filling it in afterwards from memory is worse than
leaving it empty.

Tier 1 status comes from that record, not from your impression of the artifact. One Tier 1
criterion `open` or `unverified` is an unfinished task, and it is delivered as unfinished.

## Do not claim more than the evidence supports

The presentation itself — what to list, in what order, with which handles — is in
`delivery-emit`.

## Check the whole request, not the artifact in front of you

Delivery is where a partial result gets called complete. Before you present anything:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="delivery",
             payload={"plan": {"delivery": {
                 "asked": ["<each outcome the user asked for, in their words>"],
                 "present": ["<the file or fact that answers each one>"],
                 "missing": ["<what has no answer yet, and why>"],
                 "verdict": "complete|partial"}}})

`asked` and `present` are two lists on purpose - walk them against each other. A `missing` entry left in
a delivery declared `complete` is the one thing the output reviewer will catch, and it is cheaper to
catch here. If something is missing, either produce it now or say `partial` and name it.

## Where this page sits

The next page is **`delivery-emit`** - what you checked here is what you are about to say:

    ctt_workflow(action="next", page_id="delivery", source_tool_call_ids=["<the checkpoint call id>"])

## Where this page ends

The page after this one is **`delivery-emit`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

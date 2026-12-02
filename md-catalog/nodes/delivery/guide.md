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

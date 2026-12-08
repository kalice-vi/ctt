# Delivery: what to put in front of the user

## Cover the whole request

Present all requested outcomes, including independent files or updates outside the one
routing label. A routing label describes the shape of the work, not a limit on what the user
asked for.

For a large batch, reconcile the list against the original inventory rather than displaying a
plausible subset.

## For each outcome

- its **handle** — path, URL, or exact command
- the **observed evidence** that it works
- any criterion left **unverified**, and why

## State the review honestly

Say whether the review was independent or self-assessed. Hand over any findings still open.

Quote the loop record from the plan rather than describing it: how many criteria loops were planned
and how many ran, how many artifact loops were planned and how many ran, and why each stopped. If a
loop did not run, that is a line in the handover, not a silence.

Close with the checks that passed, the source IDs, and the remaining limits.

## Emit exactly what you claimed

What you hand the user has to match the `delivery` block you just wrote. Record the emission so the two
can be compared:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="delivery-emit",
             payload={"plan": {"emitted": {
                 "paths": ["<what you attached or pointed at>"],
                 "claims": ["<each sentence you are telling the user, one per line>"],
                 "unverified": ["<criterion id left unverified, with the reason>"]}}})

`claims` must be traceable to something in `checks` or `artifacts`. A claim that is not in either is the
one to delete before sending - an unverified criterion is reported as unverified here, never as passed.

## Where this page sits

This is the last page of the walk. There is nothing after it, so there is no advance call to make -
present the result the user asked for, and let the `emitted` block above be the record of what you
sent. If the `delivery` verdict was `partial`, say so in the same breath as the result rather than
after it.

## Where this page ends

This is not the last page. The page after it is **`workflow-audit`**, and it is not optional
bookkeeping: it walks the pages this run actually opened and asks what each one produced. Name it
in the `next` call rather than treating the handover as the end of the walk, because a walk that
stops at the handover leaves the last page unread and the audit unscored.

If a requested output is still missing, say `partial` and name it — do not call this page complete
on the strength of the pages you did finish.

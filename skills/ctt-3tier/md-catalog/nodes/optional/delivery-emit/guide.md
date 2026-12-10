# Delivery: what to put in front of the user

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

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

             payload={"plan": {"emitted": {
                 "paths": ["<what you attached or pointed at>"],
                 "claims": ["<each sentence you are telling the user, one per line>"],
                 "unverified": ["<criterion id left unverified, with the reason>"]}}})

`claims` must be traceable to something in `checks` or `artifacts`. A claim that is not in either is the
one to delete before sending - an unverified criterion is reported as unverified here, never as passed.

## Where this page sits

This page is not the last of the walk: the page after it is **`workflow-audit`**. So there is an
handover leaves the last page unread and the audit unscored. If the `delivery` verdict was `partial`,
say so in the same breath as the result rather than after it.

## Where this node ends

The next node is the row **below this one** in the workflow's node table — open the table, take that
row, and open its node. Do not stop here because the artifact exists or the page was read: a page read
and not acted on is not progress.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: <what you actually did, in one sentence>
saw: <what you observed, not what you expect>
gap: <what is still open, or "none">
```

Take the number and name from the workflow's node table, since the same node sits at a different
number in different workflows. Append with `patch` (anchor on the file's last line and replace it with
that line plus this block) so earlier records are never truncated: `write_file` refuses to overwrite a
file it has not just read, and an overwrite is how a run loses every record above it.
See `nodes/required/checkpoint/guide.md` for the full rule.

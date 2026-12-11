# Delivery: hand over honestly

> **Before you leave this node, append one block to the mission file at**
> `<the mission file you opened in row 1, beside the artifact>` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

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

Delivery is where a partial result gets called complete. Before you present anything, write the two
lists out and walk them against each other:

```markdown
asked:   <each outcome the user asked for, in their words>
present: <the file, line or fact that answers each one>
missing: <what has no answer yet, and why>
verdict: complete|partial
```

A `missing` entry left in a delivery declared `complete` is the one thing the output reviewer will
catch, and it is cheaper to catch here. If something is missing, either produce it now or say
`partial` and name it.

## The ladder decides when you are done, not your judgement

The run is finished when every row is recorded and the artifact carries the verdict the last row
produced. Your sense that the artifact is finished is not one of those two conditions.

Measured: a run reached row 5 of 10 with rows 6 to 10 untouched, had a `build-verify` record reading
`verdict: initial-render bicycle-assembly fail (pedals unclear)` and `residual: ... the revised SVG
was not re-rendered`, and answered the user anyway. It had budget left — 1,676 s spent of 3,600 s —
and time on the clock is not permission to stop. The artifact it handed over carried a defect it had
written down and not repaired, and five rows meant to repair it never ran.

So, before any answer: **read the ladder at the top of the mission file and count what is unticked.**
An unticked row is work you have not done, and the answer is either to do it or to say plainly that
you are stopping with N rows left and why. What is not available is a delivery that says the task is
done while the ladder says it is not. Do not tick rows you did not run to close the gap — that trades
one false claim for a worse one.

If a row genuinely cannot be run, say which and what it needed; that is an honest `gap:`, not a
finished run.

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

## Report the Tier 2 score — mandatory line, not a note

The delivery **must** contain a line of exactly this shape, taken from the reviewer's final reply:

```
Tier 2: <done>/<total> done — not done: <id> (reviewer's reason); <id> (reason)
```

If every Tier 2 criterion passed, write `Tier 2: 6/6 done`. A delivery without this line is incomplete,
and "Tier 2 mostly met", or naming a shortfall only inside a limitations paragraph, does not satisfy it.
The score is the whole point of having Tier 2: it makes the quality gap visible where the user reads,
not buried in a mission file.

Do not argue with the reviewer's Tier 2 verdicts here either. You may report them; you may not overwrite
one with your own check.

The delivery states the reviewer's Tier 2 score as a number, not an impression: `Tier 2: 4/6 done`,
with the unmet ones named in one line each. That is the deduction the score exists to make visible. A
delivery that omits it, or says "Tier 2 mostly met", is hiding a result the reviewer already reported.

Tier 1 needs no score line: every Tier 1 criterion is `done` by definition, or this node was never
reached.

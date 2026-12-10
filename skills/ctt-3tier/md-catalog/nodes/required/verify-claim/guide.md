# Verify: the claim paper

Every "done" you write is a claim, and a claim is a sentence someone else could check. This node is
where you write those sentences down before you write them into the record, because the record is
the only thing the next reader has.

Read this when you are about to tick a row, answer "is it finished", or tell the user what you
built. It runs alongside `build-verify`, not instead of it: `build-verify` asks *did I run the check*,
this asks *is what I am about to write the result of that check*.

## The Iron Law

```
NO COMPLETION CLAIM WITHOUT A COMMAND THAT RAN, AND ITS OUTPUT IN YOUR HANDS
```

A claim that rests on what should happen is not a claim. Delete it, run the check, write what came
back. There is no exception for a step that is obviously fine, no exception for a step you already
checked in an earlier turn, and no exception for a check whose answer you are sure of.

**Violating the letter of this rule is violating the spirit of it.** "I know it renders" and "the
code is obviously correct" are the same act as not checking, wearing a costume.

## The four lines

Before you mark anything complete, the record holds these four, in this order, filled in:

```
ran:      <the exact command, tool call, or inspection you performed>
output:   <what came back — the numbers, the string, the pixels, not a summary of them>
verdict:  <the criterion id this answers, and pass or fail against its stated threshold>
residual: <what is still wrong, or "none" — and "none" has to be true>
```

`output:` is the field that carries the weight. `ran: npm test` with `output: all tests passed` is a
claim about a command, not its output. `ran: npm test` with `output: 47 passed, 0 failed, 0 skipped`
is a fact, and a reader can tell whether 47 is the number they expected.

`residual:` is not a courtesy field. A run that writes `residual: none` after rendering a picture
whose wing is a grey blob has falsified its own record, and that is worse than an honest
`residual: the wing reads as a structural tube, not a limb`.

## The claim paper, written before the claim

Write the four lines into the mission file **as the last thing you do before the tick**, not as
something you compose in your head and then paraphrase. The order matters: a claim you compose while
looking at the record is a claim written to fit the record.

| what you are about to say | what the paper needs first |
|---|---|
| "the artifact is complete" | the render path, its byte size, and what the picture contains |
| "all criteria pass" | one `verdict:` line per criterion id, no id skipped |
| "the review found nothing" | the reviewer's output, quoted, including anything it set aside |
| "the file was written" | the write tool's `bytes_written` and `verified` fields |
| "the tests pass" | the command, the count, and the command that ran the whole suite |

A row whose paper is missing a field is not a finished row. Leave the tick off and say what is
missing, because an unticked row with a `gap:` line is a record the next reader can act on, while a
ticked row with a false `output:` is a record that will be trusted and shouldn't be.

## What the record must never contain

**A restatement of the intention as if it were an observation.** The measured example: a run wrote
`did: reviewed the rendered artifact for defects` directly above `saw: no actual rendered visual
inspection was performed`. Both lines were written by the same model in the same minute. The first
was the intention, the second was the truth, and only one of them was load-bearing.

That pair is the shape of the failure this node exists to prevent, and it is why `ran:` comes before
`output:` in the four lines. If you cannot fill `ran:`, you did not run anything, and the rest of the
block is fiction.

**A verdict on a criterion you did not read.** Re-read the criterion's `observable:` and
`relation_and_falsifier:` before you write its `verdict:` line. A criterion whose falsifier names a
part that `observable:` does not ask you to look at cannot be passed honestly — `design-plan` has the
rule for fixing that, and the fix happens there, not here.

**A number you did not measure.** If you write "6 px of clearance", you measured it or you copied it.
Copying it is fine if you say so: `output: from the render's own coordinates, wing tip (291.5,180.5)
to grip centre (286,178) = 6.04 px`. Making it up is not fine, and it is indistinguishable from
measuring once it is in the record.

## Red flags — stop and run the check

You are about to claim completion without a fresh check if you think any of these:

- "It should work now."
- "I changed the one line that was wrong."
- "The earlier check still applies — nothing that matters changed."
- "The tool reported success, so it worked." — a tool's success is that the call was accepted, not
  that the effect happened.
- "Reading the source is enough for this one."
- "It's obviously correct."
- "The reviewer said it was fine." — the reviewer's sentence is an input to your verdict, not a
  substitute for it.
- "I'm out of budget, I'll state it as done and note the risk."

Every one of these means: run the check, then write the four lines from what came back. If you
genuinely cannot run it, the honest record is `residual: unverified — <why>` and no tick.

## Rationalizations, and what each one actually is

| The thought | What is true |
|---|---|
| "A tick is bookkeeping, the work is what matters" | The tick is the only evidence the work happened. A run that drew nothing and ticked nine rows is indistinguishable from a run that drew nothing and ticked none — except the first one lied. |
| "I'll verify at the end, in one pass" | Then every intermediate row is unverifiable and the end pass has to redo all of them. Verify where the claim is made. |
| "The step is too small to need a check" | Small steps are where the wrong assumption hides, because nobody looks. |
| "Checking costs a turn I need for the artifact" | A false claim costs the whole artifact, because the reviewer grades against the record and the record said it was fine. |
| "The user can see it themselves" | The user sees the artifact, not the gap between the artifact and what you said about it. |
| "It worked when I tried it" | Then you have an output. Put it in `output:`, with what you ran, and it becomes checkable. A try you don't record is a memory. |
| "I verified a similar thing earlier" | A different artifact, a different run, a different claim. Fresh claim, fresh check. |

## When the check fails

Do not soften the verdict to match what you built. Write `verdict: <id> fail — <the threshold it
missed>`, put the reason in `residual:`, and fix it if the budget allows.

A `fail` you wrote is worth more than a `pass` you invented, because the fix goes in the right place
and the next run inherits a true record. The measured cost of the opposite: a run that graded its own
criteria `done` against a wing that did not touch the bar, and the next round spent its entire budget
rediscovering the same defect because the record said there was none.

## Where this node ends

It does not replace `build-verify`, `review-output`, or `workflow-audit`. It governs the moment each
of them writes its result down. If a workflow's table does not carry this node, run it at the row
where you would otherwise write your first completion claim — usually `build-verify` — and say in the
mission file that you inserted it.

## Checkpoint before you leave this node

Append one block to the mission file, with the tick as its first line:

```markdown
- [x] <this node's number in the workflow table> verify-claim
did: wrote the four-line claim paper for <the claims you were about to make>
saw: <the outputs you actually got, or the field that was missing and why>
gap: <what remains unverified, or "none">
```

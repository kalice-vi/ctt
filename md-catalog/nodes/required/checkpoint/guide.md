# How a node is checkpointed

> **Before you leave this node, append one block to the mission file at**
> `<the mission file you opened in row 1, beside the artifact>` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Every node in every workflow ends the same way: it adds **one block to the mission file**. There is
one mission file for the task and there is never a second one — the plan, the node records and the
delivery all live in it, so anyone reading it later sees what was planned and what actually happened
in the same place.

## The rule

`design-plan` adds the `## Criteria` section to the mission file. Every node after it **appends** its own
record, and appends it before opening the next node.

The file is opened before row 1 and starts with the workflow copied in: the rules, the full step ladder
unticked, and the request in the user's own words. So it reads top to bottom as: the rules that govern the
run, every step the run will take, what was asked, what was planned, then what was done about it.

The mission file lives at an absolute path, never a relative one:

```
<the mission file you opened in row 1, beside the artifact>
```

`<mission-id>` is the id the run was given at intake. Never write to `mission/` relative to the current
directory: measured, three rounds in a row resolved that relative path three different ways — one wrote
beside the skill at `profiles\<profile>\skills\ctt-3tier\mission\`, and its eleven real checkpoints were
invisible to everything that looked in the run directory.

## One line is the tick and the record

The record and the progress mark are **the same line**. Append this, and there is no second edit to
forget:

```markdown
- [x] <n> <name>
did: <what you actually did, in one sentence>
saw: <what you observed - the check that told you it landed>
gap: <what is still open, or "none">
```

`<n>` and `<name>` are the number and name in the workflow's node table, exactly as that table writes them.
So a run working `creative-asset` accumulates:

```markdown
- [x] 1 design-plan
did: wrote three Tier 1 and two Tier 2 criteria from the request
saw: every criterion has an observable and a falsifier naming a concrete failing instance
gap: unsourced until research runs

- [x] 2 research-calibration
did: opened two references and recorded four facts
saw: corrected two criteria that were too coarse; both now carry from:
gap: species proportions left to the illustration
```

**The head of the file stays untouched.** The ladder written before row 1 is the plan — what the run will
do, in order, all unticked. It is written once and never edited. Progress lives in the body, as these
ticked lines, in order.

**Why one line and not two:** the earlier design had a checkbox ladder at the top and separate blocks
below, and required two edits per node. Measured across rounds: one run ticked all eleven rows before doing
anything, three runs wrote ten blocks and ticked nothing, one wrote five blocks in jumbled order. Every one
of those failures is a model correctly appending a record and forgetting a second edit it was told to make
somewhere else. One edit cannot be half-done.

## The order is visible in the file

Because the file is append-only, the ticked lines appear in the order the nodes ran. Read them:

- **Increasing `[x]` numbers** — the workflow was followed.
- **A lower number after a higher one** — the order broke, and the run you are in has already spent work in
  the wrong place. You are in row 5 with row 3 unfinished. **Do not write the missing row's record now and
  carry on.** Stop the later row, do the earlier row's actual work — not its paperwork — then do the later
  row again from where it stopped. Record both attempts. Deleting the out-of-order line hides the break and
  is worse than the break.

  Measured: a run ticked `1, 2, 5, 6, 7, 3, 4, 5, 7, 8`. It built, verified and reviewed the artifact twice
  before it ran the review of the criteria that were supposed to govern it, then ran that review and resumed
  where it had been. The numbers are the only record that the plan was graded after the artifact existed.
- **The same number twice** — one row was entered twice, or two rows were confused. Keep both, and say in
  `gap:` why there are two.
- **A row missing from the middle** — that step did not happen. Nothing downstream can claim it did.

Measured: one run appended `6 review-input` and `5 research-calibration` after `13 workflow-audit`, and did
research twice. The artifact had already been drawn and audited. Everything the research was supposed to
correct was already wrong and already delivered — and the only sign was the numbers, which nothing had been
told to read.

## Appending, without losing what is there

`write_file` refuses to overwrite a file whose current content it has not read in this task, and that
refusal is correct — an overwrite is how a mission file loses ten node records at once.

So append with `patch`: anchor on a line that is **unique** in the file — the previous record's ticked
line, `- [x] <n> <name>` — and replace it with itself plus this block. Do **not** anchor on the last line:
if that line is `gap: none.`, and other blocks also end that way, the anchor matches the wrong place or
duplicates the line. A duplicated `gap:` is how a block starts lying about how many times it ran.

A heading is never the anchor, and it is never a record. Measured: a run opened with `## 1 design-plan`
followed by `did:`/`saw:`/`gap:` — no tick — then wrote no record at all for step 2 and resumed ticking at
step 3. The ladder showed 1 unticked, 2 absent, and 3 to 10 done, which reads as a run that skipped its
research rather than one that misplaced its paperwork.

If you prefer `write_file`, read the mission file first and write the whole content back; never write
from nothing.

One block per node, in node order. A node that appends twice has done the node twice or is confused
about which node it is in; both are worth seeing in the file.

## A row is not the end of the run

The block you just wrote is one row of the selected workflow. Its own table identifies what comes
next. A completed artifact or one completed row is not the completion of the entire sequence.
A failed or unverified check remains an open repair or verification task, not a completion claim.

So after every block, two lines, before anything else:

- Count the rows below this one. If the count is not zero, the next action is the next row, not a
  message to the user. The only exception is a row you cannot run at all, and then you say which row
  and what it needed.
- If this block carries `verdict: fail` or a `residual:` that names unfinished work, the run has more
  to do than it had before it started the row, not less. A row that fails is a repair to schedule,
  and the rows below it are where the repair lives.

Running out of budget is a legitimate stop and is recorded in `gap:` as one. Deciding the artifact
looks finished enough is not, and no record was ever written that says it was.

## What counts as a checkpoint that landed

The block exists, and `saw:` names something observed rather than a hope. These do not count:

- `saw: looks good` — that is an opinion, not an observation
- `gap: no actual rendered visual inspection was performed` under a ticked `review-visual` — the row's
  whole content is the look, so a tick with no look is a false record. Measured, one run wrote exactly
  that and moved on to `review-output`, which then graded from the source.
- a block written before the node's work was done
- one block covering several nodes
- editing an earlier block to say a later node ran

If a node's work produced no observation — you read a page and decided there was nothing to do — say
so in `gap:` rather than inventing a `saw:`.

## Reading a run afterwards

```bash
grep -n '^- \[x\] ' mission/<task>.md     # completed records, in observed order

**One block per row, and a row that produces analysis first edits its own block rather than adding a
second.** Measured: a run wrote `- [x] 9 level-up` with a `found:` / `missed_because:` analysis, then
wrote a second `- [x] 9 level-up` with the `did:` / `saw:` account of the same work. Ten rows became a
count of eleven, and any check that counts records to prove the ladder ran read the wrong number.

The rule: the analysis and the action are one record. Write the block once — with `did:`, `saw:`,
`gap:` — and if you have more to say about the same row, `patch` that block. A second ticked line for a
row already recorded is a duplicated record, and it is a defect in the run even when the work was real.

**Read the mission file once per row, not once per question.** Measured: a run read the same mission
file 14 times in one walk. Each read is a model call, and at this model a call costs tens of seconds,
so re-reading to re-answer something you already read is the single largest avoidable cost in a long
walk. When you need the next row, take the record you just wrote and read one line below it. When you
need a criterion, `grep` for its id instead of reading the whole file again.
```

Eleven nodes opened with four blocks means the walk read more than it recorded, and the file is how
that becomes visible instead of being inferred from a transcript.

## Checkpoint before you leave this node

Append one **ticked line** to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: <what you actually did, in one sentence>
saw: <what you observed, not what you expect>
gap: <what is still open, or "none">
```

Take the number and name from the workflow's node table, since the same node sits at a different number in
different workflows. Append with `patch`, anchoring on the **previous ticked line's `[x]` heading** — never
the file's last line, since several records can end in `gap: none.`.

Do not edit the unticked ladder at the top of the file. Progress lives in the body; the ladder is the plan.

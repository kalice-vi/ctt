---
name: ctt-3tier
description: Use when a task needs a workflow walk, in three tiers, with no runtime.
---

# Three tiers, and the walk down them

Text only. No plugin, no tool, no runtime, no state machine. Every rule is something you carry out
with `read_file`, `write_file` and your own judgement, and the only record that exists is the file
you write.

The three tiers are already written down and you must use them, not replace them:

- **tier 1 — the branch.** `md-catalog/workflows/gates/root.md` lists the ten work families.
- **tier 2 — the f1 workflow.** `md-catalog/workflows/gates/<family>.md` lists the workflows in that
  family; each one is a file in `md-catalog/workflows/`.
- **tier 3 — the node.** Each workflow is a table of steps, and each step names a node directory
  under `md-catalog/nodes/`. The ten directories in `nodes/required/` are the mandatory nodes; the
  ones in `nodes/optional/` are opened only when the step's condition is true.

**`nodes/optional/` is not a leftover bin, and it is where the technique lives.** A workflow tells you
what to produce; it cannot tell you how. The optional nodes carry procedures — how a limb is built from
joints and taper, how a projection is held across a scene, how a source is qualified — and opening the
one that fits is expected, not tolerated. When no node and no installed skill covers the technique the
task needs, write that node: the bar is a numbered procedure with a check per step, and `build-write`
carries the rules for it.

`md-catalog/` sits beside this skill's own directory. Resolve it relative to the skill, not to the
working directory.

## Move 1 — open the branch list and choose one family

Read `md-catalog/workflows/gates/root.md`. It is a table: `choice`, `kind`, `title`, `summary`.
Choose the family whose summary matches what the user wants produced, then read
`md-catalog/workflows/gates/<choice>.md`.

Do not read the other nine family files. The choice is a decision, not a survey, and the cost of
surveying is the whole budget.

## Move 2 — choose one workflow in that family

The family file is a table of `choice`, `kind`, `title`, `summary`. Choose the workflow whose title
and summary fit the request. A row whose `kind` is `workflow` names a file in
`md-catalog/workflows/` — open `<choice>.md`.

If every row in the family is a `gate` rather than a `workflow`, that family is a sub-branch: read
that file and repeat this move one level down. If no workflow in the family fits, say so in one line
in the mission file and use the family's fallback row; do not invent a workflow.

## Move 3 — walk the workflow's nodes, in order, once each

The workflow file is small on purpose. It holds a numbered table: `#`, `step`, `node`, `open when`.
That table is the whole plan, and the walk is the plan executed — not summarised, not reordered, not
compressed. **The row numbers are the order.** The mission file records each row under its number, so
the numbers in your file are the evidence of whether you followed it.

For each numbered row, ascending:

1. **Read your own last mission-file heading first.** If the number you are about to write is lower
   than the block above it, the walk broke: a later row is already done while this one is not. Do this
   row's work now and write its block with `gap:` naming the row you skipped. Never reorder the rows to
   make the file look tidy, and never delete a block that reveals the break.
2. Read the `open when` condition. If it is true, open `md-catalog/<node>/guide.md` and do what it says.
   If it is false, write the block anyway and say which condition failed.
3. Do the work, then write what you did and what you observed into the mission file **under that row's
   number and name**, before opening the next node. A row with no block is a row that did not happen.
4. Open only that one node. A node opened early is tokens spent on advice for work not yet done, and it
   crowds out the artifact.

**Planning and research are load-bearing prerequisites.** `design-plan` writes `## Criteria`;
`research-calibration` corrects it against sources. Take their row numbers from the selected workflow,
not from a fixed number in this skill. If a prerequisite was skipped, do its actual work and recheck
or rebuild dependent output; record the deviation without inventing approval or deleting evidence.

The non-negotiable spine is `design-plan`, `research-calibration`, `review-input`, `build-write`,
`build-verify`, `review-output`, delivery and `workflow-audit`. Delivery may be named `delivery-emit`
and live under `nodes/optional/`; use the actual node path in the selected workflow table. If a workflow file you chose does not name one of them, open it anyway at its
natural place in the sequence and say so in the mission file: that is a defect in the workflow file, and
your record is how it gets found.

The brief, the rules in force and the step ladder are written before row 1 by the workflow file itself —
no node owns them, and no run starts without them.

## The fixed rules, in every workflow

The workflow file you chose opens with the same first action, and it applies unchanged: write the brief,
the rules in force and the step ladder before you open any node. The rest of the fixed rules:

1. **One mission file, and it comes first.** Create `mission/<a-name-that-says-the-task>.md` before
   the first node — a name taken from the task, not `task1.md`. It holds the step ladder, the brief, the
   rules, the criteria and every node's block. This file is the only plan and the only checkpoint.
2. **Do not read the node list in one pass.** One node, then its record, then the next. A node is
   finished when the mission file shows the work it asked for, not when you have read it.
3. **Do not replace the rules with your own.** The workflow is the standard. Where you believe a step
   is unnecessary, write why in the mission file and still do it if it costs one action.
4. **A claim is checked against the artifact.** "It looks good" and "it should work" are notes, not
   findings. What you observed, where, and what is still wrong is a finding.
5. **The work is finished when the workflow's own stop condition is met** — not when a file exists,
   and not when you have run out of things to say. Each workflow file states its stop condition.

## The mission file is the only checkpoint

`design-plan` creates `mission/<task-name>.md` with the plan in it. **Every node after that appends
one block to that same file** — never a second file, never a per-node file:

```markdown
- [x] <number from the selected workflow table> <exact step name>
did: <what you actually did>
saw: <what you observed, not what you expect>
gap: <what is still open, or "none">
```

Use `- [ ]` for work that remains unfinished. `build-verify` uses its own
`ran: / output: / verdict: / residual:` fields. The top index is not ticked.

Append with `patch`, anchoring on a unique complete previous record, never a shared final line — several
blocks can end with `gap: none.` and a last-line anchor matches the wrong place. `write_file` refuses to
overwrite a file it has not just read, and an overwrite is how a run loses every record above it. Full
rule: `md-catalog/nodes/required/checkpoint/guide.md`.

To know which node is next, look at the row **below this one** in the workflow's node table. There is
no tool that advances the walk — the table is the plan and reading it is how you move.

## If nothing fits

The workflow files say the same thing, and it holds: say why in one line, then compose the steps from
the nodes that do fit. `nodes/optional/` holds fourteen more, for material a task may or may not
have. Composing is allowed; silently ignoring the plan is not.

## What this skill deliberately does not do

It does not grade, gate, arm a goal, or keep state. Those were the parts a runtime was for, and the
question this skill exists to answer is whether the markdown alone is enough. So there is nothing
here to satisfy except the files you write, and nothing to check you except your own record.

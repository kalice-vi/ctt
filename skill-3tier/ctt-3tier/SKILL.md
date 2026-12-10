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
  under `md-catalog/nodes/`. The nine directories in `nodes/required/` are the mandatory nodes; the
  ones in `nodes/optional/` are opened only when the step's condition is true.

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

## Move 3 — walk the workflow's nodes, one at a time

The workflow file is small on purpose. It holds a numbered table: `#`, `step`, `node`, `open when`.
That table is the whole plan, and the walk is the plan executed — not summarised, not reordered.

For each numbered row, in order:

1. Read the `open when` condition. If it is true, open `md-catalog/<node>/guide.md` and do what it
   says. If it is false, write in the mission file which condition failed and move to the next row.
   Never skip a row silently — a skipped row with a stated reason is part of the record.
2. Do the work the node asks for, and write what you did and what you observed into the mission file
   under a heading for that step, before opening the next node.
3. Open only that one node. The workflow file says why: a node opened early is tokens spent on advice
   for work not yet done, and it crowds out the artifact.

The nine `nodes/required/` nodes are the non-negotiable spine — `authority`, `policy`,
`design-plan`, `review-input`, `build-write`, `build-verify`, `review-output`, `delivery`,
`workflow-audit`. Every workflow carries them. If a workflow file you chose does not name one of
them, open it anyway at its natural place in the sequence and say so in the mission file: that is a
defect in the workflow file, and your record is how it gets found.

## The fixed rules, in every workflow

`md-catalog/nodes/required/authority/guide.md` opens with the first action, and it applies here
unchanged: write the brief before you open any other page. The rest of the fixed rules:

1. **One mission file, and it comes first.** Create `mission/<a-name-that-says-the-task>.md` before
   the first node — `pelican-bicycle-animated-svg.md`, not `task1.md`. Line 1 is
   `workflow: <the workflow's id>`. Then restate the user's request in your own words. This file is
   the only plan and the only checkpoint for this task.
2. **Do not read the node list in one pass.** One node, then its record, then the next. A node is
   finished when the mission file shows the work it asked for, not when you have read it.
3. **Do not replace the rules with your own.** The workflow is the standard. Where you believe a step
   is unnecessary, write why in the mission file and still do it if it costs one action.
4. **A claim is checked against the artifact.** "It looks good" and "it should work" are notes, not
   findings. What you observed, where, and what is still wrong is a finding.
5. **The work is finished when the workflow's own stop condition is met** — not when a file exists,
   and not when you have run out of things to say. Each workflow file states its stop condition.

## The goal node decides when the work is finished

Every workflow's node table now carries a `goal` row, right after `review-output`: open
`md-catalog/nodes/required/goal/guide.md` at that step and follow it. It is the Hermes `/goal`
mechanism as text — a `## Goal` section inside the mission file with `status` / `turns` / `verdict`,
gates written as commands that run **before** the judge, four verdicts, and a `## Next turn` line that
must name the gate or the criterion still open. The mission file stays the only checkpoint; the goal
is a section of it, not a second file.

Two rules from that node, because they are the ones a run gets wrong:

- **`done` is earned.** Every gate exits 0 *and* every Tier 1 criterion is `met` in the independent
  reviewer's own answer. `unverified` is not a pass — it means nobody looked.
- **A failing gate is not a halt**, it is the continuation: fix the thing, re-run the gate, keep
  going. Nothing in this skill can stop your work; it can only refuse to call it finished.

## If nothing fits

The workflow files say the same thing, and it holds: say why in one line, then compose the steps from
the nodes that do fit. `nodes/optional/` holds fourteen more, for material a task may or may not
have. Composing is allowed; silently ignoring the plan is not.

## What this skill deliberately does not do

It does not grade, gate, arm a goal, or keep state. Those were the parts a runtime was for, and the
question this skill exists to answer is whether the markdown alone is enough. So there is nothing
here to satisfy except the files you write, and nothing to check you except your own record.

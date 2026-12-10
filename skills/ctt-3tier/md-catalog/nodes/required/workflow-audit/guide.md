# Workflow audit: what this run had to work around

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Read this last, after the artifact is delivered. Its whole job is to convert what you silently
worked around into a written list the maintainer can act on. A run that hides its friction teaches
nothing to the next run.

This page is not a self-graded success report. If you finished cleanly and met every criterion,
say that in one line and still answer the four questions below — "nothing" is a valid answer for
each, but only after you looked.

## What to look for

**Friction** — every point where you had to re-read a page, guess which of two instructions
applied, or discover by trial that a rule did not match the runtime. Name the page and quote the
line. "I had trouble with the review pages" is not a finding; "`review-input` line 11 told me to
pass the mission ID and line 22 told me the reviewer cannot reach the plan from the mission ID, so
I spent one delegated call on an abstention" is.

**Contradiction** — two pages, or two paragraphs of one page, that cannot both be obeyed. Quote
both sides. Do not resolve it silently and do not pick the one you preferred: the maintainer needs
to see the collision, not your workaround.

**Blocker** — anything that stopped a step until you found a way past it, or that you could not
get past at all. Include what you tried and what the runtime returned. A blocker you routed around
is still a blocker and belongs in the list.

**Cost** — the steps that consumed the most turns, calls or wall clock, and whether the consumption
bought anything. If a page asked for work you judged unnecessary and skipped, say so and say why.

## How to write it

Append to the mission's `NOTES.md` under a `## Workflow audit` heading, using these four labels.
Machine-readable is better than prose — one bullet per finding, the page id first, then the claim,
then the evidence:

```text
<the four labels, one line each, in this shape - the labels are fixed, the findings are yours>
delegation: <a delegated call that abstained, and the line that shows it> | none
contradiction: <page:line vs page:line - what one demands and the other forbids> | none
blocker: <what stopped a row> | none
cost: <what a page made a run spend turns on that it should not have> | none
```

If the list is empty for a label, write the label with `none` after it. Do not omit the label —
an omitted label reads as unexamined, an explicit `none` reads as checked.

## What this page may not become

Not a place to grade your own artifact again — `review-output` does that, and doing it twice does
not make it truer. Not a place to propose fixes to the guide and then apply them without saying so.
If you changed a node file during the run while following this page's own advice about a defect,
that change is a finding and must be listed with the file path and what you changed.

## Where this page sits

This is the last page. When the audit is written, the run is finished: deliver the artifact, state
which criteria were met and which were not, and name the audit so the user can read it. Do not
advance past this page, and do not reopen earlier pages to tidy the record after the fact.

## Count the records before you count the result

The mission file is the only evidence of what happened. Count the ticked lines in it and compare that count
to the number of rows in the workflow. **A run that produced a good artifact with three records out of ten
did not follow the workflow; it followed part of it and reached a result anyway.**

Measured across runs of the same task, the count tracked the quality more closely than anything else did:

| records written | elapsed | criteria | what the run produced |
|---|---|---|---|
| 6 of 10 | 836 s | 8, each resting on a named source | contacts corrected after review, not before |
| 1 of 10 | 140 s | 5, `from:` restating a definition | artifact drawn in one pass, no research record |

Both wrote a plausible artifact. Only one of them can say why it is the way it is, and only that one can be
corrected later — because the records name what was tried and what it changed.

So record the count in `## Workflow audit`:

```markdown
## Workflow audit
records: <n> of <rows in the workflow table>
skipped: <rows with no record, and why - "condition false" is a reason, silence is not>
friction: <what the guide made harder than it needed to be>
```

**A row with no record is a step that did not happen**, whatever the artifact looks like. Name it rather
than leaving it out; the next run reads this file.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: <what you actually did, in one sentence>
saw: <what you observed, not what you expect>
gap: <what is still open, or "none">
```

Take the number and name from the workflow's node table, since the same node sits at a different
number in different workflows. Append with `patch`, anchoring on the **previous ticked line** — never the
file's last line, since several records can end in `gap: none.` so the last line is not unique.
See `nodes/required/checkpoint/guide.md` for the full rule.

# Research the subject freely — then take it back to the plan

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same
> file every node writes to, never a second one, and never a relative `mission/` path.** Anchor the
> `patch` on the previous block's heading (a line that appears once, not the last line). Full rule:
> `nodes/required/checkpoint/guide.md`.

The plan exists. You are not here to check it off a list — you are here to learn the subject well enough
to see where the plan was guessing.

## Do the research without the plan in hand

Close `## Criteria` and do not open it until the research is written down. Search, open two or three real
sources, and read them for what is true and interesting about the subject:

- **Its real properties.** Parts and how many, colours and values, proportions, what it does **not**
  have, how it moves, what breaks it.
- **Work of this kind that already exists.** Find finished examples and look at them. What do the good
  ones contain beyond the obvious subject? What makes one read as finished and another as a sketch?
- **The conventions of the form.** Scale, what is always shown, what is never shown.

Write the findings as facts before judging anything:

```markdown
## Research
references:
  - <title, source, what you took from it>
  - <title, source, what you took from it>
facts:
  - <part, count, value, behaviour - specifics, not impression>
  - <what finished work of this kind contains that the brief never mentions>
```

**Why the plan stays closed:** if you read the criteria first, you search for confirmation of what is
already written and stop when you find it. With the plan closed, you notice the detail nobody asked
about — and that detail is usually the difference between a correct artifact and a good one.

## Then turn around and hold the plan against it

Now open `## Criteria`. Every criterion gets one verdict, and you write the verdict:

- **Confirmed** — a fact supports it as written. Name the fact.
- **Too coarse** — a fact is more specific than the criterion. Rewrite the criterion to carry the fact.
- **Wrong** — a fact contradicts it. Change it, and say what it was before.
- **Missing** — a fact has no criterion. Add one.

Record the outcome so the correction is visible, not implied:

```markdown
## Research
...references and facts above...

changed:
  - <id>: "<before>" -> "<after>" because <the fact>
added:
  - <id>: <the defect the sources showed the plan was blind to>
confirmed:
  - <id>: <the fact that supports it as written>
unknowns: <what you could not establish, and what you will do about it>
```

Every criterion ends up carrying the fact it rests on:

```markdown
- id: <slug> | tier: <1|2> | from: "<the sourced fact>"
```

A criterion with no `from:` was never checked against anything.

## What this looks like when it works, and when it does not

Measured both ways on the same task and model.

Failure: the research established the exact figures — a count, a proportion, a period — and the criteria
still read `<vague adjective> <subject>`, `<coherent> <behaviour>`. The facts were in hand and the plan
never used them, because the plan had been written and accepted before anyone looked.

Success: the same research, the same node, and the criteria came out as `<part> extends <measurable
distance> beyond <reference>`, `<count> of <part> at <value>`, and a falsifier naming the concrete failing
instance — `<part> merely beside <support> fails`. The difference was not the research. It was whether the
facts reached the plan.

## What this node is not

It is not a second plan. You correct the criteria that exist, you do not rewrite the plan from scratch.

It is not a blocker. If the research is thin, say so in `unknowns` and continue with what you have. A run
that admits thin research and still delivers beats one that invents authority it does not have.

## What counts as enough

- At least two references actually opened, not just searched for.
- Every criterion carries a `from:`, and the `changed:` / `added:` / `confirmed:` lists exist.
- A `## Research` section that sits above a completely unchanged `## Criteria` is the failure mode: the
  report is there, the plan it was supposed to correct is not.

## Where this node ends

The row below is `review-input`. Advance when the criteria have been held against the facts and corrected
— not before review, and not after the build.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: <what you researched, and where - the subject, not the criteria>
saw: <the facts that changed the plan, and which criteria they changed>
gap: <what you could not establish>
```

Append with `patch`, anchoring on the **previous block's heading** (a line that appears once) rather
than the file's last line. See `nodes/required/checkpoint/guide.md`.

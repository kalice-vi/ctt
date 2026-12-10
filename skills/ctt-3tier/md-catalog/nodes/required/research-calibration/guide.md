# Research the subject freely — then take it back to the plan

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same
> file every node writes to, never a second one, and never a relative `mission/` path.** Anchor the
> `patch` on the previous record's ticked line — `- [x] <n> <name>`, which appears once. Full rule:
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
  - <what finished work of this kind contains that the request never mentions>
```

**Why the plan stays closed:** if you read the criteria first, you search for confirmation of what is
already written and stop when you find it. With the plan closed, you notice the detail nobody asked
about — and that detail is usually the difference between a correct artifact and a good one.

## Before the verdicts: list what the thing is made of

The four verdicts below only work on a plan that already names the subject's parts. A plan that does not has
a hole no verdict reaches, because **every criterion can be confirmed while the parts nobody thought of stay
missing.**

Measured, four runs of one task: the sources described the subject's outer structure and its controls. Every
run wrote a criterion for the parts the sources named in so many words. None wrote one for the member that
transmits force through the mechanism — because no source used that word, and nobody asked what the thing is
made of in order to work. Four delivered artifacts, four times the same structurally impossible object, each
graded `done` by a reviewer holding criteria that were all true and all incomplete.

So do this first, before any verdict:

**1. Write the parts list from the sources.** Not the parts the plan mentions — every part the sources imply
the thing has for it to work at all. A mechanism has a force path: something applies force, something carries
it, something receives it. Name each member. A body has a skeleton and an outline; a document has sections;
an argument has premises and a conclusion.

**2. Mark which parts no criterion covers.** That set is the finding. It is worth more than the confirmed
list, because the confirmed list only tells you the plan was already right.

**3. Add a criterion for each part the thing cannot work without.** Tier 1 if the subject is unrecognisable
or impossible without it, Tier 2 if it is a quality of the whole. Record it under `added:`, and say in the
record that the sources did not name the part — **a part implied by how the thing works is still a sourced
fact**, derived rather than quoted.

```markdown
added:
  - <id>: <part> - no source names it, but the mechanism cannot transmit force without it; the plan had no criterion for it
```

**The test:** could a reader who knows this kind of thing say the artifact is impossible? If yes, a part is
missing from the criteria, and no amount of grading will find it.

**A force path is not a parts list.** Measured: a parts list read `<part A>, <part B>, <part C>, <part D>, <part E>` and then, in the same line, `Force path: <source> -> <carrier> -> <receiver>`. Every part was named and the transmitting member was not — the arrow from `<source>` to `<receiver>`
stood in for it. The artifact drew that arrow as a stroke whose far end arrived at nothing, and the criterion
covering the whole machine passed.

**Write the members between every arrow.** `A -> B` means you have named the thing that carries force from
A to B, and it is a part with two ends. If the source describes the transmission only as an outcome
("<A> turns <B>"), the member is still a sourced fact by derivation — name it, and add the
criterion for it. An arrow is not a part.

## Then turn around and hold the plan against it

Now open `## Criteria`. Every criterion gets one verdict, and you write the verdict:

- **Confirmed** — a fact supports it as written. Name the fact.
- **Too coarse** — a fact is more specific than the criterion. Rewrite the criterion to carry the fact.
- **Wrong** — a fact contradicts it. Change it, and say what it was before.
- **Missing** — a fact has no criterion. Add one.

Record the outcome so the correction is visible, not implied:

```markdown
## The verdict on the plan — a separate list, not a second ## Research
...references and facts above...

changed:
  - <id>: "<before>" -> "<after>" because <the fact>
added:
  - <id>: <the defect the sources showed the plan was blind to>
confirmed:
  - <id>: <the fact that supports it as written>
unknowns: <what you could not establish, and what you will do about it>
```

**Then go back and edit `## Criteria` itself.** This is the step that gets skipped, and writing `changed:` is
not it. The lists above are the ledger; `## Criteria` is the record. A run that writes `changed:` and leaves
the criteria untouched has produced a note saying what it meant to do.

Measured, a run researched the subject properly — two named sources, a full parts list, `added:` naming a part the plan had
missed, with the reasoning — then left five of seven criteria saying `from: pending` and shipped. The research was
correct and had no effect on what got built or graded.

So `patch` `## Criteria` before you append the record:

- every `from: pending` is replaced by the fact, and the fact names its source
- every criterion listed under `changed:` shows its **new** text in `## Criteria`, not only in the ledger
- every criterion listed under `added:` **exists in `## Criteria`**, with its own `id`, `statement`,
  `observable`, `relation_and_falsifier` and `evidence`
- every criterion listed under `confirmed:` still exists and still says what was confirmed

**A `## Criteria` with no criteria under it is a heading with a hole in it, and it is not where the
criteria live.** Measured: a plan was written with `## Criteria` followed immediately by `## Research`, so
the criteria never had a home; the run then appended a second `## Criteria` at the end of the file, which
is where they ended up. The first heading stayed empty and the ladder read two sets.

**Edit the section that is there; do not add a second one.** `patch` replaces text inside the existing
`## Criteria`. Appending a fresh `## Criteria` below the old one leaves two sets in the file, the grader
cannot tell which governs, and the plan's ids appear twice with different text. Measured, a run did exactly
that — appended a second copy of all five criteria, then re-recorded step 1 and stopped with two `## Criteria`
sections, ten criteria under five ids, and one criterion still `pending`.

**So the file has exactly one `## Criteria`, and you check three things after editing:**

```bash
grep -c '^## Criteria' <mission file>     # must be 1
grep -c '^- id: ' <mission file>          # must equal the criterion count
grep -c '| from: ' <mission file>         # must equal '^- id: '
```

Any other number means the edit did not land: a second section, a criterion with no id, or a `from:`
dropped in the paste. Repair before you record this row; the row is not done while the count is wrong.

After the edit, no criterion may say `pending`. If one does, the research did not land on it.

```markdown
- id: <slug> | tier: <1|2> | from: <the sourced fact, naming its source>
```

A criterion with no `from:`, or with `pending` in it, was never checked against anything.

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

## A `from:` with no source name is not a source

`from:` says which fact the criterion rests on. It does not say *"there is a fact about this"* — it says
*where the fact came from*, specifically enough that a second party could open it and check.

Measured, this is the difference between a run that researched and a run that imitated research. Two runs,
same task:

| run that researched | run that imitated it |
|---|---|
| `from: <Named source> describes <the specific property, with its number or part>.` | `from: <the property> characterizes <the class of thing>` |
| `from: <Two named sources> describe <the mechanism, and where in it the force is applied>.` | `from: <The object> is conveyed by <its parts, listed>.` |

The right column is a definition restated in the passive voice. Nobody said it; it would be true with no
research at all. The run took 140 seconds, wrote five criteria and one record, and delivered — where the run
that actually opened sources took 836 seconds, wrote eight criteria and six records.

**So: every `from:` names a source in the `references:` list.** If a fact came from nowhere you can point
at, the criterion is resting on your recollection, and that goes in `gap:` rather than being dressed as a
citation.

**The user's words are not a source for the subject's form.** They settle what is *wanted*; they never
settle what the thing *is*. `from: User names a bill and a pouch` is a criterion sourced to the requester's
vocabulary, and it will be satisfied by whatever the requester happened to mention — no more. Measured, a
run wrote that on every criterion, spent its research step summarising sources it never quoted, and shipped
an object missing a structural member its own sources described. The requirement fixes the goal; **only the
sources fix the parts.**

A `from:` line may quote the request for a criterion about *what is delivered* — the file format, the
offline constraint, the notes that accompany it. It may not for a criterion about *what the subject looks
like, contains, or how it works*.

## What counts as enough

- At least two references actually opened, not just searched for, each named in `references:`.
- A parts list of the subject, with the uncovered parts named and a criterion added for each one the thing
  cannot work without.
- Every criterion carries a `from:` that names one of those references — **not the request's own words,
  for a criterion about the subject's form.** The request settles what is wanted; only a source settles what
  the thing is made of.
- The `changed:` / `added:` / `confirmed:` / `unknowns:` ledger exists, even when a list is empty.
- A `## Research` section that sits above a completely unchanged `## Criteria` is the failure mode: the
  report is there, the plan it was supposed to correct is not.

**Three of those five are checked by counting, and a run that skips them leaves no trace of skipping.**
Measured: a run's research section carried `references:` and `facts:` and nothing else — no parts list, no
ledger, no edit to `## Criteria` — and every criterion's `from:` quoted the request. It read like research
and it was a summary.

```bash
grep -c '^references:'  <mission file>   # 1
grep -c '^facts:'       <mission file>   # 1
grep -c '^parts'        <mission file>   # 1   (the parts list)
grep -c '^changed:'     <mission file>   # 1   (the ledger; write it empty if nothing changed)
grep -c '^added:'       <mission file>   # 1
```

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

Append with `patch`, anchoring on the **previous record's ticked line** — `- [x] <n> <name>`, which appears
once — rather than the file's last line. See `nodes/required/checkpoint/guide.md`.

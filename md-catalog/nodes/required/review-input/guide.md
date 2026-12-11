# Input review: an independent reviewer settles the criteria before anything is built

> **Before you leave this node, append one block to the mission file at**
> `<the mission file you opened in row 1, beside the artifact>` — **the same
> file every node writes to, never a second one, and never a relative `mission/` path.** Anchor the
> `patch` on the previous record's ticked line — `- [x] <n> <name>`, which appears once. Full rule:
> `nodes/required/checkpoint/guide.md`.

This runs after the plan is written and before any artifact exists. It judges the **criteria**, not
the implementation.

## The reviewer owns the exam, and you do not sit it

You wrote these criteria and you will be graded against them. That is exactly why you do not get the
final say on what they are. The reviewer may **approve**, **drop**, or **add** — and its set is the one
that gets graded. A criterion a builder chose for itself is a preference that happens to be
satisfiable; it is not a requirement.

Say this in the delegated goal in those words. A goal that pastes the Tier 1 list and then says "do not
grade" asks for two incompatible things, and a careful model refuses the contradiction instead of
reviewing. Measured: one input reviewer spent 106 messages and 534 seconds returning the same sentence
— it could not grade Tier 1 because its scope forbade grading — and returned no findings at all while
its parent waited.

## Four defects this node must catch

Check each one yourself before delegating, and require the reviewer to check it too:

**1. A criterion that is too coarse to fail — reject it as a batch, not one at a time.** Measure the
plan mechanically before delegating, and treat a failure of any line as a `FAIL` with a `too-coarse`
finding:

| test | reject when |
|---|---|
| **observable named** | the criterion does not say what a second party would do to decide it — look where, run what, recompute which rows, read which passage |
| **judgement word unbacked** | it contains *good, clean, coherent, natural, professional, readable* with no test following the word. The word is fine when backed; it is worthless alone |
| **components listed where they exist** | the thing has components (object, assembly, schema, section list) and the criterion does not count them. A character, an argument or a beat has none — do not demand a count there |
| **relation located** | it asserts a relation without naming where that relation is checked |
| **falsifier is a failing instance** | its falsifier is "fails if not met" rather than a described failure — a rendering, an exit status, a non-balancing group, a passage, an out-of-range step |
| **minimum size** | fewer than 3 Tier 1 criteria, or fewer than 2 Tier 2 |
| **distinctness** | two criteria that one observation would settle together |
| **`from:` filled** | any criterion still says `from: pending`, or its `from:` quotes only the request for a criterion about the subject's form. Those two failures mean `research-calibration` did not run against this criterion |
| **observable covers falsifier** | a part or relation named in `relation_and_falsifier:` is missing from `observable:`. The grader reads `observable:` to decide a pass, so a part named only in the falsifier is a part nobody inspects |
| **observable names relations** | an observable is only a list of nouns. Nothing in it can be marked wrong by someone looking at the thing, so the grader counts and passes |

"The <subject> is <judgement word>" fails several of those lines at once: no observable, an unbacked
judgement, components uncounted where they exist, and a falsifier that is not an instance. It cannot be
graded — anything at all passes it.

Rewrite coarse criteria into **observable parts with thresholds**. Compare:

| coarse, unusable | specific, gradeable |
|---|---|
| "<subject> is recognizable" | "<part> is at least <fraction> of <reference>; <part> hangs below <reference>; <group> is a single rounded mass wider than <reference>; <appendage> has <n> visible <units>" |
| "<moving parts> animate" | "<group A> and <group B> share a <n>s period; samples <n>s apart differ in both regions" |
| "composition is good" | "<element> occupies the <region>; <elements> sit on a single <reference line> with no overlap; nothing clipped by <bound>" |

Specific criteria are longer. That is the cost of being gradeable, and it is not optional.

**2. Duplicate ids.** Two criteria with the same `id` are one criterion with two tiers, and a grader
that resolves by id silently loses one. Found in a real plan: `vector-offline` at tier 2 and again at
tier 1, likewise `notes`. Reject any plan where an id repeats; each id appears exactly once.

**3. A missing tier.** Both Tier 1 and Tier 2 must be present and non-empty. Tier 1 without Tier 2 is
a plan that cannot express quality; Tier 2 without Tier 1 cannot express the outcome.

**4. A requirement in the request with no criterion.** Walk the request clause by clause. Every mandatory
thing the user asked for maps to a criterion, including **relations** — contact, containment, sequence,
alignment, dependency. "<A> on <B>" is a relation and fails to be captured by listing "<A>" and "<B>" separately.

**5. A falsifier that the observable does not look at.** Put the two fields side by side and read the
parts named in `relation_and_falsifier:`. Every one of them must appear in `observable:` with something
countable attached. Measured: a criterion failed on a missing connector and its observable listed four
parts the connector joins — the reviewer checked those four, found them, and passed the artifact. The
connector existed only in the field that decides failure, which nobody reads to decide a pass.

**6. An `observable:` that is a list of nouns.** Read each criterion's observable and ask what a grader
holding a ruler could mark wrong. *Inspect for A, B, C and D* gives them nothing — they will count four
and move on, which is how a drawing with one end joined to nothing passes a criterion about ends being joined. Every observable must name a junction, a span between two named points, or a countable run.

**7. A `pending` that survived research.** Send the plan back to `research-calibration` before reviewing it.
A criterion saying `from: pending` at this point means the node that fills it did not write to `## Criteria`
— it wrote a ledger entry instead. Reviewing it would grade a plan whose sources were never applied, and
every downstream step inherits that: measured, a run reached `build-write` with five of seven criteria still
`pending`, and the criterion its own research had asked for was never added to the set.

## The prompt

Send this exact goal, filled in:

```
You are an independent reviewer of a plan's criteria. You have no CTT tools and need none.
Everything you need is pasted below; do not go looking for it. Do not call tool_search,
tool_describe, or terminal; do not list a directory; do not open any artifact.

Your job is to settle these criteria: approve what is gradeable, drop what is not, and add what is
missing. You are not advising me; your set is the one the work will be graded against.

Judge each criterion on these seven points, and reject the plan if any criterion fails one:
1. Does it name the observable a second party would use - look where, run what, recompute which
   rows, read which passage? A number is not required; a decidable observable is.
2. Are its objects' parts counted? "an <object>" must name its components, bars.
3. Does every "X on/through Y" name where the contact is checked?
4. Is the falsifier a concrete failing instance in this medium - a rendering, an exit status, a
   non-balancing group, a passage, an out-of-range step - not "fails if not met"?
5. Is every field present and non-generic: id, tier, statement, observable,
   relation_and_falsifier, evidence?
6. Does any id repeat, or are there fewer than 3 Tier 1 or fewer than 2 Tier 2 criteria?
7. Walk the brief clause by clause: is every mandatory request, and every relation (contact,
   containment, sequence, alignment, dependency), covered by a criterion?

Also flag any judgement word - good, clean, coherent, natural, professional, readable - that has no
test following it. The word is acceptable when backed by a stated check.

Return only this JSON:
{"verdict":"PASS|FAIL",
 "criteria":[{"id":"<id>","tier":"<1|2>","statement":"...","observable":"...",
              "relation_and_falsifier":"...","evidence":"..."}],
 "dropped":["<ids you refused, with a one-line reason each>"],
 "added":[{"id":"<new id>","tier":"<1|2>","statement":"...","observable":"...",
           "relation_and_falsifier":"...","evidence":"...","why":"<which brief clause demanded it>"}],
 "rewritten":[{"from":"<old id>","to":{...full new criterion...},"why":"<what was too coarse>"}],
 "notes":"..."}

The "criteria" array is the final accepted set, after your drops, additions and rewrites.

Brief (verbatim): <paste the user's request>

Criteria as written (verbatim): <paste every criterion with all six fields>

Policy (verbatim): <paste the policy statement>
```

Rules that decide whether this is a review or a waste of ten minutes:

- **No steering.** Do not tell it which criteria you think are weak.
- **No tools.** One reviewer spent 470 seconds searching for the plugin's grading tools while its goal
  said not to; across one round, delegated reviewers consumed 61% of the arm's wall clock, and 75% in
  the next, which is what put runs against the 1800-second ceiling. They were not slow at reviewing —
  they were busy doing something else.
- **If the pasted material is not enough**, it returns
  `{"refusal":{"missing_input":"<the exact thing>"}}`. A refusal that names its missing input is an
  answer; an empty finding list after a minute of searching is not.
- **It must not walk the workflow.** The reviewer reads the request, the plan and the artifact; it does
  not open node pages, does not advance the ladders, and does not record a row on your behalf. Without
  that boundary it answers with workflow status instead of a review, and the row you needed comes back
  as a summary of what the run intends to do.

## Every explicit item in the brief keeps a criterion, including the ones a reviewer rewrites away

A rewrite may improve a criterion's observability. It may not delete the requirement it was covering.
The most expensive loss is a phrase: a brief that asks for "a legend or labels" becomes a criterion
about "a consistent label system", the legend disappears, and three runs in a row ship a map with no
legend while every check passes.

Measured across three consecutive runs of one task: the brief's clause was "Include a small integrated
legend or labels so a player can locate the key places". Each run's criteria required labels. None
required a legend. Two of the three delivered files contained no legend at all — eleven and seven
`<text>` nodes respectively, all place names — and the runs' own verification passed, because it
checked the criteria they had written rather than the brief they were given.

So before you accept a reviewer's revised set, do this:

1. **List the brief's explicit items**, each one as a short phrase in the brief's own words — every
   object, every attribute, every "include", every "must", every deliverable.
2. **Map each to a criterion id.** A phrase with no criterion is a requirement the run cannot fail,
   which means it cannot be built on purpose either.
3. **Re-check after any rewrite.** A reviewer tightening a criterion for observability is exactly where
   a noun goes missing, because "legend or labels" is harder to observe than "labels at 12 units".
4. **Merging is allowed; dropping is not.** One criterion may cover two brief items if its `observable:`
   tests both. It may not cover one and silently discard the other.

If a brief item genuinely cannot be judged from the artifact, say so in `unknowns:` — do not delete it
from the set. An item recorded as unjudgeable is honest; an item that vanished is a hole.

## Use at most two independent input reviews

Copy the returned `criteria` array into the plan, replacing what you wrote. The dropped ones go, the
added ones arrive with their six fields, the rewritten ones replace their originals.

**Keep `from:` when you copy, and keep the six-field layout — one field per line, in the plan's own
format.** A reviewer returns criteria to you in whatever shape its reply used, and a run that pastes that
shape straight into the plan loses `from:` without noticing: measured, a plan came back with all nine
criteria on one line each carrying `| statement:`, `| observable:`, `| relation_and_falsifier:` and
`| evidence:` inline, and no `from:` field anywhere. The criteria were correct, the sources were named in
`## Research` two hundred lines above, and nothing connected them — so `review-output` graded nine
criteria that no longer said what they rested on.

So after pasting: count `from:` in the plan. The count must equal the number of criteria. If it is lower,
the paste dropped them, and you repair before recording this row.

**The plan must not carry a criterion this review did not accept.** Two things read that set and
neither reads your intent:

- `review-output` grades exactly these criteria. A criterion you kept outside the accepted set is
  never graded and never satisfied.
- A run whose plan differs from the accepted set has two exams, and the weaker one wins by default.

A `criteria_review` that stays in the notes while the plan keeps your original coarser list is the one
state that looks finished and cannot be graded.

## Record the loop

Write every loop to the mission file, with what changed:

```markdown
- [x] <n> review-input
loop: 1
did: reviewer dropped 1, rewrote 3 too-coarse criteria, added 2 relations
saw: PASS on loop 2 - every criterion states an observable failure; ids unique; both tiers present
gap: none
```

A `FAIL` requires concrete corrections, not another unchanged submission.
Use at most two independent input reviews: apply supported findings after the first, then obtain
one fresh review of the revised criteria. After the second, apply supported remaining corrections,
record unresolved disagreements and the actual verdict, and continue permitted building work.
There is no third input-review spawn and no automatic conversion of `FAIL` into `PASS`.

A changed finding does not by itself prove the reviewer is moving the target. Compare its evidence
with the request and sources. Preserve source links and both criterion tiers; do not remove an
essential requirement merely to obtain approval. Unresolved safety or authorization constraints
still bound the affected actions, while ordinary review disagreement does not prohibit safe work.

A bounded input review can finish with recorded disagreement; that does not complete the user task.
Carry the real criteria and limitations through building, verification and independent output review.

## Where this node ends

The row below this one in the workflow table is `build-write`. It is reachable when the reviewer has
returned `PASS` **or** when two loops have run and the disagreement is recorded. After the second
review, build with the corrected criteria and real limitations; do not spawn a third input reviewer.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
loop: <how many input reviews ran>
did: <what changed - dropped, added, rewritten>
saw: <the reviewer's final verdict and the criterion count by tier>
gap: <any unresolved plan defect, or "none">
```

Append with `patch`, anchoring on the **previous record's ticked line** — `- [x] <n> <name>`, which appears
once — rather than the file's last line. See `nodes/required/checkpoint/guide.md`.

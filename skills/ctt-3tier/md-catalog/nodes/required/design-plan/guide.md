# Design plan: write the criteria before building, in the shape that can be graded

> **Before you leave this node, append one block to the mission file at**
> `<the mission file you opened in row 1, beside the artifact>` — **the same
> file every node writes to, never a second one, and never a relative `mission/` path.** Anchor the
> `patch` on the previous record's ticked line — `- [x] <n> <name>`, which appears once. Full rule:
> `nodes/required/checkpoint/guide.md`.

## The first record sets the habit for the nine after it

This is row 1. Whatever shape you write here, the rest of the run copies — so the tick is not a
formality at this row, it is the template.

Measured, three ways a first row went wrong: one run wrote `## 1 design-plan` followed by `did:`/`saw:`/
`gap:` with no tick, and seven of the next nine rows came out as headings too; another wrote the heading
and then no record at all for row 2; a third ticked row 1 correctly and the remaining rows followed. The
first row is the only one where the format is still open.

**The first line of the record is `- [x] 1 design-plan`, and there is no `## 1 design-plan` heading
anywhere in the mission file.** A heading marks a section; a record is not a section, it is a line in a
ladder that gets counted.

## Write this block into the mission file first, exactly in this shape

Everything below this section is why each field matters. **The shape is not negotiable.** A plan written
as prose — `Tier 1: (1) visible subject, (2) coherent motion` — cannot be graded, because there is
nothing for a verdict to attach to.

```markdown
## Plan
outcome: <one sentence: what the user gets>
deliverables: <each file, with its form>

## Criteria
- id: <slug> | tier: 1 | from: <the research fact this rests on>
  statement: <one outcome, no "and" joining two>
  observable: <where a second party looks, and the threshold>
  relation_and_falsifier: <the relation, and the concrete failing instance>
  evidence: <what can be inspected afterwards>
- id: <slug> | tier: 2 | from: ...
  statement: ...
  observable: ...
  relation_and_falsifier: ...
  evidence: ...
```

Minimum: **3 Tier 1 and 2 Tier 2**, each id used once. A plan that reads well but does not parse into
`id: ... | tier: N` entries is a plan this run will not be graded against — the reviewer grades entries,
not paragraphs.

**Write the criteria under the `## Criteria` heading, and leave nothing between them.** The heading is
not a title for a section you will fill later; `## Criteria` followed directly by `## Research` is an
empty section, and the next node will append a second heading rather than fill the first.

**The `observable:` must look at the same parts the `relation_and_falsifier:` names.** This is the
quietest way a criterion passes an artifact that fails it, and it was measured. A criterion read:

> `observable: inspect <region> for <part A>, <part B>, <part C> and <part D>`
> `relation_and_falsifier: <A> and <B> are joined by <part E> and <part F>; ...`

The artifact carried a single stroke where `<part E>` belongs. The reviewer inspected exactly what
`observable:` listed — A, B, C and D — found all four, and graded `done`. The missing part was named only
in the field that decides failure, and nobody looks there to decide a pass.

**So: list in `observable:` every part whose absence would fail the criterion.** If `<part E>` appears in
the falsifier, `<part E>` appears in the observable, with what makes it countable — two runs, upper and
lower, between the two ends it joins. A part named only in the falsifier is a part the grader will not
look for.

**A count of parts passes an artifact where the parts go nowhere.** `observable:` is where the grader
looks, and if it says *inspect for A, B, C and D* the grader counts A, B, C and D and stops. Presence is
not the thing being claimed; the claim is that they work together.

Measured: a criterion's observable read *inspect rendered A, B, C and D*, its
falsifier read *<end 1> and <end 2> are joined by members*, and the drawn artifact had two parts
joined to the frame and **a third joined to nothing at all** — free-floating, with a stroke running out
to that orphan end. Four parts present, counted, `done`.
The relation the criterion was actually about was absent and unexamined.

**So the observable states the relation and where its two ends are, not just the inventory.** Not
`A, B, C and D` but `every joint is closed: <end 1> meets <member> at a visible junction, <end 2> meets <member> at a
  visible junction`. And if the relation is a transmission,
name both ends and the runs between them: `<part E>` spans from the driving end to the driven end, and
every bend in it lands on a joint.

The test to apply when you write it: **read your `observable:` and ask what a grader holding a ruler could
mark wrong.** A list of nouns gives them nothing to mark. A junction, a span between two named points, a
countable run gives them something.

**At this node `from:` is a placeholder and it is allowed to be empty.** Filling it here would mean claiming
research you have not done: the next node is what opens sources. What matters now is that each criterion is
*governed by something other than the request's own vocabulary* — that the thing has the property the
sources will describe, not merely that the requester used the word. Write `from: pending` and move on; the
next node replaces every one of them, and a criterion still saying `pending` when the build starts is a
criterion whose research step was skipped.

The one `from:` you may fill now is a criterion about *what is delivered* — the file, its format, the
offline constraint, the notes that go with it. Those are settled by the request and need no source.


Select the workflow, read its guidance, then write the plan into the mission file **before** creating
any artifact. Map every mandatory request to a criterion; separate independent requirements rather
than hiding them in a broad "looks right" test.

**If you are reading this while already holding an artifact you built, stop.** The criteria are supposed
to exist before the artifact does, and a file written first has nothing to be graded against. Finish
the criteria, then go back and check the artifact against them.

The mission file already exists: it holds the workflow's rules and step ladder, copied in before row 1,
and the request in the user's own words. This node **adds** `## Criteria` to it. The file is the plan and
the checkpoint for the whole task; there is never a second one.

**Copy the workflow in if it is not there yet.** Some runs start at this node without a workflow file in
hand. If the mission file has no `## Rules` and no ladder, open the workflow you are walking and copy both
into the top of the file before writing any criterion. The plan is read at every later node; rules in the
plan are re-read ten times, rules left in a separate file are read once and remembered wrong.

## Write what you know — the next node tests it against the world

Write the criteria from your own understanding of the task. Do not wait for research and do not try to
sound authoritative: this is the plan as you would make it, and its quality is measured by whether a
reviewer can grade each line.

The node after this one, `research-calibration`, goes and learns the subject with these criteria out of
sight — then comes back, holds them against what it found, and rewrites the ones that were too coarse,
wrong or missing. Every criterion will carry a `from:` naming the fact behind it by the time it leaves
that node.

That order is the point. A plan written **before** looking is one you can honestly correct and can show
where you were blind; a plan written after is one that already knows the answers and hides its own gaps.
So write your best guess now, and write down what you are unsure of — that doubt is what the research
node goes looking for first.

## Start from the user's own words, not from your taste

Before writing a Tier 1 line, re-read the request and list what the user's own words make mandatory. Those
are the floor — you may not drop, relax or silently reinterpret one. Criteria can be added later; they
are never quietly removed, and relaxing a required one is the user's decision, not yours.

**Every outcome in the request gets a criterion.** A document followed by a code edit, a report plus a
data export — additive work, unless the user offered alternatives. One routing label says where the run
begins; it is not the whole task. For a long list, keep a compact inventory and work in batches without
dropping items.

**A comparative or experiential goal is graded by a reader who goes and looks, not by a proxy number.**
"Better than what exists", "feels premium", "holds a viewer's attention" cannot be turned into an honest
count — there is no keyhole-window count for "better" — and inventing one measures something adjacent
while the requirement quietly leaves the plan. These become `kind: aim` criteria (template and rules in
output review): the reviewer searches for genuinely comparable work of the same kind, looks at it and at
this artifact, says where this one wins and where it loses, and scores 1-10. **Pass is 5.** The score is
judgment and judgment is the deliverable — the paragraph naming the dimensions matters more than the
number, because the paragraph is what the builder acts on.

Two rules that keep this honest:

- **Name where to look, never what to find.** The reviewer picks the comparables itself. A plan that
  embeds reference URLs or describes the winning answer has pre-graded the artifact.
- **`aim` is the residue, never the default.** If the thing can be counted, count it. A plan whose
  criteria are mostly `aim` has swapped measurement for opinion.

**And an `aim` is Tier 2, always.** It is scored, it is reported, and it never blocks — a comparative bar
can be raised forever, and a workflow one subjective criterion can stop forever is a workflow that stops.
Above 5 the builder may still choose another round to raise the score, which is encouraged when the
paragraph named something concrete; below 5 it is a visible deduction.

## Three tiers

- **Tier 1 - user outcome:** the core promise. At least one criterion must test it.
- **Tier 2 - quality bar:** measurable quality conditions. Include at least one.
- **Tier 3 - optional additions:** what the artifact would need to be genuinely usable, lawful and
  complete that the user did not ask for — proposed with its cost (time, size, risk, dependency), never
  assumed, and never blocking. This is where a literal reading of the request goes wrong: "build me a shop
  that takes payment" is satisfied by a demo and equally by something unlawful, and the difference lives
  entirely in Tier 3.

Tier 1 and Tier 2 are both committed criteria and both go to the reviewer. Their weight differs:

- **Tier 1 is required.** Every Tier 1 criterion must be marked `done` by the independent reviewer
  before the work can be delivered. One unmet Tier 1 means the run is not finished.
- **Tier 2 raises quality and is scored, not required.** An unmet Tier 2 criterion does not block
  delivery, but it costs points and must be reported as a deduction in the delivery. Write Tier 2
  criteria you actually intend to meet, so a deduction means something.
- **Tier 3 is a proposal**, never scored, never blocking.

## Every vague word must be replaced by a number, a name, or a place

A criterion is gradeable when a reviewer can point at the artifact and say where it fails. Getting
there is mechanical, not a matter of writing well. For each criterion, run these five passes and
rewrite until every one comes out empty.

**Pass 1 — hunt the unbacked adjectives.** A judgement word is a defect **when nothing backs it**, not
because the word exists. *Good, clear, clean, coherent, natural, professional, readable, adequate,
polished* are all fine if the criterion then says what you check to decide it. They are worthless alone.

The rule is: **every judgement word must be followed by its test.** Examples of the difference:

| unbacked | backed |
|---|---|
| "the layout is clean" | "the layout is clean: no element overlaps another by > 2 px, and gaps within a group are within 10 % of each other" |
| "the code is coherent" | "the config parser and the CLI agree: every flag accepted by one is documented by the other" |
| "the prose is atmospheric" | — no test can follow this; rewrite it as a passage requirement |
| "the report is professional" | — rewrite as the structure and citation requirement you actually meant |

| the word | what you actually meant | write instead |
|---|---|---|
| recognizable | the named parts are present, in proportion | list every part with a count and a ratio: "<part> ≥ ⅓ of <reference>; <n> of <sub-part> per <unit>" |
| coherent / consistent | same period, visible change | "<group A> and <group B> share a <n> s cycle; samples at t=0 and t=<n/4> s differ inside <region>" |
| clean | no gap, no overlap | "no gap > <n> px at <junction>; nothing extends past <bound> by > <n> px" |
| readable | survives downscale | "at <smaller size> the <elements> stay distinguishable" |
| well composed | placed, not floating | "<element A> rests on <element B> with no gap; <element> occupies <n> % of <region>; nothing clipped by <bound>" |

**Pass 2 — name the parts, if the thing has parts.** A physical object, a diagram, an assembly, a
document with sections, a schema: these have components, and a component list with counts is gradeable.
A character, an argument, a chapter and a proof do not have parts to count — they have traits, premises,
beats, and claims. Do not force a component count onto a thing that has none; name what it does have
instead (the trait and where it shows, the premise and what it entails, the beat and what changes).

**Pass 3 — state the relation and where it is checked.** Objects sitting near each other satisfy
nothing. For every "X on/through/holding Y", write the contact and the place: "<part of A> overlaps
<part of B> by ≥ <n> px, checked at <location>, not at <nearby location>". A relation with no location
is how something floating passes an "attached" criterion.

**Pass 4 — name the observable a second party would use, and its threshold if it has one.** Do not
assume the observable is a number. What decides this depends on the medium:

| medium | the observable | threshold takes the form |
|---|---|---|
| image, layout, 3D scene | a region of the artifact, at a stated size | "≥ 4 px overlap", "≥ ⅓ of head length", "no gap > 2 px" |
| code, CLI, API | a command and its output or exit status | "exits 2", "returns 404", "prints the 3 expected lines" |
| data, workbook, ledger | a recomputation over named rows | "sum(debit) − sum(credit) = 0", "every id appears once" |
| procedure, experiment | a step, its condition, and its reading | "0–4 °C over 20 min", "discard above 8 °C" |
| prose, narrative | a passage and what it does or does not state | "never states <X>; shows it once in <scene>" |
| argument, report | a claim and its support | "each empirical claim cites a primary source with a date" |

Some of those carry a number and some cannot. **A number is not the requirement; a decidable
observable is.** "Every empirical claim cites a primary source with a date" is gradeable with no
threshold at all. "The prose is atmospheric" is not gradeable at any threshold. If you cannot name what
a second party would do to decide — look where, run what, recompute which rows, read which passage —
the criterion is not observable, and adding a number to it will not save it.

**Pass 5 — write the falsifier as a concrete failing instance.** Not "fails if not met" — describe the
actual result that should fail, in the medium's own terms: a rendering where the element floats above
instead of touching; a run where the command exits 0 on a missing argument; a voucher whose two sides
differ by 1; a passage that states outright what the criterion says is never stated; a step performed at
9 °C. If you cannot describe a failing instance at all, the criterion cannot fail, and it is not a
criterion. **The failing instance is whatever this medium produces — not always an image.**

### The same request, before and after — one row per medium

| before (unusable) | after (gradeable in this medium) |
|---|---|
| **image:** "the subject is doing the action" | "<part of subject> rests on <support> with no gap; <linked part> overlaps <target> by ≥ <n> px; <effector> contacts <interacting part> at t=0. An instance floating above or beside rather than acting on it fails." |
| **code:** "the tool handles bad input" | "`<cmd> --bogus` exits 2 and writes `usage: <cmd> <arg>` to stderr; `--bogus` does not appear in `--help`. A run that exits 0, or exits 1, fails; the expected status is 2 because 1 means an internal error in this CLI." |
| **fiction:** "the scene shows the betrayal without saying it" | "the word 'betray' and its synonyms do not appear in the scene; the betrayal is shown once, between paragraphs <n> and <n+1>, through <the concrete detail>. A scene that names the act, or a scene where the detail appears twice, fails." |
| **report:** "the report is well sourced" | "every empirical claim in sections <a>–<c> carries an inline citation to a primary source with a date; a paragraph of empirical claims with no citation fails; a citation to a secondary summary alone fails." |
| **workbook:** "the ledger is correct" | "for every voucher group, sum(debit) − sum(credit) = 0; every account code appears in the chart of accounts; unmapped legacy codes resolve to 1388 and are listed in the mapping sheet. One group off by any amount fails." |
| **procedure:** "the step is safe" | "the reagent is added at 0–4 °C over 20 min; if the reading exceeds 8 °C the batch is discarded, not cooled and continued. A step with no discard condition fails." |

Note what happened: each row grew and named what a second party would do to decide. That is the work. A
plan whose criteria are shorter than the rows on the right has not been done yet.

### Count them before you write them down

Minimum size for a real plan: **at least three Tier 1 criteria**, each naming a distinct outcome, and
**at least two Tier 2 criteria**, each naming a distinct quality dimension. Fewer than that and the
brief was not walked clause by clause. Ten Tier 1 criteria that all say "it looks right, differently
worded" is not ten criteria — it is one, repeated.

## A criterion that cannot fail is not a criterion

Write criteria a reviewer can grade against the artifact. The test for each one: **could someone look
at the finished work and name a specific, concrete way this fails?** If not, it is decoration and must
be rewritten.

| unusable | gradeable |
|---|---|
| "it works" | "`<cmd> <valid input>` exits 0 and its stdout parses as JSON with keys <a>, <b>; `--bad` exits 2" |
| "the data is correct" | "row count matches the source file; every id appears once; the two totals agree to the cent" |
| "the writing is good" | "no scene states its own theme; each of the <n> scenes changes something between its first and last line" |
| "it looks right" | "<element> occupies <n> % of the frame; all <n> items sit on one baseline; nothing clipped" |

Specific criteria are longer than vague ones. That is the cost, and the reviewer will rewrite vague ones
or drop them — so writing them vague costs a review round and gains nothing.

Two structural rules the input review enforces:

- **Each `id` appears exactly once.** The same id at two tiers is one criterion whose second tier is
  silently lost.
- **Both tiers are non-empty.** Tier 1 is the outcome; Tier 2 is the quality bar.

## Canonical criterion schema

Use exactly these six field names for every criterion: `id`, `tier`, `statement`, `observable`,
`relation_and_falsifier`, `evidence`. An `aim` criterion adds two more — `kind: aim` and `pass: >= 5/10`
— and replaces `observable` with `method: <where to look and how to compare>`.

- `id`: stable slug used by reviewers.
- `tier`: `1`, `2`, or `3`.
- `kind`: omit for a counted criterion; `aim` for a goal graded by a reader against comparable work.
- `statement`: one outcome, not multiple joined outcomes.
- `observable`: where and how to decide pass/fail, with a concrete threshold where applicable.
- `relation_and_falsifier`: name required connections and the plausible wrong result that disproves
  the criterion. For criteria without a relation, still state a falsifier.
- `evidence`: the file, view, measurement, or output a second party can inspect.

A criterion must be observable and falsifiable. Replace vague adjectives with visible features or
values. For any "X acts on Y" requirement, name both parts, their relation, and where their contact is
checked: <A> touches <B>, and floating above it fails. Treat contact, containment, sequence,
continuity and alignment as relations. Every mandatory request maps to a criterion; split distinct
outcomes into separate IDs.

## Write the mission file

Create the mission file at its absolute path — not a relative `mission/` beside whatever directory
you happen to be in:

```
<the mission file you opened in row 1, beside the artifact>
```

`<mission-id>` is the id given to this run at intake. This is the only plan and the only checkpoint for
the task; there is never a second file.

**This section does not restate the shape — the shape is at the top of this guide, and there is exactly
one of it.** You have already written `## Criteria` by now if you followed that section. If you have not,
go back up and write it there; a second template here would drift from the first, and the two would
disagree inside the same file about whether a criterion carries `from:`.

Then read it back and confirm before going on. Each line here is a check you run on your own text, and
a criterion that fails one is rewritten, not kept:

- **No judgement word stands unbacked.** *Good, clean, coherent, natural* are allowed when the
  criterion states the test that follows them; a judgement word with no test after it is rewritten.
- **Every thing that has components lists them with counts.** Objects, assemblies, schemas, sections.
  Things that do not have components — a character, an argument, a beat — are described by what they
  actually have instead of a forced part count.
- **Every relation names a place.** For each "X on Y", the criterion says where the contact is checked
  and what gap or overlap proves it.
- **Every criterion names the observable a second party would use** — look where, run what, recompute
  which rows, read which passage — and its threshold if the medium has one. A number is not required;
  a decidable observable is.
- **Every falsifier is a concrete failing instance in this medium** — a rendering, an exit status, a
  non-balancing group, a passage that says the forbidden thing, a step run out of range. Not always an
  image.
- **At least 3 Tier 1 and at least 2 Tier 2**, each distinct — no two criteria that a single
  observation would settle together.
- **No id appears twice**, and both tiers are present.
- **No criterion is two outcomes joined by "and".** Split it.

Every mandatory statement in the request maps to a criterion. If a clause of the request has no criterion,
the plan is incomplete regardless of how good the criteria are.

Repair the file if any of those fail. `write_file` refuses to overwrite a file it has not just read, so
when repairing, read it first and write the corrected whole; do not append a correction below a wrong
criterion and leave both standing.

## Checkpoint before you leave this node

Append one ticked line to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: wrote <n> Tier 1 and <n> Tier 2 criteria from the request, before any artifact existed
saw: every criterion has an observable and a falsifier naming a concrete failing case
gap: unsourced until research-calibration runs
```

Take the number and name from the workflow's node table; the same node sits at a different number in
different workflows. Append with `patch`, anchoring on the **previous record's ticked line** — never the
file's last line.

Do not edit the unticked ladder at the top of the file. That ladder is the plan; progress lives in the body.

## After this node

The plan goes at the **top** of the file. Every later node appends its block **below** it, in node
order, so the file reads as: what was planned, then what was done about it, in sequence. Never insert a
later block above the plan, and never rewrite the plan to describe work that has not happened yet.

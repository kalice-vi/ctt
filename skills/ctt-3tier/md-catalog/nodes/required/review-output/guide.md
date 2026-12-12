# Output review: look first, then grade, then repair — an independent reviewer, looping until Tier 1 is done

> **Before you leave this node, append one block to the mission file at**
> `<the mission file you opened in row 1, beside the artifact>` — **the same
> file every node writes to, never a second one, and never a relative `mission/` path.** Anchor the
> `patch` on the previous record's ticked line — `- [x] <n> <name>`, which appears once. Full rule:
> `nodes/required/checkpoint/guide.md`.

## You never grade your own work

**You are the builder. You do not grade.** Every verdict in this node comes from a sub-agent spawned
with `delegate_task`, and that sub-agent is the only opinion that counts. Your own inspection, your own
tests, your own reading of the file — none of it is a grade. It is what you did, not what an independent
reader concluded.

This is not a formality. A run that certifies its own artifact is the failure this node exists to
remove.

## The order is the mechanism: look, then grade, then add

The criteria were written before anyone had seen the result. So they encode what the plan *expected* to
get wrong, and everything else — the wrong value, the missing relation, the absent depth — is invisible
to them by construction.

A reviewer handed the criteria first will grade them and stop. The review becomes a confirmation
exercise that returns `done` on a bad artifact, and the defects live on in the delivery.

**So the criteria are not shown until the reviewer has already said, in writing, what is wrong.**

Three phases, this order, one reply:

```
PHASE A   look at the artifact with no criteria in mind.
          what is factually wrong · what this kind always has and this lacks · what is flat
PHASE B   now compare against the criteria. grade each, with where you saw it.
PHASE C   rounds 1-2 only: propose a criterion for any phase-A defect that none covers
```

The JSON keys come back in that order, so a reviewer that skipped phase A has an empty `defects` list
next to a wall of `done` — the failure mode, visible at a glance.

## Phase A — what to look for, with the criteria out of sight

Four classes. They are not about a particular subject; they are the shapes a plan goes blind to.

**1. It contradicts the world it claims to describe.**
A part the thing does not have. A value wrong for the reference. A structure that could not hold what it
is drawn holding. Two elements that cannot both be true at once. Something labelled wrong. A step that
cannot be performed in the order shown. *Does every element belong to the thing being depicted, and is it
the right one?*

**2. The parts are there but the relation between them is not.**
Nothing joins them: a component beside the assembly instead of mounted in it, a figure next to the
object instead of acting on it, a driver that does not move when the thing it drives does, a step that
assumes an output no earlier step produced, a figure never reconciled with its total. *For every pair
that should touch, hold, follow, contain or sum — is that relation visible, and where?*

**3. The kind's furniture is missing.**
Work of a given kind carries things nobody asks for because they are always there. A narrative scene has
a place, not just players. A finished illustration has ground, depth and light. A procedure has a check
per step and a failure condition. A table has units and a source. A UI has loading and error states. A
chart has axes. *What does finished work of this kind always contain that this does not?*

**4. It is present but flat.**
One depth plane where there should be several. A background that stops. No hierarchy of weight, scale or
attention, so nothing reads as foreground. Uniform detail everywhere. *Squint: is there a foreground, or
is everything the same distance away?*

Phase A is written **before** the criteria are consulted. That is not a formality — a reviewer that
reads the criteria first describes the artifact in the criteria's own vocabulary and never sees the rest.

## Phase B — now grade, against what you actually saw

For each criterion: `done` or `not_done`, and for `not_done` the specific defect and where it is. Two
scoring rules, and they differ:

- **Tier 1 — required.** A Tier 1 criterion not marked `done` is a failure of this node. The loop
  continues until every Tier 1 is `done`.
- **Tier 2 — encouraged, scored, not blocking.** An unmet Tier 2 does not keep the loop running, but it
  **costs points** and must be reported as a count. `done`/`not_done` per criterion is the score; an
  unmet Tier 2 is a visible deduction, never a silent one.

- **An `aim` criterion is graded 1–10, not `done`/`not_done`.** See below. It is scored, it is reported
  with its number, and it passes at 5 or above.

Tier 3 is optional decoration, never scored, never blocks.

## Some goals have no test, and a test is not what they need

A criterion can be written as a *count* — endpoints shared, elements per place, gaps in pixels — and those
are the strongest kind, because two people running the count agree. But some things a user actually wants
cannot be counted without destroying what they meant: *this should look better than comparable work that
exists*; *this should read as considered rather than assembled*; *this should feel like one place and not
a collage of parts*. There is no keyhole-window count for "better".

The temptation is to refuse those as ungradeable and quietly drop them, or to invent a proxy number that
measures something adjacent. Both lose the requirement. **They are gradeable, by a reader with tools and
judgment, and the grade is the artifact's value on a scale.** So they get their own form:

```
- id: <slug> | tier: 2 | kind: aim | pass: >= 5/10
  statement: this <artifact kind> holds up against the best <same kind> a person could find, rather than
             against the request's checklist alone
  method: find <n> genuinely comparable examples of the same kind and the same purpose using search and
          the browser; look at them and at this artifact; compare on <the dimensions that decide quality
          in this kind>; report what is better here, what is worse, and why, then score 1-10
  falsified_by: the artifact is placed beside the comparables and reads as the weakest of them, or the
                reviewer cannot state a single dimension on which it wins
```

Rules for an `aim` criterion, and they matter more than the template:

- **It names where to look, not what to find.** The reviewer finds the comparables itself, in the real
  world, at the time of review. Do not embed URLs, do not pre-pick the reference set, do not describe the
  winning answer — a reviewer handed the answer grades the answer.
- **The reviewer must actually go and look.** `kind: aim` without a tool call behind it is an opinion
  dressed as a review. The method field names the tool for a reason: search, then look at the images or
  the pages, then compare. A score with no comparables fetched is `not_done` regardless of the number.
- **The score is judgment, and judgment is the deliverable.** Do not demand a formula. A reviewer who
  writes *better on <dimension A>, worse on <dimension B>, still weak at <dimension C> — 6/10* has done
  the job exactly. The paragraph matters more than the number, because the paragraph is what the builder
  can act on.
- **5 is the pass, and 5 is not "fine".** 5 means it stands with the comparables. Below 5 means a reader
  who went and looked came back unimpressed, which is the whole point of asking. 9–10 is reserved for
  work that would be published as-is.
- **Above 5 does not stop the loop, and the builder may still choose to improve.** An `aim` at 6/10 is a
  pass. The main model may take the paragraph and raise the score with another round — that is encouraged,
  because the paragraph usually names something concrete — or it may accept the 6 and move on, because
  the requirement has been met. What it may not do is ignore the paragraph and re-submit unchanged.
- **A sub-5 `aim` is a deduction, not a wall.** Like every Tier 2, it costs points and gets reported. It
  never blocks delivery, because a comparative bar can be raised forever and a workflow that can be
  stopped forever by one subjective criterion is a workflow that stops.

**Never let an `aim` replace a count that exists.** If the thing can be counted, count it; `aim` is for
the residue that cannot be. A plan full of `aim` criteria has replaced measurement with opinion, which is
a worse failure than the one this section fixes.

## The prompt — same text every iteration except the round number

Send this exact goal each time. Do not paraphrase it between loops, do not add hints about what you just
fixed, and do not tell the reviewer what you expect it to find:

```
You are an independent reviewer of finished work, not the builder.
You have no CTT tools and need none. Do not call tool_search, tool_describe, or terminal; do not list a
directory. You may call read_file on the artifact and vision_analyze on the attached render.

Answer in three phases, IN THIS ORDER, in one reply.

PHASE A - before you read the criteria at all.
Look at the work the way a person receiving it would. List every defect you can see, in these four
classes. Say "none found" for a class where you genuinely see nothing:
1. Contradicts the world it depicts - a part the thing does not have, a wrong value, a structure that
   could not work, two elements that cannot both be true.
2. Parts present but the relation between them missing - not mounted, not joined, a driver that does
   not drive, a step that assumes what an earlier step never produced, a figure not reconciled.
3. Genre furniture absent - what finished work of this kind always carries that this does not.
4. Present but flat - one depth plane, no hierarchy, no foreground, no background.
For each defect state WHERE: coordinates, a named region, or the exact quoted text. A defect with no
location cannot be fixed.

PHASE B - now read the criteria and grade them.
For each criterion: "done" if the artifact genuinely satisfies it, or "not_done" with the specific
defect and where you saw it. Do not lower a grade because phase A already reported the defect; do not
raise one because the rest of the work is good.

Grade the artifact against the criterion's own words, including its falsifier. If the criterion says the
thing must have a property and the artifact has an impression of it, that is "not_done" - do not grade it
"done" and then describe the shortfall in your evidence. Words like schematic, stylised, implied,
suggested, simplified, loose, abstract, or "reads as" describe a failing instance; they do not convert one
into a pass. If you find yourself writing one of them inside a "done" verdict, the verdict is wrong.

PHASE C - criteria the plan omitted.
Review round: <n>. If n <= 2, propose a full criterion for any phase-A defect no existing criterion
covers. If n >= 3 the set is frozen: report the defect instead of proposing a criterion.

Return only this JSON, keys in this order:
{"defects":[{"class":"contradiction|relation|furniture|flat","what":"...","where":"...","covered_by":"<criterion id or none>"}],
 "grades":[{"id":"...","tier":"1|2","verdict":"done|not_done","defect":"...","evidence":"..."}],
 "tier2_score":"<done> of <total>",
 "added":[{"id":"...","tier":"1|2","statement":"...","observable":"...","relation_and_falsifier":"...","evidence":"...","why":"<the phase-A defect and where>"}],
 "notes":"..."}

Artifact: <path>   Render: <attached>
Criteria (verbatim, for phase B only): <paste every Tier 1 and Tier 2 criterion with all its fields>
Brief (verbatim): <paste the user's request>
```

Rules that decide whether the review is worth anything:

- **Attach the render as an image** (`images=[<png>]` on the `delegate_task` call). A path written into
  the goal is a string rather than a picture, and a reviewer handed a path has returned `unverified` on
  every visual criterion.
- **Never say "do not grade".** State instead: it does not write into the plan, it returns verdicts in
  its reply. Reviewers told "must not grade" have answered *"no output-reviewer interface available"*
  and abstained.
- **Give it nothing else** — no `tool_search`, no `terminal`, no directory listing. Measured: one
  reviewer spent 285 seconds looking for a way in and 7 seconds reviewing.
- **No steering.** Each loop gets the identical prompt, except the round number in phase C. Telling it
  "I fixed the feet" is how a reviewer comes back with what you told it to find.

## Using phase A's findings

- `covered_by` naming a criterion forces that criterion to `not_done` in phase B. If the reviewer
  contradicts itself — a defect a criterion plainly covers, yet that criterion graded `done` — the grade
  is wrong and the defect is right.
- `covered_by: "none"` is the valuable one: the criteria had a hole. In rounds 1 and 2 it becomes a
  phase-C addition. From round 3 it is reported in the delivery as a known limitation, and `level-up`
  returns to it.

An empty `defects` list on round 1 means either the work is excellent or the reviewer is not looking.
Check which yourself; if you see something it missed, fix the artifact this round rather than arguing
with the reviewer.

## A repair may be a rewrite of a whole layer, and sometimes must be

Most findings are additive: a value is wrong, a case is missing, a detail is off by a little. Those get
a local patch. Some findings are not — the reviewer is telling you the *construction* is wrong, and
patching it locally cannot produce the thing they asked for.

Telling them apart is mechanical. Read the finding for a word about a **join, a seam, a junction, a
transition, a boundary between parts, or where one thing meets another**: a reader who names one of
those is looking at the place where two of your parts come together. If the finding names a join, the
repair is not to cover it, not to smooth over it, and not to adjust where the parts end — **it is to
rebuild those parts as one part.** A seam that exists because your structure has many parts cannot be
repaired by touching the parts.

The same holds for any finding that is really about *how the artifact is made*: repeated too many
times, assembled from separate pieces, stitched, tiled, stamped, restated. Adding something on top is a
repair that cannot succeed, and it makes the next round worse by adding to the pile.

**Measure it before and after, with the right count.** Counting the fragments inside one part is not
the measurement — that count can be perfect while the artifact still reads as separate pieces, because
every separate part is its own part however long each one is. Count **the parts that carry the visible
through-line, and compare that to the number of through-lines the artifact has.** Fourteen parts for
five through-lines is an artifact assembled from pieces, and it will have fourteen joins. The target is
one part per through-line where the structure allows, and where it genuinely branches, the branch is a
decision you make on purpose rather than a place two ends happen to meet.

Measured, on one artifact: a repair pass rewrote a through-line from 52 parts into 14, one part each,
cut the content-bearing containers from 27 to 12, and left the reader's verdict at *"distinct pieces
protruding outward, with visible seams and overlaps where the branches meet the trunk"*. The count of
fragments said finished; the count of parts said fourteen joins; the artifact was unchanged in the only
way that was being judged.

So when a join is named: rebuild the layer, then re-read or re-render the rebuilt artifact and look at
it again. Do not report the repair as done on the strength of the part count going down.

## When the reviewer cannot run — you do not skip the grade

Every run eventually meets this: `delegate_task` fails, `vision_analyze` cannot open the render, the
sub-agent returns nothing usable, or the round budget is gone. **A tool that failed is not a review that
passed**, and it is not a review that did not happen either.

Measured, this is how a bad artifact got delivered. One round wrote its own `review-output` block as:

> *"no independent artifact output review possible after browser failure"*
> *"Tier 1 visual criteria not independently graded"*

and delivered anyway. The artifact was missing the connection between two parts its subject cannot work
without, one component stopped short of the part it was supposed to meet, and a third never reached what
it was meant to hold — three defects its own Tier 1 criteria named. The criteria were right; the grade was
simply never taken, and the absence of a grade was recorded as if it were an explanation.

So when the reviewer path breaks, this is the order, and none of these steps is optional:

**1. Fix the reviewer before you work around it.** Most failures are in what you passed, not in the tool:
an image not attached (`images=[<png>]` on the call) so the reviewer had a path instead of a picture; a
goal that asked it to list files or search; a sub-agent spawned with tools it was told not to use. Check
the call against the rules above and retry once. A retry that costs one call is cheaper than a delivery
with no grade.

**2. If it still cannot run, grade it yourself — and label it.** Open the artifact at its real size, look
at it with the same four phase-A classes, and grade each criterion against what you can see. Write
`self-graded, not independent` in the block, in those words. A self-grade is worth less than an
independent one; it is worth far more than none, because the defects you can name are still named, and
`level-up` can return to the ones you could not.

**3. An ungraded Tier 1 is not a passed Tier 1.** This is the rule the failed round broke. If you cannot
grade a Tier 1 criterion at all — not independently, not yourself, because the artifact cannot be
rendered or opened — then that criterion is `unverified`, the run is **not** complete, and the delivery
says so in the first line rather than the last. `unverified` is an honest state. `done` without a grade is
a false one.

**4. Say which path was taken, in the block.** Three outcomes, three different `saw:` lines — these show the
line only, not a whole record:

```markdown
- [x] <n> review-output
loop: 2
did: round 1 phase A found the two parts drawn apart; rebuilt the connection and re-rendered
saw: round 2 independent - T1 3/3 done; T2 5/6
gap: none
```

```markdown
saw: round 2 self-graded after delegate_task returned nothing twice - T1 3/3 by my own inspection
gap: not independent; a second reader has not seen this artifact
```

```markdown
saw: render failed, artifact could not be opened
gap: T1 3/3 unverified - this run is not complete
```

A reader of the mission file has to be able to tell those three apart without inferring anything.

**5. Do not let the failure travel into the delivery.** The delivery inherits whatever this block says:
`self-graded` goes into the delivery text in the reader's own words, and `unverified` on a Tier 1 means
the delivery opens with what is missing. What is forbidden is the fourth outcome — a delivery that reads
as complete while the block quietly says the grade never happened.

## The loop

```
1. spawn reviewer (prompt above, current artifact, current render, round n)
2. read defects (phase A), then grades (phase B), then additions (phase C)
3. every Tier 1 done?  -> yes: record, this node is complete
                      -> no:  take the defects it named, go back to build-write, fix them
4. after fixing: spawn a NEW reviewer with THE SAME prompt, round n+1
5. repeat from 2
```

**Every iteration is a new `delegate_task` with a new reviewer.** Never reuse an earlier `done` as
evidence that the fix kept it done — the artifact changed, so the grade is stale. Never let a later
review inherit an earlier pass.

There is no iteration cap that lets you stop early with a failed Tier 1. If a Tier 1 criterion cannot
be met, the run is not finished: say which criterion, say what you tried, and deliver nothing as
passed. **"Could not be met" and "was never graded" are the same verdict here** — both are not `done`,
and neither opens the row below.

**But a round closes on a verdict about the whole artifact, and after the second round remaining
findings become residuals.** A round is one reviewer, one artifact, one verdict — not one narrow
question. Measured: a run spent fifteen `delegate_task` calls on review, eleven of them separate narrow
questions ("inspect the PNG for the three prior repairs", "verify the stream is below the bridge deck",
"can a player trace a route into the merchant opening"), each answered with something new to check. The
artifact it produced was the best of the set — and it stopped at row 7 with 2,395 s unspent, because
the loop had no closing condition and the rows that give a verdict on the whole — delivery, level-up,
audit — never began.

So:

- **Spawn a reviewer once per round, with the whole criteria set and the whole artifact.** Do not split
  the exam into per-feature questions; a per-feature answer cites a per-feature defect, and there is
  always one more feature.
- **Round 3 onward is for Tier 1 blockers only.** A Tier 1 not `done` keeps the loop open, as before.
  A Tier 2 deduction, a cosmetic defect, or a fresh detail noticed late goes into `residual:` and into
  the delivery's Tier 2 line — it does not buy another round.
- **If you find yourself spawning a fifth reviewer, that is the signal that the previous four were
  asking too narrowly.** Stop, spawn one full-set reviewer, take its verdict, and advance.

Record the loop count and each reviewer's verdicts in the mission file, so the number of rounds is
visible rather than remembered:

```markdown
- [x] <n> review-output
loop: 2
did: round 1 phase A found <the missing relation>, phase B failed <two criteria>; rebuilt <the part>
saw: round 2 - T1 all done; T2 <x>/<y>; phase A reported <k> defects, all covered
gap: none on Tier 1; <y-x> Tier 2 deductions recorded
```

## After the loop: what you record

Only now, with the reviewer's final reply in hand, copy its verdicts into the plan and state the
results:

- Tier 1: each criterion's verdict and the reviewer's evidence.
- Tier 2: the score, written out — `4/6 done`, with the unmet ones named. This is the deduction and it
  stays visible in the delivery, not only in the mission file.

You are transcribing an independent judgement, not making one. If the reviewer said `not_done` and you
believed it was wrong, you may fix the artifact and re-review — you may not overwrite its verdict with
your own.

### Do not soften what comes back

Keep the reviewer's words when you write its findings into the mission file and the delivery. A defect
rewritten as "minor stylistic simplification" instead of the concrete thing that is missing defeats the
run that found it.

### And do not let the verdict soften the criterion

The same move happens one layer up, inside the grade, and it is harder to see because the words are the
reviewer's own. Measured: a criterion read

> `observable: inspect <between A and B> for a visible <path> with two runs`
> `relation_and_falsifier: <path> links <A> to <B>; omitted <path> or a <path> unrelated to them fails`

The artifact carried one dashed line and no second run. The verdict returned was `done (engagement is
schematic)` — the failing instance the criterion had named, re-described as a style.

**A criterion graded against a description of its own failure, in softened words, is not done.** When a
verdict contains one of *schematic, stylised, implied, suggested, abstract, simplified, loose, impression
of, reads as* and the criterion named the concrete thing, the verdict is `not_done` with a gap — the
reviewer has told you the thing is not there and added a word to make that acceptable.

Test it before you accept any `done`: **read the verdict's parenthetical, then read the criterion's
falsifier.** If the parenthetical describes the falsifier, the grade is wrong, not the artifact.

## The reviewer may add criteria — rounds 1 and 2 only

Additions are phase C, and they exist because a reviewer looking at the finished artifact sees things no
plan anticipated. It should be allowed to say so rather than being confined to a list written before
anyone knew what the work looked like.

**The limit: additions are accepted only in review rounds 1 and 2.** From round 3 the set is frozen —
otherwise every round invents requirements and the loop never converges. This is why the round number is
in the prompt: the same reviewer, in a later round, must not extend the exam.

When additions arrive, **write them into the plan before the next round**, with all six fields, and tell
the next reviewer they are part of the exam. A Tier 1 addition blocks delivery until `done`.

The bar for accepting one: it names a defect the reviewer saw, and where. "The style could be nicer" is
not an addition. "<specific element> is present in <one region> and absent in <another, comparable
region>, so <the thing> reads as lopsided" is.

Mark every late addition so the exam's growth is visible:

```markdown
- id: <slug> | tier: 2 | added_in: review round 1
```

A run that quietly grows its own exam between rounds is the failure this limit prevents. A run that adds
two real criteria in round 1 and then freezes is doing exactly what a reviewer is for.

## The reviewer's verdict is final — you do not overrule it

If the reviewer returns `not_done` on a criterion, that is the result. You may fix the artifact and
**spawn a new reviewer**; you may not decide the verdict was mistaken and carry on. These sentences
have been written by runs that did exactly that, and they are the failure this paragraph exists for:

- *"scope criterion remains not_done by independent reviewer; local paths are verified by file-write
  outputs in this run"* — you verified it, so the reviewer's verdict was overruled by the builder.
- *"reviewer lacked evidence, but the tool writes confirm the files"* — same thing, with the evidence
  you chose.

A reviewer that could not see something is not a reviewer that was wrong. If a criterion is
`not_done` because the reviewer could not establish it, the fix is to **make it establishable** — give
it the listing, the parse output, the second render — and re-review. Writing your own check in place
of its verdict is self-grading by another name.

## A Tier 2 deduction is a number in the delivery

Tier 2 does not block delivery, so a `not_done` there is a **deduction**, not a footnote. Record it as
a count and carry it into `delivery-emit`:

```
Tier 2: <x>/<y> done — not done: <id> (<reviewer's reason>)
```

Both halves are required: the score, and the named criterion with the reviewer's reason. "Tier 2
mostly met", or a `not_done` mentioned only as a disclosed limitation, is the deduction being hidden.
The delivery may proceed — that is the design — but it must say what it lost.

## Where this node ends

The row below this one in the workflow table is `delivery-emit`. That row is reachable only when every
Tier 1 criterion is `done` in the reviewer's own reply — or, where the reviewer could not run, `done` by a
self-grade that is labelled as one. Nothing else opens it: not a Tier 2 deduction, not a good render, not
an explanation of why the reviewer was mistaken, and not a note that the review could not be performed.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
loop: <how many review rounds ran>
did: <what changed, driven by which phase-A defect or which criterion>
saw: <final round's Tier 1 verdicts, Tier 2 score, and the phase-A defect count>
gap: <any unmet criterion, or "none">
```

Append with `patch`, anchoring on the **previous record's ticked line** — `- [x] <n> <name>`, which appears
once — rather than the file's last line. See `nodes/required/checkpoint/guide.md`.

# The loop, and where it is

The standing instruction, verbatim in intent:

> after the bench finishes, loop the procedure: spawn 10 sub-agent reviews (to surface every lingering
> defect) -> fix -> bench, until the goal is met. At most 20 loops.

So each loop is: **bench -> 10 independent defect reviews -> fix -> bench**, and the loop ends only when
the goal's four conditions hold or the count reaches 20.

## What counts as a defect, and what does not

A finding counts when it names a file and a line and says what goes wrong. "This could be cleaner",
"consider adding tests", and "the design might not scale" are not defects and are returned to the
reviewer. So is anything a gate already reports by itself - the loop exists to find what the gates and
the reviewers have both missed so far.

## The four conditions, as the loop's exit

1. the CTT artifacts are notably better than the other arms', on a blind review that cannot see which
   is which;
2. the three tiers ran, with an input reviewer and an output reviewer, both recorded;
3. no structural defects and no serious defects remain;
4. the CTT workflow itself was used to improve the speed and completeness of the work, and that run
   passed.

**Amended after a reader showed the loop could not close.** As first written, condition 4 was barred
until 1-3 held, while condition 1 requires CTT to beat the comparators - and the documented CTT arm
cannot finish inside its budget. The stated improvement that could change that result *was* condition 4.
The loop was waiting on its own precondition.

So condition 4 splits into two acts of different standing:

- **a bounded improvement experiment**, allowed at any point, whose result is a measurement and never a
  claim of completion - this is what lets condition 1 move at all;
- **the condition-4 pass**, which still waits for 1-3 and is still the only act that may claim the
  whole thing works.

A measurement may precede its precondition; a claim may not.

### Two gaps the loop itself had

A reader also found that the loop as written could not observe two of its own conditions:

- **condition 1** had no step that could produce its evidence. A blind panel is now a loop step, with
  the decision rule declared before it runs (`scripts/blind_review.py` writes it into the mapping).
- **condition 2** needs *three tiers* to have run, and the gates only settle Tier 1 verdicts. A tier is
  counted as run when its criteria appear with verdicts; Tier 2 and 3 evidence has to be recorded for
  the condition to be claimable, and no gate checks it yet - so it is checked by reading the record and
  saying so, which is weaker and is labelled as weaker.

## Loop log

Every loop appends a section: what the bench showed, what the ten reviews found, which findings were
accepted and fixed, which were rejected and why, and the commit that carries the fixes. A finding that
is rejected needs a reason with evidence, not a preference - and a finding that is accepted and not
fixed needs the same.

### Loop 1 - the first `cttskill` arm, and what it settled

`village-cttskill` finished in **277.39 s** with an 10,712 B artifact, and wrote both record files
itself, as the skill told it to:

```
walk.json        11 entries        tool_call_ids: 0 of 11
reviewers.json   input  reviewer "independent sub-agent"  delegation deleg_3219af78  criteria 0
                 output reviewer "independent sub-agent"  grades 3
```

and the gates read that:

```
pages      fail - 11 transitions carry no tool_call_id
tier1      fail - no input reviewer's criteria_review
reviewers  PASS - two separate reviewers, both with a resolvable delegation id
```

Put beside the plugin arm, which has run eleven times across six rounds:

| | plugin arm | skill arm |
|---|---|---|
| finishes inside the budget | never (all 1800 s, killed) | **277 s** |
| two independent reviewers, ids resolvable | never | **yes, first time** |
| pages with the call that read them | yes, when the walk is read from the mission store | no - page names only |
| an accepted criteria review | once (pelican r80, input PASS) | no |

Each approach gets a different half right and neither has both. The skill arm did the half the plugin
never managed - two real delegations - in a sixth of the time. What it lost is the half the plugin
records automatically: the call id behind each page, and the criteria the input review accepted.

That is a text defect, not an architecture defect, and it is the exact shape of fix this loop exists
to make: the SKILL.md already says to record the id and to paste the criteria review, and the arm
recorded page names and an empty review. Vague-followed instructions are the defect.

### Loop 1 - closed, two fixes

Round 81, six arms, same round:

| arm | secs | artifact | pages | tier1 | reviewers |
|---|---|---|---|---|---|
| village-cttskill | 277.39 | 10,712 B | fail | fail | **PASS** |
| harbour-cttskill | 288.72 | 9,897 B | fail | fail | **PASS** |
| pelican-cttskill | 267.85 | 3,860 B | fail | fail | fail |
| village-none | 166.25 | 11,564 B | fail | fail | fail |
| harbour-none | 160.85 | 8,252 B | fail | fail | fail |
| pelican-none | 60.28 | 4,224 B | fail | fail | fail |

Two fixes, both of them defects found by measuring rather than by reading:

1. **A false pass in my own `tier1` gate.** It looked for the literal string "failed", and
   harbour-cttskill's reviewer wrote "not met" - so the gate reported `all 5 Tier 1 criteria carry a
   met verdict` while two of the five said "not met" in the same file. It certified an artifact its own
   reviewer had marked not met. Now only one word passes and every other word is refused by name,
   including unrecognised ones, with two tests pinning it. This is the single most serious defect found
   so far and it was in the instrument, not in the arms.

2. **The skill's record rules were vague and were obeyed vaguely.** All eleven pages were written
   without call ids (eleven entries, zero ids), and two of three arms left `criteria_review` empty
   after spawning the criteria reviewer. SKILL.md now carries an example with a real id, says that
   eleven entries without ids count as zero, and ends with four questions to answer before stopping.

### Loop 2 - running

Round 82 (`proc_17bf5dcba5a8`) reruns the same six arms with the tightened skill. The prediction to
test: `pages` should turn green on the skill arms if the defect really was the instruction rather than
the architecture. If it does not, the next loop's question is different - whether a text instruction can
produce a call id at all in that harness.


### Loop 2 - the hypothesis was falsified, and the real defect found

Round 82 ran the tightened skill. It got *worse*, and the arm explained why in its own words:

> tool output does not provide the required read-call IDs, and independent reviewer records were not
> created. Treat this as an honest process gap, not a completed CTT gate.

```
r82 village-cttskill   95.0 s   5,297 B   walk.json {"read": []}   reviewers.json both null
r82 harbour-cttskill  106.2 s   5,498 B   same shape
r81 village-cttskill  277.4 s  10,712 B   eleven page names, no ids; two real delegations
```

Its stdout contains no `call_` string at all. So the id it was asked to cite never reaches it, and
round 81's page-name-only walk was not vagueness obeyed vaguely - it was the best record available
when the evidence is invisible.

That is also the one place the plugin arm has always been ahead: the runtime captures call ids
internally. `pages` was measuring a capability of the harness, not of the arm.

The fix is to accept evidence the arm can produce and the gate can check: per page, either the call id
or the **sha256 of the guide read**. The gate hashes the shipped guide itself, so a wrong digest is
refused and an absent one still fails. Three tests pin all three outcomes.

### Loop 3 - running

Round 83 (`proc_` below) reruns the six arms. The prediction: `pages` turns green on the skill arms,
because the evidence they were failing to produce is now something they can produce.

If it does, the remaining gap to condition 2 is the output review's shape - a verdict per Tier 1
criterion costed against the criteria the input review accepted.


### Loop 3 - the digest rule works, and I broke two pages myself

```
r83 harbour-cttskill  293.6 s   6,102 B   walk 11/11 with evidence   reviewers PASS
r83 pelican-cttskill  263.4 s   4,155 B   walk 11/11 with evidence   reviewers PASS
r83 village-cttskill  154.0 s  10,305 B   no records written at all
r83 *-none            59.9-157.4 s        no records, as expected
```

**`reviewers` passed on a skill arm for the first time.** Two arms wrote eleven walk entries, every one
carrying evidence, and two reviewers with distinct resolvable delegations - the shape the gate asks
for, produced by text alone.

`pages` failed on three to four pages, and the reason was mine, not theirs. Twenty-one of the
twenty-three pages were byte-identical between the skill's copies and the catalogue, and the arms'
digests matched those. Exactly two - `review-output` and `delivery-emit` - differed: I had edited them
in `md-catalog` while this round was running and had not updated `skill-pipeline/ctt-pipeline/
references`. The arms hashed the bytes they had; the gate hashed the bytes it has; both were honest
and they disagreed.

That is the "change the guidance, open a new round" rule broken by the person who keeps quoting it.
Fixed at the root rather than by hand: `scripts/sync_skill_references.py` now derives the skill's
copies from the catalogue in one direction and refuses to run if a reference has no page to come from,
so the two cannot drift without it being a deliberate act. Twenty-two of twenty-two identical after it
ran; it exits non-zero when they are not.

Two arm-level observations, neither a gate defect:

- `village-cttskill` wrote no records at all while its two siblings did. Same brief, same skill, same
  model - so this is variance in the arm, and it is the third time an individual arm has simply not
  produced the record. It is worth watching, not worth a fix yet.
- `pelican-cttskill` accepted 96 criteria and `harbour-cttskill` accepted none. The input brief now
  asks for the accepted set; the arms are not yet using it well. That is the next thing to look at.

### Loop 4 - running

Round 84 reruns the six arms with the references in step. The prediction: `pages` turns green on the
arms that write records, leaving `tier1` - which is now a real question about the artifact rather than
about the recording of it.


### Loop 4 - the arms were graded against a request they wrote

Round 84 was worse than round 83 on every arm, and one of them explains why:

> I haven't created the illustration. The requested directory contains an existing `BRIEF.md`, but the
> CTT pipeline requires writing `brief.md` before proceeding; on this Windows directory, that name
> collides with `BRIEF.md`, and the write was refused... Please confirm whether I may replace or rename
> the existing `BRIEF.md`.

The skill's own authority page told it to write `brief.md` into the mission folder. The bench had put
its request there as `BRIEF.md`. The filesystem is case-insensitive, so the two names are one name, and
`write_file` - seeing a file it had not read - refused. That arm then stopped and asked permission it
could never receive.

Then I checked the others, and found something worse: **three arms had already replaced their own
`BRIEF.md`.**

```
r83 harbour-cttskill   4,122 B   canonical 3,517 B   paraphrased, constraints added
r83 pelican-cttskill   1,841 B   canonical 1,421 B   paraphrased
r84 village-cttskill     614 B   canonical 1,353 B   shortened to one line
```

So for two rounds a subset of the arms were being graded against a paper they wrote. Every bench number
from r83 and r84 involving those arms measures the arm's paraphrase as much as its work - which is not
an artifact defect, it is the measurement losing its control.

Two fixes, at two levels, because one of them alone would not have caught it:

- `authority/guide.md` now says write to `mission/brief.md`, a subdirectory, and says plainly that an
  existing `BRIEF.md` **is the request** and must not be replaced, with the reason (case-insensitive
  filesystem) and the measurement behind it. Then it says what to do instead.
- `run_arm.py` hashes `BRIEF.md` before the run and compares after. A change is recorded as a
  receipt mismatch and `request_intact` carries both digests. The arm's own word is not the evidence.

The lesson generalises: a gate that only reads what the arm writes can be satisfied by an arm that
writes a different world. The bench has to control the inputs it hands over, not just collect the
outputs it gets back.


### Loop 6 - the architecture runs, and the artifacts are honestly not finished

```
r86 arm               pages  reviewers  tier1
village-cttskill      PASS   PASS       1 criterion not met (C6)
harbour-cttskill      PASS   PASS       3 failed (3, 5, 6)
pelican-cttskill      PASS   PASS       8 unverified
```

All three arms walked eleven pages with evidence, spawned two distinct reviewers, recorded a settled
criteria set, and returned a verdict per criterion. `pages` and `reviewers` pass on all three for the
first time, and `tier1` fails on all three - honestly, because the reviewer looked at the artifact and
said so. That is condition 2's architecture and condition 3's instrument behaving.

Two defects found on the way, both mine:

- the pasted brief asked for `accepted` and the gate read `criteria`, so the gate told three arms that
  had done the criteria review that they had not. `criteria` is canonical now, `accepted` is accepted
  as an alias, and a test pins both.
- `brief_hash_before` was never actually inserted by my earlier patch (the anchor did not match), so
  every skill arm in round 85 ran to completion and then crashed writing its receipt.

### The blind panel, round 86

`blind_review.py` was rebuilt to be able to answer the question it exists for: every artifact rendered
by one headless Chrome at one size (six of six), packages holding the artifact and its render and
nothing else, the mapping in a sibling directory, and the decision rule written into that mapping
before the review runs:

> ranked first by at least 7 of the 10 reviewers, and a mean requirements lead of at least 1.0 over the
> next best arm - because a plurality can be luck with ten reviewers and a margin can be one generous
> reviewer.

Ten independent reviewers, each seeing all six packages, no arm names anywhere in what they were given.
`tally_blind.py` applies the rule from the mapping file, so it cannot be adjusted to fit the answers;
it was tested against a synthetic 5-of-10 result and refused it, which is the behaviour that matters.


### The blind panel, first result: condition 1 is NOT met

Ten reviewers, six packages rendered by one renderer, the rule declared before they ran.

```
topic     CTT firsts   CTT requirements   rival   lead    verdict
village     7 / 10          4.10           4.00   +0.10   not established
harbour     4 / 10          3.80           3.80   +0.00   not established
pelican     8 / 10          3.20           2.60   +0.60   not established
```

CTT wins the plurality on two topics and loses one outright, and nowhere does it lead by the margin the
rule requires. **Condition 1 is not met, and the honest statement is that CTT's artifacts are preferred
a little more often and are not notably better.**

Two things the panel itself got wrong, both my design:

1. I gave it stills and told it to judge the picture, on a brief that asks for animation. Two reviewers
   then reported that an artifact had no animation when it does animate, and one of those claims
   decided a ranking. A still cannot answer a brief about motion.
2. Worse, the reverse: `harbour-none` defines five `@keyframes` and **nothing moves** - three stills at
   0.1 s, 1.5 s and 3 s are byte-identical. A reviewer that read the source believed the animation and
   one that looked at the picture did not; the picture was right. Presence of a keyframe block is not
   animation.

`blind_review.py` now captures three stills at advancing virtual time, so the next panel can see what
moves, and the goal tells the reviewer to compare them rather than to guess.

### The real defect round 86 exposed

All three arms ran the entire architecture and then **stopped after one review**. Their verdicts were
honest - 1 not met, 3 failed, 8 unverified - and the artifacts were the first draft. The skill had no
repair loop: it asked for a review and a record, not for the second pass the review implies.

That is the difference between a system that reports quality and a system that produces it, and it is
now written into the skill as a numbered loop: take every verdict that is not `met`, fix what it names,
re-run the output review as a new delegation, stop at all-`met` or when a criterion is unreachable and
say which, up to three loops.


### The same artifacts, judged with motion visible: two topics flip

The first panel judged stills. Re-running it with three stills captured at 0.1 s, 1.5 s and 3 s of each
artifact's own timeline - the same six files, the same rule, new letters - changes two verdicts:

```
topic     firsts    CTT requirements   rival    lead    verdict
harbour    7 / 10          3.20          1.90   +1.30   NOTABLY BETTER
pelican   10 / 10          3.40          1.90   +1.50   NOTABLY BETTER
village    7 / 10          4.10          4.00   +0.10   not established
```

Harbour went from 4/10 and a dead heat to 7/10 and a +1.30 lead, and pelican from 8/10 and +0.60 to
10/10 and +1.50. Nothing about the artifacts changed. What changed is that the panel could see them.

The reason is mechanical and worth writing down: `harbour-none` declares five `@keyframes` and produces
no motion at all - three stills four seconds apart are byte-identical. The first panel, shown one still
each, split on it; several reviewers read the source, saw the animations, and scored it as animated.
The frames settle it. **An artifact that declares animation and does not run it is not animated, and a
panel that cannot tell the difference is not measuring the brief.**

So condition 1 stands at two of three topics:

- harbour and pelican: CTT's artifact is notably better, by the rule declared before the review;
- village: 7 of 10 firsts but a 0.10 requirements lead. Preferred a little more often, not notably
  better. The village brief asks for no animation, so the difference has to come from the drawing, and
  a 0.10 lead is not a difference worth claiming.

That is the honest state, and one topic short of the condition.


### Village, measured properly: CTT loses it

The first village panel said 7 of 10 firsts with a +0.10 lead. That number was produced by a panel shown
one still each and a tally that applied its own thresholds. Re-run with three frames per artifact and the
strict tally:

```
village   CTT 2/10 firsts   requirements 4.00 vs 4.30   (-0.30)   baseline wins 8-2
```

The baseline artifact - a single model pass with no process at all - is the one reviewers prefer, and the
reason is consistent across all ten: the CTT map's **labels overlap the artwork**, its **routes to
destinations are less explicit**, and its detail crowds the places it is meant to make legible. The
baseline's is plainer and easier to read.

That is an uncomfortable result and it is the true one. The earlier +0.10 is struck from the record: it
was measured with an instrument that could not see motion and a tally that did not check its own rule,
and the moment both were fixed the same artifacts lost by a wide margin.

Condition 1 therefore stands at **two of three topics**:

| topic   | CTT firsts | requirements | rival | lead   | verdict |
|---------|-----------|--------------|-------|--------|---------|
| harbour | 7/10      | 3.20         | 1.90  | +1.30  | notably better |
| pelican | 10/10     | 3.40         | 1.90  | +1.50  | notably better |
| village | 2/10      | 4.00         | 4.30  | -0.30  | baseline better |

What the two wins have in common is animation: on both, the baseline declared animation it never ran and
the CTT artifact actually moved. What village lacks is animation entirely, so it is a pure drawing
contest, and there the process is currently costing legibility rather than buying it.

Round 88 is the first attempt at that: the repair loop is live, and `build-verify` now ends with three
questions aimed exactly at what the panel named - nothing overlaps what it names, every connector
arrives, one projection.


### Round 89: village is won, and the animation was carrying the other two

Thirty blind reviewers, three frames each, strict tally, and the artifacts were rendered fresh and hashed
to check what the panel said:

| topic   | CTT firsts | requirements | rival | lead  | CTT artifact | baseline artifact | verdict |
|---------|-----------|--------------|-------|-------|--------------|-------------------|---------|
| village | 10/10     | 4.40         | 3.20  | +1.20 | static       | static            | **CTT notably better** |
| harbour | 6/10      | 3.20         | 3.30  | -0.10 | animates     | animates          | not established |
| pelican | 0/10      | 2.60         | 3.20  | -0.60 | **static**   | animates          | baseline better |

**Village is a real win and it is the one that matters most**, because the village brief asks for no
animation: it is a pure drawing contest, and there the finish questions moved CTT from 2/10 and -0.30 to
10/10 and +1.20. Nothing about motion, nothing about infrastructure - the artifact became legible and the
panel saw it.

**Harbour and pelican lost their advantage, and the reason is mechanical.** CTT's pelican artifact was
static at all three instants while both its sources declare the motion; the same artifact animated in
rounds 86 and 87. Harbour is a genuine near-tie now because the baseline animates this round - in round 86
it did not, which is exactly why CTT led by +1.30 then.

That is the plainest lesson in the record: **every CTT win over the baseline so far came from the baseline
failing to animate.** Where both animate, or where neither does, the contest is decided on drawing, and
drawing was only just won - on one topic of three.

The skill now makes the arm prove its artifact moves, with the same three-instant hash check used here,
and warns that the repair loop is where motion dies: an arm told to fix every unmet verdict will delete the
animation to satisfy a criterion about determinism, and only the hashes notice.


### The renderer was wrong; the pelican verdict was not

I said the corrected renderer would change the pelican result. On the evidence so far it does not, and the
record should say so before the number arrives.

Five of the ten reviewers completed before the provider ran out of credit. All five, looking at three frames
that genuinely differ, rank **the baseline first** - `B` over `A`, where `B` is `pelican-none`. Their reasons
are not about motion at all: the CTT artifact shows **one leg**, **no clear eye**, a **small pouch**, and legs
that stay fixed while the crank turns. The baseline has an eye, two legs at the pedals and a fuller bill.

So the instrument was wrong in method and right in answer, which is the least satisfying way to be wrong. The
earlier 0/10 is withdrawn as a measurement; the conclusion it pointed at stands on the five that were
measured properly, and the remaining five are being re-run to see whether it holds at ten.

This is the second time in this record I have had to withdraw a claim I had already reported:

| claim | what I said | what the evidence says |
|-------|-------------|------------------------|
| r86 harbour | "the baseline does not animate; that is where CTT's +1.30 comes from" | the baseline animates (2 distinct frames) |
| r89 pelican | "the panel ranked a moving artifact last, so the verdict is invalid" | the panel's reasons are anatomy, and the corrected panel agrees with it |

Both times the mistake was the same: I read one number as the cause of another without checking the thing
that number was supposed to describe.

### Round 92 is a write-off, and not a data point

All six arms failed at once with `HTTP 402: Insufficient balance`, 415 bytes each, no artifact. The provider
account was empty for roughly twenty minutes. The round is recorded as an infrastructure gap, not as a
measurement, and nothing in it is used for any condition. Round 93 runs the same configuration once the
account was restored.


### Round 89 pelican, completed at ten: the baseline wins, and the reason is one sentence

```
pelican   CTT 1/10 firsts   requirements 2.90 vs 3.60   (-0.70)   baseline better
```

Nine of ten rank the baseline first. The one that ranks CTT first still lists the same defect. And the
defect is the same in every panel since round 86, in almost the same words:

> "the legs and feet remain fixed while the crank rotates"

Ten out of ten reviewers said it this round. The pelican rides; the cranks turn; the legs do not move. So
the thing that operates the mechanism is not operated by anything, and a reader sees that no effort is
moving through the picture.

That is now the fourth finish question in `build-verify`, because it is checkable in ten seconds against a
render and it has cost five rounds of panels: **if one thing is meant to drive another, does the driver move
with it?**

Condition 1 after the completed panel: **one of three**.

| topic   | CTT firsts | requirements | rival | lead  | verdict |
|---------|-----------|--------------|-------|-------|---------|
| village | 10/10     | 4.40         | 3.20  | +1.20 | CTT notably better |
| harbour | 6/10      | 3.20         | 3.30  | -0.10 | not established |
| pelican | 1/10      | 2.90         | 3.60  | -0.70 | baseline better |

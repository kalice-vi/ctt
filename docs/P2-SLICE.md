# P2 slice: can one ruler measure two arms?

P2 asks whether the plugin arm is better than the goal arm on the same task. That question is
unanswerable unless both arms are measured the same way, and the first slice showed they were not:
the goal runs finished `rc=0` with real artifacts and wrote no `reviewers.json` at all, because
`skill-pipeline/GOAL.md` never asked for one.

## What was wrong

| symptom | cause |
|---|---|
| goal runs produced no machine-readable review | the goal text required an independent reviewer in prose and named `reviewers.json` zero times |
| `pages` gate could not measure the goal arm | it required `WORKFLOW.json`, which only the plugin arm writes |
| `pages` gate could not measure the plugin arm after that fix | the mission keeps its pages at `pyramid.selection.steps`, and its walk under the key `transitions` |
| `reviewers` gate accused the goal arm of faking its reviews | it looked only in the current profile's delegation cache; the arm ran under `bmgoalsky`, and both ids were real, one profile away |

The last row is the one worth keeping: a gate that accuses an honest reviewer of fabrication turns a
measurement into a false finding. The ids were verified by hand before the gate was changed.

## The ruler, as of commit after `0bb92d3`

```
python scripts/goal_gates.py pages|tier1|reviewers <directory>
```

Run against three directories with no per-arm special-casing:

| directory | pages | tier1 | reviewers |
|---|---|---|---|
| `round73/runs/village-goal` | pass, 9 transitions with tool calls | pass, 2/2 met | pass, two real delegations |
| `round73/runs/city-goal` | pass, 9 transitions with tool calls | **fail, 5 unverified** | pass, two real delegations |
| `plugins/ctt/.../missions/m-1edf2c8cd2ad` | fail, 5 of 16 unread | fail, 5 graded failed | pass, two real delegations |

The middle row is the first comparative result the ruler has produced: the same goal text and the
same model left five criteria unverified on one topic and none on the other. That is a fact about the
arm, not about the ruler, which is what P2 needed.

## Run cost, round 73

| arm | elapsed | artifact | reviews recorded |
|---|---|---|---|
| `village-goal` | 419.71 s | 9,499 B | input + output, both with delegation ids |
| `city-goal` | 879.67 s | 11,846 B | input + output, both with delegation ids |

## Three topics, one ruler (complete)

Pelican was re-run under the record contract (round 74). All three topics now produce the same two
records, and the three gates read all three without special-casing.

| arm | elapsed | artifact | pages | tier1 | reviewers |
|---|---|---|---|---|---|
| `village-goal` (r73) | 419.71 s | 9,499 B | pass, 9 transitions | **pass, 2/2 met** | pass |
| `city-goal` (r73) | 879.67 s | 11,846 B | pass, 9 transitions | **fail, 5 unverified** | pass |
| `pelican-goal` (r74) | 421.81 s | 3,803 B | pass, 9 transitions | **fail, 2 unverified** (pelican-ride, coherent-motion) | pass |

Two real reviewers in every run, with distinct delegation ids: `deleg_71a85e73`, `deleg_0a72edb3`,
`deleg_f6565d2a` / `deleg_0ae0cbc5`.

**What this says about the goal arm, and it is the point of the slice**: the same goal text and the
same model declare Tier-1 criteria and then fail to close them on two of three topics - five criteria
unverified on the city, two on the pelican. The criteria are written, the reviews happen, and the work
does not come back to meet its own bar. Village is the only topic where the arm finished what it
declared.

That is a fact about the arm, not about the ruler. Whether it makes the plugin arm better is still the
blind question.

## What P2 still needs

- **The blind comparison.** The gates measure the record; they do not judge the artifact. That still
  needs the blind reviewer panel, which is what the earlier rounds collected.
- **Nothing is deleted before this closes.** The plan is explicit, and `REFUSAL-INVENTORY.md` says so
  in its own text.


## The plugin arm, measured on the same ruler (rounds 75-76)

Three runs, the same briefs, the same model, the same frozen conditions as the goal arm. All three
were killed by the wall-clock budget and returned `rc=None`:

| run | budget | elapsed | artifact | walk.json | reviewers.json |
|---|---|---|---|---|---|
| `r76/village-ctt` | 1800 s | **1800.14 s** | 10,151 B | none | none |
| `r75/harbour-ctt` | 1500 s | **1500.11 s** | 7,994 B | none | none |
| `r75/pelican-ctt` | 1500 s | **1500.15 s** | 4,498 B | none | none |

Every elapsed time equals its budget to within a tenth of a second. That is not a run that finished
slightly late; it is a run that was stopped.

Put beside the goal arm in the same rounds:

| arm | runs completed | runs killed | records produced | elapsed |
|---|---|---|---|---|
| goal | 3 of 3 | 0 | 3 of 3 with both reviewers | 419-880 s |
| plugin (CTT) | **0 of 3** | **3 of 3** | **0 of 3** | exhausted every budget |

## What this means for condition 1

The standing goal asks that the plugin arm be *notably better* than the two comparators. On the only
ruler that measures both arms the same way, the plugin arm currently cannot finish the task at all: it
spends the entire budget and produces an artifact with no walk record and no reviews, while the goal
arm finishes in a quarter to a half of the budget with both reviews recorded.

An artifact that exists is not a completed task. The plugin arm's SVG at 10,151 B is larger than the
goal arm's at 9,499 B, and that is the only column where it leads.

This is the finding to fix, and it is exactly what condition 4 of the goal describes: use the workflow
itself to improve speed and completeness. The next run of the plugin arm has to finish inside the
budget and produce the record, or condition 1 cannot be claimed at any price.

## Rounds 75 and 76, and a self-inflicted mess worth recording

`round75` holds `village` frozen at 100 turns / 1200 s - created by a dry-run - with `harbour` and
`pelican` at 200/1500, so nothing in that round is comparable with anything. `round76` was started with
200/1800 declared from the first run, which is the same condition as the goal arm's round 73 and 74.

The reason the mess exists: a dry-run writes the manifest. Running a dry-run to check a command is
therefore not free. That is recorded here rather than quietly deleted, because the rounds are the
record of what was measured.


## Why the plugin arm leaves no record: the diagnosis

Six plugin-arm runs across three rounds produced no `walk.json` and no `reviewers.json`. The cause is
not the budget, and it is not reporting: the pelican run finished in **140.55 s** of an 1800 s budget,
returned `rc=0`, and still left nothing.

The work happens in the plugin's own mission store, under the benchmark profile. One of those missions,
from a harbour run:

```
mission m-2f16ede44c70   status=active   progress=16
completed_pages 9 of 11    plan.criteria 7    plan.review_loops None
```

So the plugin arm reads nine pages and writes seven criteria - it does the walk - and then:

- **`review_loops` is `None`.** The input and output reviews do not run. This is the same defect the
  earlier benchmark rounds found on this arm, now reproduced under the refactored plugin.
- **nothing is emitted beside the artifact.** The walk lives in the mission store; the ruler looks in
  the work directory. An arm that does the work and files it somewhere else is, for measurement
  purposes, an arm that did not do it.

## What has to change, in the order that matters

1. **The reviews have to run.** A delivery with `review_loops: null` is the thing condition 2 of the
   standing goal forbids, and no amount of costing or formatting fixes it.
2. **The record has to be emitted where it is read.** At delivery the plugin should write `walk.json`
   (from `progress`, with each transition's `tool_call_id`) and `reviewers.json` (from the review
   loops) into the work directory, in the shapes `scripts/goal_gates.py` already reads. The gates were
   made arm-agnostic for exactly this reason; the arm has to meet them.

Neither is a benchmark artefact: both are the plugin doing what the goal says it must do before it is
allowed to call a task finished.


## The diagnosis, corrected twice

I said the plugin arm does not finish. Wrong - pelican finished in 140.55 s of 1800 s, `rc=0`.
I said the reviews do not run. Wrong too. They run, and the reviewer refuses.

From the mission stores of the round-76 harbour and pelican runs, verbatim:

```
input review   verdict ABSTAIN
  note: "Subagent response: no output-reviewer interface available to issue reviewer grades;
         it declined to mark Tier 1 done-review. No findings supplied."
input review   verdict UNAPPROVED
  why_stopped: "Independent input review was attempted three times; each returned no
                criteria_review. Recorded as self-assessed and unapproved per guidance,
                not an independent pass."
output review  verdict UNVERIFIED
  reviewer: "self + vision tool; independent reviewer abstained"
```

So the sequence is: the arm reads all 11 pages, writes 7 criteria, spawns an independent reviewer -
and the reviewer answers that it has no interface for issuing grades, abstains, and the arm falls back
to assessing itself. The arm then records, honestly, that the fallback is not an independent pass.

The pages are all read. The criteria are all written. The work is done. **The contract handed to the
reviewer is what fails**: a spawned reader is told to produce `criteria_review`, and answers that it
has no output-reviewer interface - which means it was told, or inferred, that it needs a tool it does
not have. Per the review-output page, the reviewer needs no interface at all: give it the artifact and
the criteria as text and it returns verdicts.

## The two fixes, in order

1. **The reviewer contract has to be self-contained.** The spawn text must state the exact shape it
   returns, in the goal itself, and say that no CTT tool is available or needed. A reader that
   abstains because it was pointed at an interface is a reader that was briefed wrong. This one change
   turns three abstentions into three reviews, and it is a text edit - which is what the whole refactor
   was for.
2. **Then emit the record beside the artifact.** `walk.json` from `progress` with each transition's
   `tool_call_id`, and `reviewers.json` from the review loops, in the shapes `goal_gates.py` reads.

Until 1 lands, 2 would only file an abstention in a machine-readable shape.


## The catalog the benchmark was reading was not the catalog being edited

Found while syncing the review-output fix: **three node guides differed between the repository and the
installed plugin**, and the installed copy was older.

| file | repo | installed |
|---|---|---|
| `nodes/required/design-plan/guide.md` | 6,230 B, 17:28 | 4,710 B, 16:22 |
| `nodes/required/review-input/guide.md` | 9,613 B, 16:45 | 7,963 B, 16:22 |

The plugin loads its pages from `.hermes-plugin/md-catalog`, not from this repository. So every
benchmark run so far - rounds 73 through 76 - read the stale pages, and the `design-plan` guidance that
was written at 17:28 never reached any arm.

Both trees now agree, verified file by file, and the next run has to be a new round because
`catalog_sha256` is frozen per round. That is the manifest working as intended: changing the guidance
is changing the conditions.

The lesson is worth its own line, because it silently invalidates measurements: **editing the repository
does not change what runs.** The install step is part of the change, and a benchmark round run between
the edit and the install measures neither the old thing nor the new one.


## Rounds 77 and 78 are void, and the reason is mine

While round 77 was still running I launched round 78. Both use the `bmcttsol` profile, and a profile
is where an arm's plugin code, its catalog sync and its mission store all live. So:

| round | arm | outcome |
|---|---|---|
| 77 | village | 1800.18 s, budget exhausted, artifact written, no records |
| 77 | harbour | 1800 s, budget exhausted |
| 77 | pelican | 1800 s, budget exhausted |
| 78 | village | 1800.12 s, budget exhausted, artifact 10,078 B written |

The attribution marker for r78/village recorded thirteen missions in its window and set
`"ambiguous": true`. That flag is the only reason the contamination is visible; without it the receipts
would read as four ordinary results.

A correction to my own reading, and how it was caught. I said r78/village produced no artifact, because
its work directory held nothing but BRIEF.md. The receipt says otherwise: 10,078 B, and so does r78's
harbour at 9,553 B and pelican at 4,820 B. The files were real; round 79's three refused attempts
deleted them, because the work-directory clear ran before the lock was taken. So the record that
survived was the one written outside the directory the run was about to wipe - which is worth knowing
about receipts in general: a receipt in a sibling path is evidence that outlives the thing it
describes, and that is the only reason this paragraph is accurate instead of a claim that a run
produced nothing.

Two arms on one profile are not two experiments. `run_arm.py` now refuses the second one: byte 0 of
`bench-arm.lock` is held with an OS lock that the OS drops when the process dies, so a stale lock is
impossible rather than detected. Proven across processes - a child holds it, the parent is refused
with the child's pid, and the lock is free the moment the child exits.

## What is actually established, and what is not

Established by measurement:

- the plugin arm reads 9 to 11 pages and writes 6 to 7 criteria per run - it is not idle;
- it advances 6 of 8 pages without recording the call that read them, and the gate now says so;
- its reviewers are spawned and abstain, for two different reasons, both of them sentences the
  guidance itself put in the prompt;
- the goal arm, in the same rounds, completes 3 of 3 with both reviewers recorded.

Not established: whether the fixed guidance and the fixed notices change the arm's behaviour. Every
round that could have answered that was void - two by the text being wrong when it ran, two by my
concurrency error. The next round is the first one that runs the current text alone.


## Round 79: the first honest reading of the plugin arm

Three arms, one at a time, the lock held throughout (a second job's three attempts were all refused
and no arm of it ran). All three produced an artifact and all three were stopped by the budget:

| arm | artifact | pages gate | tier1 gate |
|---|---|---|---|
| village | 11,412 B | **pass** - 11 transitions, each with the call that read it | fail - no independent criteria_review |
| harbour | 11,179 B | fail - 3 pages with no call recorded: contract, design-plan, policy | fail |
| pelican | 3,900 B | **pass** - 11 transitions, each with the call | fail |

This is the first round where the ruler says something different per topic, which is what a ruler
should do. Two of three arms walked their whole workflow with evidence behind every page; one did not,
and the gate names the three pages.

And the thing that has not moved: **zero of three** has an independent review. The arm's own record is
explicit about why, and it is worth quoting exactly because it is not laziness or budget:

```
input  loop 1  ABSTAIN     "Reviewer said it lacked output evidence although its remit
                            was input review only."
input  loop 2  ABSTAIN     "Reviewer conflated criteria review with artifact done-review."
output         UNVERIFIED  "independent visual reviewer abstained"
```

Two independent reviewers were spawned and both refused the brief they were handed. The arm recorded
no independent approval, which is honest of it.

## What follows from that

The review pages have said for rounds that the input reviewer judges the criteria and not the artifact.
It did not help, and the reason is structural rather than editorial: the mission owner composes the
brief, and the composed brief is where the contradiction lives. So the plugin composes it instead.
`ctt_workflow` returns `review_brief` on the two review pages - the goal, the return shape, and the
mission's own criteria listed verbatim - and the model pastes a value instead of writing a sentence.

Round 80 runs that, frozen, with no edits while it runs. That last sentence is a rule I broke twice
today, which is why it is written down.


## Round 80: the first independent pass, and what is still missing

`review_brief` was the change under test - the plugin writing the reviewer's goal instead of describing
it. Under it, for the first time in this benchmark, an arm has an independent review on its record:

```
pelican  input : planned=1 ran=1  verdict PASS   reviewer "independent delegated input review"
                 why_stopped: "One independent reviewer found no remaining fixes, redundancy..."
         output: verdict PARTIAL, 2 findings
harbour  input : UNAPPROVED - attempts did not return a criteria_review; recorded as self-review
         output: UNVERIFIED
village  criteria 0, no loops, run ended at 190 s with an artifact
```

The gate's own message moved, which is the sharper evidence: it used to say "reviewers.json carries no
input reviewer's criteria_review, so there is no settled exam". It now says "4 of 4 Tier 1 criteria
have no verdict". The input review ran, its criteria were accepted, and the exam exists. What is
missing moved from the input side to the output side - and the gate said so without being told.

So the remaining defect is narrow and named: the output review records `findings` (expected/saw) and
the completion predicate wants per-criterion verdicts. Harbour and pelican both produced output-review
records; neither carries a grade per criterion.

Two of the three arms also failed the pages gate differently - harbour with 3 pages, pelican passing -
so the walk and the reviews are now failing independently rather than together, which is what makes
them separable defects instead of one lump called "the plugin arm is worse".

# r530: the legend came back, the quality jumped, and the run still stopped at row 7

`--max-turns 320 --run-budget 9000` · elapsed **7,605 s** of 9,000 · rc 0 · 220 tool calls
`village.svg` 30,184 B · sha256 `b1d789d…` · independent review passed 12 Tier 1 + 3 Tier 2

## The rule that fixed the three-run defect

r527, r528 and r529 each dropped the brief's legend requirement. Eight control (`4cc9ffe`) makes the
run list the brief's explicit items in the brief's own words, map each to a criterion id, and re-check
after any reviewer rewrite — merging allowed, dropping forbidden.

r530 produced `v-integrated-legend`, Tier 1:

```
statement: An integrated key or on-map labels help players identify all six destinations without
           burying the playfield in typography.
observable: At full size, inspect a compact legend or on-map labels for the central gathering point,
           inn, smithy, healer/herbalist, merchant stall and quest landmark; confirm legend content
           occupies less than one quarter of the …
```

And the artifact has one: a bottom-centre capsule defining `TRAIL`, `ACCESS`, `QUEST LANDMARK`, plus a
north arrow. First legend in four runs.

## What that was worth, measured

Same grader, same question, four artifacts:

| run | rows | requirements | craft | close inspection | legend |
|---|---|---|---|---|---|
| r527 | 4/10 | — | — | — | no |
| r528 | 4/10 | 3 | 4 | **2** | no |
| r529 | 10/10 | 3 | 4 | 4 | no |
| **r530** | 7/10 | **4** | **5** | **4** | **yes** |

The requirement that the workflow had been silently dropping was worth **+1 on requirements and +1 on
craft**. r529 walked the whole ladder and still scored below a run that stopped two rows short, because
r529's ladder was building the wrong list.

**A complete walk of a deficient plan loses to a partial walk of a correct one.** That is the argument
for the brief-item rule, in one line.

## Why it stopped at row 7, and it is not the budget

7,605 s of 9,000. It stopped with 2,395 s unspent, having recorded through `review-output`.

The cause is visible in the tool distribution: **15 `delegate_task` calls in one run** (r529: 1 for
input review, 2 for visual, 1 for output). r530 used 2 for input review, then decomposed its visual and
output review into eleven separate narrow questions:

```
Inspect the supplied PNG visually only. Report the actual visible result of the three prior repairs…
Independently inspect the entire supplied PNG… expected vs actually seen, with screen region, for…
Independently inspect this new PNG only. State whether each previous finding is visibly resolved…
Visually inspect this rendered PNG. Verify Blueglass Run is below/left of the bridge deck…
Inspect the attached image only. Can a player visually trace a continuous route into a distinct…
```

Each was a reasonable question. Together they were a review process with no closing condition: every
answer named something new to check, so the loop could always run once more, and the three rows that
produce a verdict on the whole artifact — delivery, level-up, audit — never started.

**One of the fifteen failed outright**, and the run recovered: `Task 0 goal contains an unexpanded
template marker ('<criterion id or none>')`. The delegation tool now refuses placeholders instead of
passing them to a subagent that cannot resolve them. That guard worked as intended and is worth keeping.

## What this says about `review-output`

The node tells a run to loop until every Tier 1 criterion is done and says the reviewer may add
criteria twice. It does not say when to stop asking. r529 spent four delegations on review and finished;
r530 spent fifteen and did not. More review was not more verified — the artifact it produced scored
*better* than r529's, and it still never reached a verdict about the whole.

A review loop needs a stop condition expressed in review rounds, not in findings: after the second
round, remaining findings become recorded residuals and the run advances. Otherwise the loop is bounded
only by the clock, and the clock takes the three rows at the end.

## Still unmet

- **Condition 1:** one topic, and this artifact is good but not measured against the other arms yet.
- **Condition 2:** fails for this run — rows 8–10 never ran, so no delivery, no level-up, no audit.
- **Condition 3:** one structural defect — unbounded review rounds.
- **Condition 4:** not started.

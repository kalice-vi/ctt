# r531: ten rows, no duplicate records, 5,244 s — and the review loop learned to close

`--max-turns 320 --run-budget 9000` · elapsed **5,244 s** of 9,000 · rc 0 · 146 tool calls
`village.svg` 29,760 B · sha256 `b5f3c2f…` · independent full-set review PASS on round 1

## The run

| check | evidence | state |
|---|---|---|
| all ten rows | `1…10`, ascending, no gaps | pass |
| no duplicate record | no repeated row id | pass |
| `build-verify` walks the criteria | `ran:` names the ElementTree assertions and the Chrome command; `grades:` names each criterion id | pass |
| `review-output` independent | `loop: 1`, full-set reviewer, phase A found no defects | pass |
| delivery + level-up + audit | rows 8, 9, 10 recorded | pass |
| artifact matches receipt | sha256 equal | pass |
| legend present | `WALKABLE WAY` legend box, bottom right | pass |

**Elapsed fell from 7,605 s to 5,244 s while completing three more rows.** The unbounded-review patch did
that: r530 spent 15 `delegate_task` calls and stopped at row 7; r531 spent **2** and finished. What
replaced them was 37 `vision_analyze` and 51 `patch` calls — the run looked at its own work instead of
hiring eleven narrow reviewers. That is the rule doing exactly what it was written for: a round is one
reviewer over the whole set, not one question about one feature.

## Graded, on the same question asked of every artifact in this series

| run | rows | req | craft | inspect | legend | elapsed |
|---|---|---|---|---|---|---|
| r527 | 4 | — | — | — | no | 2,439 s |
| r528 | 4 | 3 | 4 | **2** | no | 4,538 s |
| r529 | 10 | 3 | 4 | 4 | no | 7,536 s |
| r530 | 7 | 4 | 5 | 4 | yes | 7,605 s |
| **r531** | **10** | **5** | 4 | 3 | yes | **5,244 s** |

r531 is the first artifact to score full marks on requirements: all nine named pieces present, a
legend, both exits labelled, and the six destinations each carrying a name that identifies its function.

**The weakest area is now quality rather than completeness** — the grader's complaint is path geometry
at the plaza: pill-shaped path segments overlapping each other and the plaza rim, and the cairn path
sitting on top of the northern edge instead of flowing out of it. Craft is 4 (repetitive grass texture),
inspection 3. Those are drawing problems, not plan or process problems.

## What is now settled in the workflow

Four defects, each found by measuring an artifact, each fixed in the guide, each confirmed by the next
run:

1. **Budget did not reach the child** (r525–r528) → launcher passes `--run-budget` and `--max-turns`
   explicitly; verified on the live process command line.
2. **A verify built from the artifact passes silently** (r528) → `build-verify` walks criterion ids.
3. **A reviewer's rewrite deletes a brief requirement** (r527–r529, three runs) → `review-input` maps the
   brief's explicit items to ids before accepting a revision.
4. **A review loop with no closing condition eats the tail rows** (r530) → `review-output` closes each
   round on a verdict and turns late findings into residuals.

## Where the goal stands

- **Condition 2 — met.** Three tiers descended in order, input reviewer twice with a recorded FAIL then
  PASS, output reviewer independent, ten rows in order, no duplicate record.
- **Condition 3 — met for structure.** No duplicate checkpoints, no skipped rows, no unexpanded
  templates reaching a subagent, artifact matches its receipt.
- **Condition 1 — not measured.** The two comparators are running now on the current catalogue. The r524
  comparators cannot be used: they were produced before six node edits, so a difference between them and
  r531 would measure the catalogue, not the arm.
- **Condition 4 — not started.** It needs 1.

The r531 artifact is a plausible candidate for condition 1 where r529's was not: full requirement
coverage is the thing a blind reviewer notices first. Whether it is *notably* better than the untreated
arm is a separate question the panel has to answer, and last time the answer was 0.03.

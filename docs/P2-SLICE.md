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

## What P2 still needs

- **The third topic.** Village and city are two of three. `pelican` must be re-run under the current
  goal text, because the r70 pelican run predates the record requirement and produced no
  `reviewers.json`.
- **The blind comparison.** The gates measure the record; they do not judge the artifact. That still
  needs the blind reviewer panel, which is what the earlier rounds collected.
- **Nothing is deleted before this closes.** The plan is explicit, and `REFUSAL-INVENTORY.md` says so
  in its own text.

# Goal: the state that says whether this is finished

Read this twice in a task: once at `design-plan`, to write the goal down, and once after
`review-output`, to decide. Every time you come back after a repair, it is the same question — do the
gates pass, and did an independent judge say every Tier 1 criterion is met?

A run without this node ends when the artifact looks done. That is not the same thing, and the gap
between them is where every unfinished task in this catalogue stopped.

## Where the goal lives: in the mission file, nowhere else

The mission file is the only plan and the only checkpoint for the task, so the goal is part of it —
a `## Goal` section, kept up to date in place. Do not create a second state file: two records of one
thing are two answers, and the one that gets read is whichever is older.

At `design-plan`, append this section to the mission file:

```
## Goal
goal: <one sentence, the outcome, not the activity>
status: active            # active | paused | done | blocked
turns: 0/20
verdict:                  # done | continue | blocked | wait
reason:
contract:
  deliverables: <each file, with its form>
  tier1: <the floor: one of these failing makes the work wrong>
  tier2: <the quality bar>
  tier3: <the finish - the user's call>
gates:
  - cmd: <a command that exits 0 only if the requirement holds>
    why: <what its failure would mean>
## Next turn
<filled in later, by the loop>
```

The gates are the part that has to be honest, so write them as commands a stranger could run against
the working directory. Pick the three that would catch the three most likely ways this task fails —
the deliverable missing, the format wrong, the constraint the brief made non-negotiable broken. For a
self-contained SVG, for instance:

```
gates:
  - cmd: test -s pelican.svg
    why: the deliverable does not exist
  - cmd: python -c "import sys,xml.dom.minidom;xml.dom.minidom.parse(sys.argv[1])" pelican.svg
    why: it does not parse, so nothing can render it
  - cmd: "! grep -qiE '<image|data:image|https?://' pelican.svg"
    why: it is not self-contained, which the brief made non-negotiable
```

## After review-output: run the gates, then read the judge

**Gates first, always, and before any judgement.** A failing gate is deterministic evidence that the
work is not finished, so there is nothing to weigh and no judgement to seek: run the command, put its
output in `## Next turn`, fix the thing, and come back here. A judge asked to grade work that fails a
mechanical check sometimes says it passes, and then the run ships something broken.

**Then the judge**, which is the output reviewer from `review-output` — someone who did not build the
work, answering in its own words. Only its answer counts; your own opinion of the artifact is not
evidence about the artifact.

Then write exactly one of four verdicts into `## Goal`:

- **`done`** — every gate exited 0, and every Tier 1 criterion is `met` in the judge's own answer.
  Set `status: done`, and only now go to `delivery`. This is the only path there.
- **`continue`** — anything else. This is the normal case. Bump `turns`, fill `## Next turn` with
  the smallest true statement of the gap, and go back to the node that closes it.
- **`blocked`** — the goal cannot be met as written: it needs a decision only the user can make, or a
  resource nothing here can reach. Set `status: blocked`, say in one line what decision is needed, and
  deliver what exists. Not for work that is merely hard.
- **`wait`** — something you started is still running. Park instead of inventing work. When it
  returns, come back to this node.

`unverified` deserves its own sentence because it is how runs end early while looking finished. It
means nobody looked. Not looking is not a pass, and the reviewer saying "a still render cannot
establish movement" is an instruction — render two frames a second apart and ask again.

## `## Next turn` is the whole mechanism

`continue` is only useful if it says what to do next, so it has to name a gate or a criterion:

```
## Next turn
`! grep -qiE '<image' pelican.svg` exited 1 - there is an <image> element to remove.
Then T1-motion is unverified because the reviewer saw one frame: capture two frames a second apart
and give both to the reviewer with the criterion.
```

Not "keep improving the artifact". That is a shrug with a verb in it, and it is what a run does
instead of working.

## The budget, and the honest end

`turns: N/20` exists because a loop that never stops is worse than a run that stops honestly. When it
reaches the ceiling with the verdict still `continue`:

- set `status: paused`, `reason: budget exhausted at N turns`,
- deliver what exists, stating exactly which criteria are met and which are not.

A paused run that tells the truth is a result. A run that loops until the harness kills it produces
nothing and says nothing.

## After every repair

Run the gates again **first** — a repair that fixed the artifact and broke the constraint is the most
common way a good fix is undone. Then have it judged again by a reviewer that did not just build the
fix. Then bump `turns` and write the new verdict.

Do not carry a previous `met` forward without re-observing it. The `verdict` in `## Goal` is the
record of the last real look, and it is what anyone reading this task afterwards will trust.

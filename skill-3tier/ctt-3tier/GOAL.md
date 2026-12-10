# The goal: how a run knows it is not finished yet

Every f1 workflow in this skill ends with nodes that judge the work — `review-output`, `delivery`.
This file is what makes those nodes *load-bearing* rather than advisory. It is the mechanism Hermes
uses for `/goal`, written out so it needs no code:

- **a state file** that survives the session,
- **gates** — deterministic checks that run before any judgement,
- **a judge** that is not the author of the work,
- **four verdicts**, and a continuation prompt for the one that means "not yet".

Read this once, at `design-plan`, and then follow it after the last node and after every repair
loop. It is the difference between a walk that arrives and a walk that stops near the end.

## 1. The state file

`mission/goal.md` — beside the mission file, not inside it, so the state can be read on its own.
Create it at `design-plan` and rewrite it after every turn that changes the answer. It is the only
thing a later session needs in order to resume.

```
goal: <one sentence, the outcome, not the activity>
status: active            # active | paused | done | blocked
turns_used: 0
max_turns: 20
last_verdict:             # done | continue | blocked | wait
last_reason:
contract:
  deliverables: <the files, with their form>
  tier1: <the floor: if one of these fails the work is wrong>
  tier2: <the quality bar>
  tier3: <the finish, the user's call>
gates:
  - cmd: <a command that must exit 0>
    why: <what its failure would mean>
waiting_on:               # delegations or processes still running
```

Three rules about this file, and they are the whole point:

- **`status` is not `done` because you believe it is.** It becomes `done` in step 4, and only after
  the gates pass and the judge says so.
- **`turns_used` increments on every turn you take toward the goal**, including the ones that end in
  a repair. A run that does not count its turns does not notice it is looping.
- **`last_verdict` is a word from the list.** Not a sentence, not a feeling.

## 2. Gates — the part that cannot be argued with

A gate is a command. It exits 0 or it does not. Write the gates at `design-plan`, into
`mission/goal.md`, and make them things a stranger could run:

- the deliverable exists and is the right kind (`test -s pelican.svg`, `python -c "import xml.dom.minidom,sys;xml.dom.minidom.parse(sys.argv[1])" pelican.svg`),
- the constraint the brief made non-negotiable (`! grep -qiE '<image|data:image|http[s]?://' pelican.svg`),
- the record exists (`test -s mission/goal.md`).

**Gates run before judgement, always.** A failing gate is deterministic evidence that the goal is
not done, so there is nothing for a judge to weigh: run the gate, and the gate's own output becomes
your next instruction. This is the ordering that matters — a judge asked to grade work that fails a
mechanical check will sometimes say it passes, and then the run ships something broken.

A gate that fails is **not a halt**. It is a continuation: fix the thing, run the gate again, keep
going. Nothing here can stop the work; it can only refuse to call it finished.

## 3. The judge — someone who did not build it

The judge is the output reviewer from the workflow's `review-output` node: a subagent given the
artifact and the criteria, asked for a verdict per criterion with evidence. It cannot read your
mission file, so give it the criteria as text. It has no stake in the artifact existing.

Grade the tiers the way the workflow says: tier 1 must be `met`, reported as `done-review` where the
workflow uses that word; tier 2 gets proved as far as the artifact can honestly carry it, and
`unverified` rather than a claim; tier 3 is the user's call and an unapproved item is neither owed
nor a defect.

**A tier-1 criterion that is `not met`, `failed`, or `unverified` is not finished.** `unverified` is
the quiet one and the one that ends most runs early: it means nobody looked, and nobody looking is
not a pass.

## 4. The four verdicts

After the judge answers, write one of these into `status` and `last_verdict`:

- **`done`** — every gate passed, and every tier-1 criterion is `met` in the judge's own answer.
  Write `status: done`, then deliver. This is the only path to delivery.
- **`continue`** — anything else. This is the normal case, and it comes with a continuation prompt
  (step 5). Take it.
- **`blocked`** — the goal genuinely cannot be met as written: it needs a decision only the user can
  make, or a resource nothing here can reach. Write `status: blocked` and say in one line what
  decision is needed. Do not use this for work that is merely hard, and do not use it because a
  reviewer was harsh.
- **`wait`** — something you started is still running: a delegation batch, a render, a build. Park
  instead of burning turns inventing work. When it returns, come back to step 2.

## 5. The continuation prompt

`continue` is only useful if it says what to do next. Write it into the mission file as
`## Next turn`, and make it the smallest true statement of the gap:

```
## Next turn
Gate failing: `grep -qiE '<image' pelican.svg` exited 0 — there is an <image> element to remove.
After that: T1-motion was graded unverified because the reviewer saw one frame. Capture two frames
a second apart and give them to the reviewer with the criterion.
```

A continuation that says "keep improving the artifact" is not a continuation; it is a shrug with a
verb in it. Name the gate, or name the criterion, or name the observation nobody made yet.

## 6. The budget, and what happens at the end of it

`max_turns` exists because a loop that never stops is worse than a run that stops honestly. When
`turns_used` reaches `max_turns` and the verdict is still `continue`:

- set `status: paused`, write `last_reason: budget exhausted at N turns`, and
- deliver what exists, stating exactly which criteria are met and which are not.

A paused run that tells the truth is a result. A run that keeps looping until the harness kills it
produces nothing and says nothing.

## 7. After every repair

Run the gates again first — a repair that fixed the artifact and broke the constraint is the most
common way a good fix is undone. Then judge again with a reviewer that did not just build the fix.
Then write `turns_used + 1` and the new verdict.

Do not carry a previous `met` forward without re-observing it, and do not let a `not met` stand
because the reviewer was in a hurry. The state file's `last_verdict` is the record of the last real
look, and it is what the next session will trust.

## 8. When the run is over

`status: done` or `status: paused`, and the delivery section of the mission file states the same
thing the goal file does. If they disagree, the goal file is right — it was written against commands
that ran.

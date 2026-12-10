# Level up: the work is done, so look at it once more without the exam

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same
> file every node writes to, never a second one, and never a relative `mission/` path.** Anchor the
> `patch` on the previous record's ticked line — `- [x] <n> <name>`, which appears once. Full rule:
> `nodes/required/checkpoint/guide.md`.

You have delivered. Everything was graded against the criteria and it passed. This node is not another
gate — nothing here can fail you, and nothing here blocks the delivery that already happened.

It exists because of a real limit you just lived through: **the criteria were written before you knew
what the finished thing looked like.** So they encode what you expected to get wrong, not what is
actually wrong. Every run that passes on its own criteria while a human looks at the result and names
twelve defects is this node's reason to exist.

## 1. Look at the result as if you had just been shown it

Not against the criteria. Against what a person would say if you handed it to them.

Put the artifact away for a moment, then open it fresh. Ask, in this order:

- **What is factually wrong?** A part the thing does not have. A structure that could not hold the
  load it is drawn holding. A joint where there is no joint. A shadow falling away from the stated
  light. Something labelled wrong, a number that contradicts another number, a step that cannot be
  performed in the order shown.
- **What is missing that the kind always has?** A mechanism with no fastener holding it. A moving
  thing with no motion cue. A scene with no ground under it. A chart with no units. A recipe with no
  yield. A procedure with no check that the step landed.
- **What is there but flat?** Not wrong — thin. One depth plane where there should be three. A
  background that stops at a horizon line. No cast shadow, no atmosphere, no variation in weight.
- **What would the person who briefed this notice first?** They have seen this kind of work many
  times. You have seen it once, through your own plan.

Write the list even if it is uncomfortable. A run that finds nothing here either did exceptionally
well or is not looking, and the second is far more common.

## 2. Say why you did not catch it during the build

For each defect, one honest line. The useful answers are not "I was careless":

- *"my criteria asked for contact between two parts but not for the joint between them, so a straight
  connection satisfied it"*
- *"I never checked the reference for that value, so I used the one from memory and the criterion
  only asked that the element exist"*
- *"the plan named the subject and the vehicle separately, and no criterion asked what was around
  them, so the scene stopped at the two objects"*
- *"the reviewer could only grade what the plan asked about; the background was never in scope"*

This is the part with lasting value: it tells the next version of this workflow where its criteria go
blind. A defect with no explanation of how it slipped through is a fact; with the explanation it is a
fix.

## 3. Judge the workflow itself

Not the artifact — the walk you just took. Answer plainly:

- Which node produced the most value for the time it cost? Which cost the most for the least?
- Where did you read something and still not know what to do?
- Was there a node whose guidance contradicted another's, or repeated it?
- What did you do by hand that a node should have told you to do?
- Where did you spend time that produced nothing a reviewer could see?
- Did any gate cost a round and catch nothing?

Write the answers as proposals, each naming the node it would change:

```
proposal: design-plan should require a research step before criteria
why: 4 of the 12 defects found here were facts about the subject, not about the artifact
```

A proposal that would have prevented a defect you just listed is worth more than a general wish. Tie
each one to something that actually happened in this run.

## 4. Fix what you can, now, before stopping

Optional, and worth doing when it is cheap. If a defect from step 1 is a small, local, verifiable
change — a value, a missing fastener, a shadow direction, one absent line of notes — fix it, rebuild,
and confirm it. Then say what changed.

If the fix is structural (the whole composition, the anatomy of the subject, the structure of the
argument), do not start it here. Name it as a finding for the next run. Half-finishing a rebuild at the
last node leaves the delivery describing an artifact that no longer exists, which is worse than
delivering what passed.

Report which defects you fixed and which you left, with the reason.

## Write it down

```markdown
- [x] <n> level-up
found: <each defect, one per line, with what is wrong and where>
missed_because: <per defect, the reason it survived the plan and the review>
workflow_verdict: <what worked, what cost more than it gave>
proposals:
  - <node>: <the change, and the defect it would have prevented>
fixed_now: <what you corrected, or "none - structural, carried to the next run">
```

This block is the only part of the run that is about improving the next run rather than this artifact.
It is optional to act on and required to write.

## Where this node ends

It is the last row. Nothing follows it. The delivery already happened; this node records what the
delivery missed and what the workflow should do differently.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: <how many defects you found, how many you fixed>
saw: <the strongest one - what was wrong and why it survived>
gap: <what you left for the next run, and why>
```

Append with `patch`, anchoring on the **previous record's ticked line** — `- [x] <n> <name>`, which appears
once — rather than the file's last line. See `nodes/required/checkpoint/guide.md`.

# Review: how to run an objective review

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Read this when an artifact exists and before you claim the work is done.

## Confirm against the actual criteria

Confirm scope, claim support and residual gaps against each actual user criterion and the
final artifact. Look for a plausible disconfirming case even after tests pass; a checked
procedure is not necessarily a successful user outcome.

On substantial work, trace the whole chain: criterion -> actual observation -> concrete
weakness or evidence-backed no-change -> bounded repair -> fresh observation of changed
bytes. A review comment or a passing syntax check cannot itself prove the user's perceived
quality.

Distinguish essential repairs from optional polish. Stop only when the real outcome is
supported, or the remaining gap is reported honestly.

Repair only defects you can name from the evidence: if a part already meets the criteria,
leave it unchanged. Gratuitous edits to a passing artifact are a regression risk.

A claim that a measurable defect class is absent needs the measurement output, not an
impression from looking.

Refuse to certify unavailable evidence: label the affected criterion unverified and blocking
if essential, then list a permitted alternative check or the exact unblock condition.

## Two reviewers, two different questions

An **input reviewer** checks the criteria before any artifact exists; its findings are about
criteria. An **output reviewer** checks the finished artifact; its findings are about the
artifact. Neither substitutes for the other, and neither may be replaced by your own opinion of
your own work.

- Criteria review before the build: the `review-input` page.
- Artifact review after the build: the `review-output` page, with `review-visual` loaded first
  when the deliverable is meant to be seen.

Both are loops with a fresh sub-agent per iteration, and both write their result back into the
plan instead of into a paragraph. The contract — inputs, the verbatim reviewer prompt, the three
returned lists, the `apply_now` / `next_run` split that keeps additions from failing forever —
lives on those two pages. This page only says when to reach for them and what a review is for.

The older habit worth keeping: give the reviewer the request verbatim and the artifact with its
rendered evidence, never your notes, your plan commentary or an earlier verdict.

## Keep the reviewer read-only

Read-only means the reviewer never advances the walk, edits the artifact, or records a verdict
on your behalf. It still returns findings, and on the `review-output` page those findings carry
the verdicts that decide the run. What it must not do is act: move the cursor, change the file,
or decide that the task is finished.

Say this in the delegated prompt itself, in these terms. A brief that says "reader only, do not
call `ctt_workflow` or `ctt_task`, do not grade" and then pastes the Tier 1 criteria into the
prompt is asking for two incompatible things. The prohibition is correct for an input review -
grading is the output reviewer's job - but pasting the criteria reads as an instruction to grade
them. Given that contradiction a careful model refuses, and it refuses once per turn: one
measured input reviewer spent 106 messages and 534 seconds returning the same sentence - "I can't
grade Tier 1: the review scope explicitly prohibits advancing or grading the mission" - and
returned no findings at all, while its parent waited and spent its budget.

So keep the two questions apart in the prompt, and say which one this is. An input reviewer is
given the user's request and the plan, and asked whether the criteria are complete and correct -
`fix`, `redundant`, `missing`. It is not shown the criteria as a grading sheet and it is not
asked for a verdict; that is the output reviewer's page, on the artifact. Write the boundary as
what the reviewer is for, not only as what it may not do, and do not paste a Tier 1 list into an
input review's prompt where it will be read as a grade request.

If a reviewer reports that its scope forbids the thing you asked for, that is a defect in the
prompt: fix the prompt and rerun, do not retry the same contradictory instruction.

Make it answer in structured findings: what it saw, where (coordinates, frame or metric),
which criterion breaks, severity (blocking or polish), and a final PASS / PASS WITH POLISH /
FAIL.

Ask it to assume failure, to look for the disconfirming case before granting a pass, and to
report anything that feels wrong but is uncovered as a candidate criterion with a reason —
instead of inventing a requirement.

The builder must answer every finding — repair, or rebut with evidence — and may keep a
revision only if the findings strictly decrease; otherwise restore the previous snapshot.


## Both keys, one record

`review_loops` has two keys, `input` and `output`, and each carries the same shape: `planned`, `ran`,
and a `loops` list whose entries name the reviewer, the verdict, the findings keyed by criterion id, and
what was done about each. An empty `review_loops` at delivery means neither review happened, whatever
the transcript shows.

The reviewer is a sub-agent given the criteria as **text** - it does not begin its own mission, because criteria written
here are invisible to it there, and a loop recorded on another mission is not a loop on this one.

## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

             payload={"plan": {"review_process": ...}})

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Mandatory: this review runs as an independent sub-agent that is handed the material, and it is recorded

- The review **must** run as an independent sub-agent given the material as text (spawn it with `delegate_task`; it has not
  seen your reasoning). "No independent reviewer was available" is not an outcome: if `delegate_task`
  errors, find the cause, fix it, and report what happened.
- Then **write the loop** — a review that is not in the plan did not happen:

                payload={"plan": {"review_loops": {"input": {"planned": 1, "ran": 1,
                           "loops": [{"n": 1, "reviewer": "<delegated sub-agent>",
                                      "verdict": "PASS|FAIL",
                                      "findings": ["<criterion id>: <what it found>"],
                                      "disposition": "<what you changed, or why you rebutted it>"}]}}}})

- A verdict of FAIL means fix what it named and run another pass. Ending with an unaddressed FAIL,
  or with no recorded loop, is scored as a failed task — not as a blocked one.

## Where this node ends

The next node is the row **below this one** in the workflow's node table — open the table, take that
row, and open its node. Do not stop here because the artifact exists or the page was read: a page read
and not acted on is not progress.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: <what you actually did, in one sentence>
saw: <what you observed, not what you expect>
gap: <what is still open, or "none">
```

Take the number and name from the workflow's node table, since the same node sits at a different
number in different workflows. Append with `patch` (anchor on the file's last line and replace it with
that line plus this block) so earlier records are never truncated: `write_file` refuses to overwrite a
file it has not just read, and an overwrite is how a run loses every record above it.
See `nodes/required/checkpoint/guide.md` for the full rule.

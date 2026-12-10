# Input review: test the plan before building

Read this after the plan is checkpointed and before any artifact exists. This review judges the criteria and plan, not implementation.

## Preconditions and schema

First confirm the plan exists and has Tier 1 criteria, all tiers required by the request, and the canonical criterion fields exactly: `id`, `tier`, `statement`, `observable`, `relation_and_falsifier`, `evidence`. If the plan is missing or malformed, record `FAIL` with a `missing-plan` finding, return to `design-plan`, and do not record a pass.

## Reviewer and exact inputs

Use an independent sub-agent that has not seen the author's reasoning. Spawn it with `delegate_task` and give it the plan material below — never the mission ID alone. The reviewer runs in a separate session: it cannot call `ctt_task`, the mission state is not on its disk, and a goal that says only "review mission <id>" spends the whole budget discovering that and returns an abstention — one measured round paid 347 seconds for exactly that answer. The mission ID is context a human can trace, not the reviewer's means of access; the means of access is the text you paste. Do not start a new mission. Each loop uses a fresh reviewer. If `delegate_task` errors, find the cause, fix it, and report the failure — do not silently fall back. Only if independent review remains genuinely impossible, record `{ "n": 1, "reviewer": "self", "independent": false, "why": "<reason>" }` and label the review self-assessed, not independently approved.

State in the delegated goal what the reviewer is **for**, not only what it may not do. It is
reviewing the criteria themselves — are they complete, correct, and free of duplication — and it
answers with the three finding categories only. Put it that way: a goal that pastes the Tier 1
list and then says "do not grade" is asking for two incompatible things, and a careful model
refuses the contradiction instead of reviewing. One measured input reviewer spent 106 messages
and 534 seconds returning the same sentence — it could not grade Tier 1 because its scope
forbade grading — and returned no findings at all while its parent waited. The criteria are the
object of this review, not a grading sheet, and the goal should say so.

Say also that it must not call `ctt_workflow`/`ctt_task` and must not advance or begin a mission:
it inherits this plugin, and without that boundary it sees the same walk notices you do and
replies with workflow status instead of a review. That answer is a failed delegation, not a
review. If a reviewer reports that its scope forbids what you asked, that is a defect in your
prompt — fix the prompt and rerun rather than repeating the same contradictory instruction.

## It rules on the exam, and it may rewrite it

The reviewer is not advising you on your criteria; it is settling them. Say this plainly in its
goal: you wrote these criteria and you will be judged by them, so it may **approve** a criterion,
**drop** one, or **add** one you did not think of, and its set is the one that will be graded.

This is the difference between a review and a formality. Measured: one run committed five
criteria of its own invention and none of the task's stricter relations, so every check it ran was
one it could pass — the reviewer was asked to comment on them and returned no findings, and the
run closed against its own weaker exam. A criterion an arm chose for itself is not a requirement;
it is a preference that happens to be satisfiable.

Require the reviewer to return `criteria_review` alongside its findings — the criteria it accepts
after its amendments, not a commentary on yours:

```json
"criteria_review": {"reviewer": "<same sub-agent>",
                    "criteria": [{"id": "<id>", "tier": 1, "statement": "...", "observable": "...",
                                  "relation_and_falsifier": "...", "evidence": "..."}],
                    "dropped": ["<ids you claimed that it refused to accept>"],
                    "added": ["<ids it required that you had omitted>"]}
```

The rule that reads it refuses to proceed without one: a workflow that places this page before the
build will not close while the plan commits criteria this review has not ruled on, and the output
reviewer may only grade the accepted set. Your plan's `criteria` must become that set before you
build, so write the amendments back rather than pasting them into the notes and hope.

Give the reviewer exactly, as pasted text:
1. The user's request verbatim.
2. The plan as written: `core`, `frame`, `relations`, and Tier 1/Tier 2 criteria.
3. The explicit policy statement.

Do not include private reasoning, confidence, drafts, artifact, or a summary that could bias the review.

## The answer comes from this prompt, not from your machine

Say this in the delegated goal, in these terms: **everything you need is pasted below; do not go
looking for it.** Do not call `tool_search`, `tool_describe`, or `terminal`; do not list a
directory; do not open the artifact; do not parse it. An input review judges the criteria as
written, and the criteria are in the prompt.

Measured, because this is not a stylistic preference. A reviewer delegated to review criteria spent
its budget discovering the environment instead: it listed the run directory, read the brief, the
notes and the artifact, parsed the SVG for XML validity, and then searched for the plugin's own
grading tools - 470 seconds on that one search - while its goal said not to touch those tools.
It returned no findings. Across one round the delegated reviewers consumed 61% of the arm's wall
clock (village: 1827s of 3006s in six calls) and 75% in the next (city: 1618s of 2150s), which is
what put the arms against the 1800-second ceiling. The reviewers were not slow at reviewing; they
were busy doing something else.

If the material pasted below is genuinely not enough to judge the criteria, do not explore for it
and do not return an empty finding list: return
`"refusal": {"missing_input": "<the exact thing you needed>"}` and say which of the request, the
criteria, or the policy was absent or unreadable. A refusal that names its missing input is an
answer; an empty finding list after a minute of searching is not.

Ask it to compare every mandatory request with the criteria and return the following three categories, keyed by criterion ID where applicable:

- **`fix`** — incorrect, vague, unmeasurable, or unfalsifiable criterion. Quote it, explain the defect, and propose a correction.
- **`redundant`** — duplicate criteria or criteria that add no distinguishable observation.
- **`missing`** — a request-implied requirement with no criterion. Check relations as well as objects: contact, containment, sequence, alignment, and dependency can be missing even when all parts are listed.

Empty categories are valid only after checking the full brief and each criterion. Every fix should identify the failing field; reject schema synonyms.

## Record and resolve each loop

Write every loop to `plan.review_loops.input`; an answer only in the conversation is not the record. Preserve returned findings; do not silently omit disagreements—record a rebuttal alongside them. Keep `planned` and `ran` distinct and explain why they differ or why review stopped.

```json
{
  "review_loops": {
    "input": {
      "planned": 2,
      "ran": 1,
      "why_stopped": "converged / budget ended / user stopped",
      "loops": [
        {
          "n": 1,
          "reviewer": "<distinct delegated sub-agent>",
          "independent": true,
          "verdict": "FAIL",
          "fix": ["<criterion ids and corrections>"],
          "redundant": ["<criterion ids>"],
          "missing": ["<requirements and rationale>"],
          "criteria_review": {
            "reviewer": "<the same sub-agent>",
            "criteria": [{"id": "<id>", "tier": 1, "statement": "...", "observable": "...",
                          "relation_and_falsifier": "...", "evidence": "..."}],
            "dropped": ["<ids it refused>"],
            "added": ["<ids it required>"]
          },
          "note": "<what changed before the next loop>"
        }
      ]
    }
  }
}
```

Checkpoint the record on the mission that owns the criteria, in the main agent - the reviewer never writes it. A failed loop requires corrections and another fresh review; remove redundant criteria and cover missing requirements. Continue until findings converge or a stated stop reason applies. Do not begin building while known plan defects remain unresolved.

Then write the amendments back into `plan.criteria`: the accepted set, with the dropped ones gone
and the added ones present, each carrying the canonical fields. Two things read that set and
neither reads your intent — the output reviewer may only grade a criterion the input review
accepted, and `close(status="done")` refuses while the plan commits criteria this review has not
ruled on. A `criteria_review` that stays in the notes while `plan.criteria` keeps your original
weaker list is the one state that looks finished and cannot be graded.

## Where this page sits

The plan and its criteria have been reviewed and, where needed, fixed. The scope is now
frozen: what you build must satisfy these criteria and nothing invented later.

Next: **build**. Call `ctt_workflow(action="next")` and the build guide arrives with the
response. Build only what the reviewed criteria demand.

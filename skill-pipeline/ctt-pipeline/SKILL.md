---
name: ctt-pipeline
description: Use when a task needs the CTT 11-node walk, with two reviews and a written record.
---

# The CTT pipeline, as a skill

Eleven nodes, in this order, each one read before it is acted on. Read the node file, do what it says,
record what you did, then go to the next. The order is the point: authority and policy before the
plan, the plan before the criteria review, the criteria review before the build, the build before the
output review.

1. `references/01-authority.md`
2. `references/02-policy.md`
3. `references/03-contract.md`
4. `references/04-design-plan.md`
5. `references/05-review-input.md`
6. `references/06-build-write.md`
7. `references/07-build-verify.md`
8. `references/08-review-visual.md`
9. `references/09-review-output.md`
10. `references/10-delivery-emit.md`
11. `references/11-workflow-audit.md`

`references/opt-*.md` are optional nodes for material this task does not have. Read one when it
applies; do not read them to be thorough.

## Two files you must write, beside the artifact

The walk and the reviews are not a feeling you report in prose. They are two files in the working
directory, and the completion gate reads them. Write them as you go, not at the end.

**`walk.json`** - one entry per node, appended the moment the node is done:

```json
{"read": [
  {"page": "authority", "content_sha256": "<sha256 of references/01-authority.md>"},
  {"page": "policy",    "content_sha256": "<sha256 of references/02-policy.md>"}
]}
```

Each entry carries **evidence that the guide was in hand**, and there are two acceptable kinds:

- `tool_call_ids`: the id of the call that read it - but only if your tool results actually show you
  one. Measured on a real run: an arm wrote eleven page names and no ids and said why - "tool output
  does not provide the required read-call IDs". It was right; the ids never reached it. Do not invent
  one.
- `content_sha256`: the sha256 of the guide file you read. You can always get this - it is the file
  you are reading, and one shell call hashes all of them at once:

  ```sh
  sha256sum references/*.md
  ```

  The gate hashes the shipped guide itself and compares, so a digest proves you had the content, and a
  wrong one is caught. This is the evidence to prefer when your tool output carries no call ids.

An entry with neither is a page you named, not a page you read, and eleven of them count as zero.

**`reviewers.json`** - the two reviews, with the delegation that produced each:

```json
{"input":  {"reviewer": "<sub-agent>", "delegation_id": "deleg_...",
            "criteria_review": {"criteria": [{"id": "...", "tier": 1, "statement": "..."}],
                                "fix": [], "redundant": [], "missing": []}},
 "output": {"reviewer": "<sub-agent>", "delegation_id": "deleg_...",
            "grades": [{"id": "<criterion id>", "verdict": "met|failed|unverified",
                        "evidence": "<what you saw and where>"}]}}
```

A verdict needs no tool and no interface. It is text in the reviewer's reply, and you - the owner -
copy it into this file with the delegation id so a reader can find the sub-agent that produced it.

## Delegating the two reviewers

Spawn each with `delegate_task`, one at a time, and **paste** the brief below rather than composing
one. A composed brief is where this fails: measured on three topics, reviewers were handed a brief
that fused criteria review with grading the artifact, and they refused the contradiction - one for
lacking output evidence on an input review, one for conflating the two. Both were right to refuse.

**Two different delegation ids.** One delegation called twice is one reviewer, and the record is
refused for exactly that reason: an arm on round 85 spawned a single reviewer and put its id in both
slots, and `reviewers` answered `one delegation is one reviewer, and the criteria review and the
artifact review are not the same reading`. Spawn the criteria reviewer, take its answer, then spawn
the artifact reviewer as a separate delegation with its own id.

Before the build, for the criteria:

```
You are a reader, not the mission owner. There is no artifact yet and none is expected: do not ask
for one and do not review one. Do not call any tool - everything you need is below.
Your subject is the criteria and nothing else: are they complete, correct, free of duplication, and
do they measure what the brief asks for? You decide which of them are accepted - that decision is what
the build gets judged against, so returning an empty set is a refusal to do the review.
Return only this JSON:
{"criteria_review":{"criteria":[{"id":"<id>","tier":1,"statement":"<as accepted>"}],
                    "dropped":["<ids you refuse, with the reason in fix>"],
                    "added":[{"id":"<new id>","tier":1,"statement":"<criterion you require>"}],
                    "fix":[{"id":"<id>","why":"<what is wrong>"}],
                    "redundant":[{"id":"<id>","with":"<other id>"}],
                    "missing":[{"what":"<missing criterion>","why":"<why>"}],"notes":"<anything>"}}
Criteria (verbatim): <paste>
Brief (verbatim): <paste>
```

After the artifact exists, for the grades:

```
You are a reader, not the mission owner. Read only the artifact path named below. Do not change
anything. For each criterion give a verdict and say where on the artifact you saw it.
The word `met` means met and nothing else does: if you cannot point at it, the verdict is `failed` or
`unverified`, never a synonym for either, and never a generous yes.
Return only this JSON:
{"grades":[{"id":"<id>","verdict":"met|failed|unverified","evidence":"<what you saw, and where>"}],
 "notes":"<anything that does not fit>"}
Criteria (verbatim): <paste>
Artifact (path): <paste>
```

If a reviewer answers with workflow status, a refusal to grade, or an interface it says it lacks, that
is a bad prompt and not a bad reviewer: fix the brief and run it again. Do not record it as a pass and
do not grade your own work.

## Repair until the reviewer says `met`, or say why it cannot

The output review is not the end of the task; it is the list of what is wrong with it. A verdict that is
not `met` is a defect with a location, and stopping there delivers a known-broken artifact.

Measured on round 86: all three arms ran the whole architecture, recorded honest verdicts - 1 criterion
not met, 3 failed, 8 unverified - and then stopped. The records were correct and the artifacts were
unfinished, because nothing in this skill asked for the second pass.

So, after the output review:

1. Take every verdict that is not `met`. Each one names something and where it is.
2. Fix what can be fixed. For an `unverified`, the fix is usually to supply what the reviewer could not
   see - a missing label, a missing animation, a detail too small to read.
3. Run the output review again, as a new delegation, against the repaired artifact.
4. Stop when every Tier 1 criterion is `met`, or when a criterion cannot be met - and then say which
   one, why, and what you tried. An unreachable criterion reported is a result; one silently failed is
   a lie.

Three loops is enough for a task of this size; if a criterion is still not `met` after three, report it
rather than looping forever. What you must not do is deliver the first draft and record that it is
unfinished: the recording is honest, and the delivery is still unfinished.

## What "done" means

Every one of the eleven nodes has an entry in `walk.json` **with evidence it was read**, `reviewers.json`
holds an independent criteria review and an independent grade for every Tier 1 criterion, and the
artifact is the thing the brief asked for. A delivery missing either file is not a delivery with a
smaller record; it is an artifact graded by nobody but its builder.

### Check the two files before you stop

Read them back and answer these four, out loud in `NOTES.md`:

1. Does every entry in `walk.json.read` carry a `content_sha256` (or a `tool_call_id` if your tool
   output genuinely showed you one)? An entry with neither is a page you named, not a page you read,
   and this is the one the arms get wrong most often.
2. Does `reviewers.json.input.criteria_review` list the criteria that were accepted? An empty review is
   the same as no review: measured on two of three topics, an arm spawned the criteria reviewer and
   recorded nothing it said.
3. Does `reviewers.json.output.grades` have one entry per Tier 1 criterion, each reading exactly `met`
   or exactly `not met`? A gate accepts the word `met` and refuses everything else, including
   `looks fine` and `not met` spelled differently - and it refuses a `not met` verdict on a Tier 1
   criterion, because that is a failure you are reporting, not a pass.
4. Do both `delegation_id`s resolve? The gate looks for a directory the host created for that id; an id
   you made up is worse evidence than no id at all.
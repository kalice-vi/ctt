# Reflection: name the weakness and the change

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Read this after Verify, when the point is to improve the next pass rather than re-describe this one.

## What a retro has to contain

The main model reviews the actual instructions and work after artifact Verify: name each weakness and a concrete change, use only observed checks, rework and measured instruction or step counts, and do targeted research (license, version, dependency compatibility, actual tests) before proposing. Keep or reuse existing material; a child candidate needs two observed checks and one independent candidate test with actual coverage_before/coverage_after/regression_count integers. Instructions come before phases; completion metrics are not measured savings. Route core changes as a proposal only. Prefer keeping or reusing existing material. Propose a child candidate only with observed, hash-bound validation and no regression; route core changes as a proposal.


## The retro is only recursive if it reads evidence

Do not reconstruct the run from memory. A run that closed by claiming a throat
parts claimed in prose that are absent from the artifact cannot be trusted to
describe what went wrong in it. Read instead:

- both reviewers' findings, with their `apply_now` and `carry_forward` lists;
- the tool ledger: calls per step, failure rate per tool, and the share of the
  budget the protocol consumed rather than the work;
- what each step produced that a later step actually used.

Name redundant and idle steps with the count that proves it ("33 page advances,
12 refused, 0 guide reads"). A step whose output no later step consumed is
redundant; a step that ate a fifth of the budget and changed nothing is idle.

## What may be pruned, and by whom

Criteria may be added freely; removing one is a separate, evidenced act:

- A Tier-2 criterion may be retired only when the ledger shows it was graded at
  least three times across runs and never passed. State the ledger, not an opinion.
- A Tier-1 criterion may never be retired by you. It came from the user's words;
  dropping it needs the user's decision, recorded with date and reason.
- An added criterion carries its source (run id and the observation behind it).
  Criteria with no source are dropped from the next revision, not inherited.
- Every change to a workflow or node is versioned and attributable, and its effect
  is measured on the following run rather than asserted in this one.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

             payload={"plan": {"reflection": ...}})

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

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

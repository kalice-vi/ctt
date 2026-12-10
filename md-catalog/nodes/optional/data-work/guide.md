# Data work: shape, map, and reconcile

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Read the part you need. This replaces the separate transform / reconciliation / json-data
nodes, which each carried one sentence.

## Transform: define the shapes

Define the input shape, the output shape and the mapping rules between them. Preserve the
original input untouched so the transform can be re-run or reversed. Run a round-trip or
sample check and record the observed result.

## Reconcile: account for every difference

Align on keys and period, compare totals and line items, then classify each difference as
**timing**, **omission** or **error**. Cite the observed rows for each classification — an
unexplained difference is not reconciled.

## JSON output: write, read back, confirm

Write the requested keys and values, then read the file back and confirm it parses. Keep
output local and deterministic. This part is passive and eligible for Lite work.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

             payload={"plan": {"data_work": ...}})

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

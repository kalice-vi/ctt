# Data work: shape, map, and reconcile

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

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="data-work",
             payload={"plan": {"data_work": ...}})
    ctt_workflow(action="next", page_id="data-work", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Where this page ends

The page after this one is **`build-write`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

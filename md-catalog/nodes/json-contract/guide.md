# JSON contract: validate the shape before trusting the data

Read this when a deliverable is machine-readable and a downstream step will parse it.

Run nodes/json-contract/validate_json.py against a local JSON file. Catalog content never autoexecutes it; the host decides when to invoke it.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="json-contract",
             payload={"plan": {"json_contract": ...}})
    ctt_workflow(action="next", page_id="json-contract", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Where this page ends

The page after this one is **`build-write`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

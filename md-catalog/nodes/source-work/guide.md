# Source work: read what already exists

Read this when the inputs are existing files or an external interface you must understand
before changing them.

## Identify, then quote

Identify the source, its scope and its limits. Quote sparingly and attach a source ID to each
claim. Separate **observation** from **inference** — say which one you are giving.

## Map an external interface before coding against it

For an API or external schema: identify endpoints, request and response shapes,
authentication scope and failure modes. Verify at least one shape against a real or recorded
response rather than the documentation alone.

Never embed credentials in code, logs or a delivered artifact.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="source-work",
             payload={"plan": {"sources": ...}})
    ctt_workflow(action="next", page_id="source-work", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Where this page ends

The page after this one is **`design-plan`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.

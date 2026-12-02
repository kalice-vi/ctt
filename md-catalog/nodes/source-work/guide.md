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

When you have done that, advance:

`ctt_workflow(action="next", page_id=<this page>, source_tool_call_ids=[...])`

and read the page it names. Do not start the artifact from this page alone: the pages after
it carry the plan, the three tiers of criteria and the two review loops, and stopping here
leaves all of that unwritten.

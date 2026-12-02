# Test: when you cannot verify

Read this when the decisive check is unavailable. It is the honest exit, not a failure.

## Try one distinct route first

If a decisive verifier is unavailable, try a distinct permitted route before giving up.
Repeating the same unavailable check is not a second attempt.

## Then mark it, never pass it

If it still cannot be checked, mark that criterion **unverified** — blocking when the
criterion is essential, non-blocking when it is polish.

An unverified criterion is never reported as passed. Say which check was missing and what
would unblock it.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done that, advance:

`ctt_workflow(action="next", page_id=<this page>, source_tool_call_ids=[...])`

and read the page it names. Do not start the artifact from this page alone: the pages after
it carry the plan, the three tiers of criteria and the two review loops, and stopping here
leaves all of that unwritten.

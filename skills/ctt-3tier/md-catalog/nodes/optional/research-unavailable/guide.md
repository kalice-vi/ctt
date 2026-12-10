# Research: when the sources are not there

> **Before you leave this node, append one block to the mission file at**
> `C:\Users\Admin\AppData\Local\hermes\plugin-data\ctt\missions\<mission-id>\mission.md` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

## Record the gap, do not declare impossibility

If sources are unavailable, record the gap explicitly and test a different permitted route.
"Impossible" is a conclusion that needs evidence, and one blocked route is not evidence.

## Say what the gap costs

Name which criterion the missing source blocks: blocking if the claim cannot be made at all,
polish if it only weakens support. Never fill the gap with a plausible guess presented as a
fact.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

             payload={"plan": {"research_unavailable": ...}})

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

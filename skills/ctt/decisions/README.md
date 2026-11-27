# CTT typed Decision adapter

Admitted tasks run a real intake Gate before the deterministic tier router.
Workflow selection uses native closed-option choices over the current sibling
menu; a singleton eligible option is deterministic and has no fabricated receipt.
Every completed task assesses workflow fit. Standard/Controlled also require
independent Verify and Close; Lite uses observed verification and deterministic
close. Ordinary conversation and self-contained no-research answers bypass CTT.

Prefer `ctt_task(action="decision", phase="gate|verify|close")` in the host,
and `ctt_workflow` for workflow choices/fit. The bundled CLI and direct helper
use the same authoritative task state, not caller-edited JSON projections.

The native lane uses **POST `/v1beta/decisions`**, never `generateContent`.
Credentials come from public profile-scoped `agent.secret_scope.get_secret`
or an explicit host scope. The plugin never opens credential stores. Configure
`GEMINI_API_KEY` or `GOOGLE_API_KEY` with Hermes's own secret setup; no key ships.
A configured legacy host-model fallback is separately attributed and marked for
review, not counted as native inference or accepted as a workflow choice.
HTTP/auth/quota errors remain failures, not invented successful calls.

Read `ok`, `decision`, `confidence` and `needs_review`. Use the exact returned
option; failed/uncertain results do not authorize routing or external actions.
The journal deduplicates real request IDs. Attempts, successful inference,
usable decisions, exact-model calls, fixtures and failures are separate metrics.
No dry run or cached fixture counts as a real model call.

This adapter uses the Python standard library. Protocol details are in
`../references/decision-api.md`; progressive operation is in
`../references/workflow.md`.

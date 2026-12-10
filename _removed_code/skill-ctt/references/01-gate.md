# 01 — Admission and real task Gate

Prefer `ctt_task(action="decision", phase="gate")` when native tools are available; it uses the active host secret scope. Direct subprocess helpers below require a host-managed credential environment and must not open key files.

Before creating state/inference, ordinary conversation and self-contained questions with no research/live or local data/action bypass CTT. The local intake allow-list is conservative: unknown, mixed greeting+action, attachment, contextual request or risk stays admitted. Normal skill/tool/safety obligations remain.

For admitted work, use the supplied runtime ID and state path (SQLite authoritative). Capture intent, criteria, scope and constraints; run the real Gate helper before routing:
`python3 "<CTT_ROOT>/decisions/decision_call.py" --state "<runtime-state-path>" --phase gate`
Read ok, decision, next_step, confidence, needs_review.

**Use the tool, not a shell command.** `ctt_task(action="decision", phase="gate")` is the
Gate; it uses the active host secret scope and returns the receipt directly. The bundled
`decisions/decision_call.py` exists for hosts with no CTT tool registered — do not reach for
it first, because a shell route is refused on hosts that block inline script execution and the
Gate then never runs at all. If a shell attempt is refused, that is a route problem, not a
missing Gate: call the tool instead of concluding the Gate is unavailable.
Read ok, decision, next_step, confidence, needs_review. An unusable answer is not an approved verdict; do not invent NEW or a Decision receipt. For a new pyramid task, route with `main_fallback` to conservative Standard/Controlled guidance and continue authorized work; only completion approval remains pending review. Private goals are not uploaded by the bundled metadata packet.

NEW/CONTINUE and unapproved Gate outcomes on new pyramid tasks go to `references/09-router.md`, then `ctt_task(action="route")` (CLI route only if no CTT tool is registered). Routing is not optional and it is not a substitute for the workflow: after it, `ctt_workflow(action="menu")` opens the current gate and the plan comes from the node pages, not from this skill. Existing tasks retain their exact state/scope. SKIP is permitted only for an actually trivial no-work request; do not erase state or pretend verification after a late SKIP. Unknown input cannot waive user/host authority. A missing Decision cannot be called a successful inference.

Intake hooks create state; do not create a parallel scratch mission-state.json. Use checkpoints for semantic plan/evidence. On 429/auth/access errors, retain receipts, use bounded alternatives or report blocked honestly. No model grants side-effect permission.

## NEXT
After usable NEW/CONTINUE load 09-router, not Research blindly. For genuine blockers load07-close and report missing authority/access. Before high-impact action confirm target/scope and approval separately.

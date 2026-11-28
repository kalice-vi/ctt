# 07 - Close (Done / Blocked + Improve)

Prefer `ctt_task(action="decision", phase="close")` when native tools are available; it uses the active host secret scope. Direct subprocess helpers below require a host-managed credential environment and must not open key files.

## Direct runtime Close command
If native tool unavailable, run this as one direct standalone terminal command, not inside python -c/subprocess/loop or a shell chain:
`python3 "<CTT_ROOT>/scripts/task_cli.py" close --mission-id "<mission_id>" --status done`
The exact bundled current-task command is internal close bookkeeping. Other scripts, foreign IDs, unknown flags/chains still have write-ahead intents; prior unconfirmed external operations remain blocking.

## Selected policy first
For adaptive Lite with current passing evidence and no expanded work, close through runtime without a close inference. Standard/Controlled and legacy policies retain real Close. Audit selected coverage, not a minimum count. Latest failed/uncertain close verdict is never overridden. If remaining work requires escalation, use router first. This scopes the phase-call recipe below; final evidence still required.

## Required decision — close
Run this before claiming the final outcome, using current artifacts, verification and unresolved gaps:

`python3 "<CTT_ROOT>/decisions/decision_call.py" --state "<task-workspace>/mission-state.json" --phase close`

The helper builds a typed question and closed options from state, calls **gemini-decision-1** through `POST /v1beta/decisions`, and persists this phase receipt. Read `ok`, `decision`, `next_step`, `confidence` and `needs_review`; use the answer to choose the route, update state, then load that step. Do not pre-decide and ignore the output. On low confidence, gather evidence/escalate. A model does not authorize an irreversible action.

`--phase` does not invent evidence: save the actual facts/results in state first. Follow selected required phases; Lite uses actual verification and deterministic runtime close. Material new work escalates. Legacy phase_legacy keeps per-phase calls. Loading a file alone is not a required inference.

Finalize the mission with an honest, evidence-backed outcome.

## Preserve outcome authority
Do not call runtime close done when the latest model close is partial/blocked/replan or requires review. Resolve the gap with fresh evidence and a new legitimate decision, or keep partial. A same-input retry to obtain the desired label is not verification. Runtime enforces the latest close verdict.

## Completion decision (required)
Use the selected policy and the prescribed `--phase close` command above after
fresh source-linked verification. Never replace its question/options with custom
input. Lite uses deterministic runtime closure; Standard/Controlled require the
real phase decision. Read persisted attempts, exact-model successful inference,
valid decisions and failures without manually changing their counts.

## Close report
Before reporting, compare the **actual user outcome** with every essential criterion on the exact verified final artifact. A process decision, successful tool invocation or passing syntax check is not a substitute for a user-facing result. A required criterion left **unverified** is a blocking gap; choose partial/blocked instead of done, and state the next permitted check or unblock condition. Optional polish can remain when the essential outcome is proven; never delay closure indefinitely for an undefined ideal.
1. **Status:** `done` or `blocked` (or `partial` explicitly stated) — never claim done without verify evidence.
2. **What was delivered:** concrete artifacts/changes/results.
3. **Evidence:** key proofs (paths, outputs, checks ✅/⚠️/❌).
4. **Gaps/risks/next steps:** remaining work, assumptions, blockers, and exact unblock actions if blocked.
5. **Persist final semantic state:** record `verification` through ctt_task(action="verify") and checkpoint `progress`/`next_action`, then call `ctt_task(action="close", status="done|partial|blocked")`. Runtime rejects done without passing verification. Do not overwrite JSON/tracking yourself.

## Learning handoff (default main review)

After artifact Verify and the final page, use the bounded `ctt_workflow(action="review")`
path in `references/learning.md`, loaded on demand. The final tail is review →
targeted research if needed → propose → validate and independent review →
activate or retain the proposal. Activation needs two observed checks and one
independent candidate-hash-bound test; report completion metrics, not measured
savings. Native fit is an optional explicit metadata compare, and optional
`turn_origin()` provenance never fabricates an origin. This handoff never edits
shipped core.

## Recursive improvement (domain-agnostic, future missions)
Shipped CTT core, skills and references are immutable during ordinary tasks.
For a reusable process improvement, create a **proposal only** describing the
smallest change, rationale, affected files and required regression checks.
Store the proposal in task-scoped plugin data; do not edit the installed bundle.
All shipped-core changes require independent review and the authorized update
process after tests. A successful task or model decision does not grant update
authority. Locally learned nodes/workflows use the separate bounded candidate
validation/activation path; that path never rewrites shipped core.
Keep every proposal domain-neutral and exclude secrets, personal/business data,
local runtime identifiers and operational metadata.

## CONTINUE readiness
State must allow clean resume: `current_step_file` points to the right re-entry step (usually `05-execute`, `06-verify`, or `07-close` context in notes) if mission remains active/blocked.

---
## NEXT (required)
- **Done or blocked with report delivered:** no further step file to load. End turn with the close report.
- **User immediately provides unblock info / asks to continue now:** treat as CONTINUE → update state and `skill_view("ctt:ctt", state.current_step_file)` per `SKILL.md` gate.

## BRANCH
- Evidence gap discovered while writing close report → `skill_view("ctt:ctt","references/06-verify.md")`
- New scope requested → this is a NEW mission (gate in `SKILL.md`), do not silently extend a closed mission

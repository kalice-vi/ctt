# 04 - Design (Workflow & Loop)

Prefer `ctt_task(action="decision", phase="design")` when native tools are available; it uses the active host secret scope. Direct subprocess helpers below require a host-managed credential environment and must not open key files.

## Event-driven decision — design
For runtime state with `workflow.decision_policy` equal to `event_driven` or `adaptive`, call this phase only for a material judgment, ambiguity, failed assumption or replan. Deterministic ready-to-next-step transitions are checkpointed through ctt_task without an extra inference. Legacy states keep the per-phase rule below.

Run this after recording the executable plan, before starting execution:

`python3 "<CTT_ROOT>/decisions/decision_call.py" --state "<task-workspace>/mission-state.json" --phase design`

The helper builds a typed question and closed options from state, calls **gemini-decision-1** through `POST /v1beta/decisions`, and persists this phase receipt. Read `ok`, `decision`, `next_step`, `confidence` and `needs_review`; use the answer to choose the route, update state, then load that step. Do not pre-decide and ignore the output. On low confidence, gather evidence/escalate. A model does not authorize an irreversible action.

`--phase` does not invent evidence: save the actual facts/results in state first. Use selected policy: deterministic skips are checkpointed; material semantic branches require a real call. Lite escalates before research, uncertainty or failures. Legacy phase_legacy keeps per-phase calls; loading a file is not itself a reason for inference.

Turn strategy/research into an executable, verifiable plan. Skip for trivial one-shot tasks (record `skip_design`).

## Design checklist (distilled: workflow automation + safe loops)
1. **Suitability & scope (when automating):** assess repetitiveness, rule clarity, data availability, error tolerance, and stakes. Keep high-stakes judgment/approval human-owned (HITL); automate low-risk/recoverable parts first.
2. **Decidable goal & boundaries:** set machine-checkable done criteria where possible (tests, diff, counts, artifact/exit, reconciliation). Define what must NOT happen (anti-Goodhart/guardrails).
3. **Workflow blueprint:** trigger/inputs, agents/roles + tools, flow (sequential/parallel/conditional), state/memory handoff, outputs/artifacts and ownership. Define the **first usable artifact** or smallest end-to-end slice that demonstrates the core user outcome; check it before polish or feature expansion. This is a staging result, not a completion claim.
4. **Reliability & loop damping:** retries with cap/backoff, fallback/escalation, idempotence where relevant, hard stop on repeated *unchanged* failure. No unbounded spin; after a failed path, diagnose evidence and try a different authorized path rather than abandoning a feasible outcome.
5. **Verification plan (for 06):** independent/deterministic checks preferred (build/type/lint/tests, diff review, runtime/smoke, security/sanity, external read-back/reconciliation) and evidence to collect. Map every user-visible criterion to a decisive observation on the actual artifact, including an adversarial counterexample where appropriate; cosmetic or subjective criteria need a real review surface, not a syntax proxy.
6. **Risk, HITL & rollback:** classify reversible/internal vs external/irreversible actions; require confirmation for high-stakes side effects; define rollback/compensation and failure handling.
7. **State update:** write `plan`, `boundaries`, `hitl`, `fallback` into `mission-state.json`.

## Rules
- Prefer reconciliation to external facts over self-assertion when possible.
- Front-load clarifications; do not rely on mid-run mind-reading.
- Keep plan minimal but sufficient — no speculative architecture.

---
## NEXT (required)
Update `current_step_file`, then `skill_view("ctt:ctt","references/05-execute.md")`

## BRANCH
- Design reveals strategy gap/tradeoff unresolved → `skill_view("ctt:ctt","references/03-strategy.md")`
- Design reveals missing facts → `skill_view("ctt:ctt","references/02-research.md")`
- Cannot design a safe/verifiable path → `skill_view("ctt:ctt","references/07-close.md")` (blocked with reasons/options)

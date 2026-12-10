# 04 - Design (Workflow & Loop)

Prefer `ctt_task(action="decision", phase="design")` when native tools are available; it uses the active host secret scope. Direct subprocess helpers below require a host-managed credential environment and must not open key files.

## Event-driven decision — design
For runtime state with `workflow.decision_policy` equal to `event_driven` or `adaptive`, call this phase only for a material judgment, ambiguity, failed assumption or replan. Deterministic ready-to-next-step transitions are checkpointed through ctt_task without an extra inference. Legacy states keep the per-phase rule below.

Run this after recording the executable plan, before starting execution:

`python3 "<CTT_ROOT>/decisions/decision_call.py" --state "<task-workspace>/mission-state.json" --phase design`

The helper builds a typed question and closed options from state, calls **gemini-decision-1** through `POST /v1beta/decisions`, and persists this phase receipt. Read `ok`, `decision`, `next_step`, `confidence` and `needs_review`; use the answer to choose the route, update state, then load that step. Do not pre-decide and ignore the output. On low confidence, gather evidence/escalate. A model does not authorize an irreversible action.

`--phase` does not invent evidence: save the actual facts/results in state first. Use selected policy: deterministic skips are checkpointed; material semantic branches require a real call. Lite escalates before research, uncertainty or failures. Legacy phase_legacy keeps per-phase calls; loading a file is not itself a reason for inference.

Turn strategy/research into an executable, verifiable plan. Skip for trivial one-shot tasks (record `skip_design`).

## Adaptive top-down plan (Snowflake-inspired, not a fixed template)
For substantial, unfamiliar, creative or interdependent work, checkpoint a
compact plan **before** the main artifact. Keep `steps`, `hitl`, `fallback` for
compatibility; add the semantic fields below through `ctt_task(action="checkpoint")`.
The SQLite journal owns revisions; do not set `revision` or `history` yourself.

1. **Core:** name the result and its value in one sentence. Record independent
   `criteria`, `boundaries`, and unknowns separately: one sentence cannot hide
   competing user outcomes or high-stakes restrictions.
2. **Frame:** name the major outcome parts before detailing any one part.
   Cover the whole deliverable; three to five is a useful prompt, never a
   validator. Identify an owner/check for each essential outcome. Checkpoint
   `frame` together with `core` and read it back **before** the first artifact;
   a core plus a list of steps is not the whole-outcome frame.
3. **Relationships:** map only consequential interfaces as short typed lines:
   `A —[handoff/dependency/shared constraint/conflict/feedback]→ B;
   contract; observable integration check`. In structured plans use `relations`
   with `from`, `to`, `type`, `contract`, `check` pointing to named `frame`
   members. Mark independent branches as independent; no invented arrows or
   mandatory diagram. Test the *connections*, not merely isolated parts.
4. **Detail nearest branch:** record its inputs/outputs, dependencies, reuse
   candidate, major risk and exit check. Keep distant parts at milestone level;
   complete a coherent frame first rather than polishing a leaf. If one
   unknown could invalidate the frame, run a bounded risk probe now and revise
   the affected higher layer, even before other branches are detailed.
5. **First usable artifact:** define the smallest end-to-end slice that
   demonstrates the core user value on its real consumption surface. A stub
   that merely runs is not a passing MVP. Reserve an evidence-linked check
   before feature expansion or optional polish.
6. **Quality/stop:** distinguish essential quality from optional polish; set
   a bounded repair budget and stopping rule. Local defects get local repair;
   structural defects require replan at the layer whose assumption failed.
   Recheck the exact final bytes after any repair. The agent's desire to
   perfect a result is not authorization to run an unbounded loop.

For substantial or subjective work, state each decisive criterion in terms of
the outcome the user can actually consume, including technical correctness and
usability or perceived quality where relevant. When a real tradeoff exists,
name the chosen approach, a materially different alternative and a falsifier:
an observation that would make the choice wrong. Do not manufacture a fixed
number of alternatives for a clear one-step task. Reserve a bounded observation
and repair pass on the actual artifact; passing a plan schema is not a quality
verdict. Keep risk, approval and specialist-skill boundaries unchanged.

For Lite or truly one-step work use the smallest useful criterion and action;
do not generate a decorative frame or a diagram. A plan shape alone cannot
prove quality: test user-visible outcomes and compare time/cost on diverse
task families before claiming that this planning method outperforms a simpler
one. The relation map is a *hypothesis* until that evaluation exists.

## Design checklist (distilled: workflow automation + safe loops)
1. **Suitability & scope (when automating):** assess repetitiveness, rule clarity, data availability, error tolerance, and stakes. Keep high-stakes judgment/approval human-owned (HITL); automate low-risk/recoverable parts first.
2. **Decidable goal & boundaries:** set machine-checkable done criteria where possible (tests, diff, counts, artifact/exit, reconciliation). Define what must NOT happen (anti-Goodhart/guardrails).
3. **Workflow blueprint:** trigger/inputs, agents/roles + tools, flow (sequential/parallel/conditional), state/memory handoff, outputs/artifacts and ownership. Define the **first usable artifact** or smallest end-to-end slice that demonstrates the core user outcome; check it before polish or feature expansion. This is a staging result, not a completion claim.
4. **Reliability & loop damping:** retries with cap/backoff, fallback/escalation, idempotence where relevant, hard stop on repeated *unchanged* failure. No unbounded spin; after a failed path, diagnose evidence and try a different authorized path rather than abandoning a feasible outcome.
5. **Verification plan (for 06):** independent/deterministic checks preferred (build/type/lint/tests, diff review, runtime/smoke, security/sanity, external read-back/reconciliation) and evidence to collect. Map every user-visible criterion to a decisive observation on the actual artifact, including an adversarial counterexample where appropriate; cosmetic or subjective criteria need a real review surface, not a syntax proxy.
6. **Risk, HITL & rollback:** classify reversible/internal vs external/irreversible actions; require confirmation for high-stakes side effects; define rollback/compensation and failure handling.
7. **State update:** checkpoint `plan`, `boundaries`, `hitl`, `fallback` through `ctt_task`; `mission-state.json` is a derived read-only projection.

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

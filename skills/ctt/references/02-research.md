# 02 - Research (R0 / RΔ)

Prefer `ctt_task(action="decision", phase="research")` when native tools are available; it uses the active host secret scope. Direct subprocess helpers below require a host-managed credential environment and must not open key files.

## Event-driven decision — research
For runtime state with `workflow.decision_policy` equal to `event_driven` or `adaptive`, call this phase only for a material judgment, ambiguity, failed assumption or replan. Deterministic ready-to-next-step transitions are checkpointed through ctt_task without an extra inference. Legacy states keep the per-phase rule below.

Run this after gathering evidence, before any artifact write or handoff to a next step:

`python3 "<CTT_ROOT>/decisions/decision_call.py" --state "<task-workspace>/mission-state.json" --phase research`

The helper builds a typed question and closed options from state, calls **gemini-decision-1** through `POST /v1beta/decisions`, and persists this phase receipt. Read `ok`, `decision`, `next_step`, `confidence` and `needs_review`; use the answer to choose the route, update state, then load that step. Do not pre-decide and ignore the output. On low confidence, gather evidence/escalate. A model does not authorize an irreversible action.

`--phase` does not invent evidence: save the actual facts/results in state first. Use selected policy: deterministic skips are checkpointed; material semantic branches require a real call. Lite escalates before research, uncertainty or failures. Legacy phase_legacy keeps per-phase calls; loading a file is not itself a reason for inference.

Ground the mission in facts before strategy/design/execute. Treat unfamiliar work as an unknown to investigate, not as evidence of personal competence. Learn only as deeply as the task needs: identify the decisive user outcome, the risky assumption most likely to fail, and an independent check that could contradict the proposed approach. Do not claim expertise from a checklist or from a source you did not read.

## Do
1. **Read state & contract context** (already loaded). Confirm goal, constraints, known evidence. For each material unknown, name what observation would resolve it and what remains unverified.
2. **Gather facts with tools:** read relevant files, search codebase/docs, inspect current system state, check existing skills/workflows/artifacts. Batch independent reads. Seek primary sources and contrary evidence where a mistaken assumption could change the outcome; preserve source IDs, limits and contradictions. Stop researching when the next safe, reversible action is grounded, not at an arbitrary time or call quota.
3. **R0 (new/unclear):** establish baseline — what exists, where, interfaces, current behavior, risks. If the outcome depends on specialist knowledge, load the relevant specialist skill or authoritative source before implementing, then test that understanding against the actual environment. CTT itself is not domain expertise.
4. **RΔ (continue/change/failure):** focus on what changed, new evidence, failing assumption, or delta since last checkpoint; investigate a failure before repeating a call unchanged.
5. **Reuse before inventing:** search existing local code, tools, installed skills, public documentation and vetted libraries/artifacts before building a duplicate. Prefer a directly suitable, authorized option. Before adopting outside material, check provenance, license, compatibility, dependencies, security/privacy, and behavior on the actual task. If no candidate fits, create the smallest missing piece; no web upload of private inputs by default.
6. **Record:** checkpoint semantic evidence, remaining unknowns, rejected alternatives, reuse decision and next action through ctt_task **before** writing the main artifact. When candidates are numerous, load `references/08-context.md` and use ctt_context for source-preserving relevance/coverage recommendations; private input stays local.

## Rules
- Do not invent files, APIs, results, or causes. Label assumptions explicitly.
- If required info is missing and not retrievable, note it as a blocker/gap (ask only when necessary).
- Keep notes compact and source-linked.

---
## NEXT (required)
For deterministic readiness, checkpoint the next step. For consequential unresolved choice run the real research phase helper, honor its choice/confidence, and load its destination before implementation. Research is read-only. Options:
- **Ambiguous choice, tradeoffs, or high-stakes/irreversible action:** `skill_view("ctt:ctt","references/03-strategy.md")`
- **Clear approach but non-trivial/multi-step work needs plan/guardrails:** `skill_view("ctt:ctt","references/04-design.md")`
- **Simple, low-risk, well-understood task with enough evidence:** `skill_view("ctt:ctt","references/05-execute.md")`

## BRANCH
- Critical fact missing and cannot proceed safely → `skill_view("ctt:ctt","references/07-close.md")` (blocked, report gap honestly)
- Research reveals mission is trivial/already answered → SKIP/close via `07-close.md` with evidence
- User corrected a core assumption → stay in RΔ, update state, then re-route via this NEXT/BRANCH

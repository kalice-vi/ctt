# 03 - Strategy (Council)

Prefer `ctt_task(action="decision", phase="strategy")` when native tools are available; it uses the active host secret scope. Direct subprocess helpers below require a host-managed credential environment and must not open key files.

## Event-driven decision — strategy
For runtime state with `workflow.decision_policy` equal to `event_driven` or `adaptive`, call this phase only for a material judgment, ambiguity, failed assumption or replan. Deterministic ready-to-next-step transitions are checkpointed through ctt_task without an extra inference. Legacy states keep the per-phase rule below.

Run this after framing alternatives and tradeoffs, before choosing the next phase:

`python3 "<CTT_ROOT>/decisions/decision_call.py" --state "<task-workspace>/mission-state.json" --phase strategy`

The helper builds a typed question and closed options from state, calls **gemini-decision-1** through `POST /v1beta/decisions`, and persists this phase receipt. Read `ok`, `decision`, `next_step`, `confidence` and `needs_review`; use the answer to choose the route, update state, then load that step. Do not pre-decide and ignore the output. On low confidence, gather evidence/escalate. A model does not authorize an irreversible action.

`--phase` does not invent evidence: save the actual facts/results in state first. Use selected policy: deterministic skips are checkpointed; material semantic branches require a real call. Lite escalates before research, uncertainty or failures. Legacy phase_legacy keeps per-phase calls; loading a file is not itself a reason for inference.

Use when the path is ambiguous, tradeoffs matter, or risk/stakes are high. Skip for obvious low-risk tasks (record `skip_strategy` in state).

## Process (distilled council)
1. **Frame the real question:** what are we deciding, constraints, success criteria. If vague and material, ask one clarifying question.
2. **Gather compact context:** only relevant evidence/snippets/metrics from research.
3. **Architect position (first, your own):** recommendation, 3 reasons, main risk.
4. **Challenge perspectives (lightweight or delegated):** consider Skeptic (assumptions/simpler alternative), Pragmatist (speed/operability), Critic (failure modes/edge cases). Use `delegate_task` for independent challenge only when value justifies cost; otherwise reason explicitly through each lens. If delegating, give each challenger only the decision question + compact relevant context (no full history) to reduce anchoring.
5. **Synthesize:** consensus, strongest dissent, premise check, final recommendation. If dissent changes recommendation, say so.
6. **Record in state:** `decisions`, chosen option, risks, HITL/approval needs.

## Rules
- Decision-making under ambiguity, not implementation detail.
- Do not hide disagreement; include strongest dissent.
- Irreversible/external/high-stakes actions require explicit confirmation point or HITL in plan.
- Anti-anchoring: evaluate alternatives on evidence, not momentum.

---
## NEXT (required)
Update `current_step_file`, then:
- **Non-trivial execution needs workflow/loop/rollback design:** `skill_view("ctt:ctt","references/04-design.md")`
- **Plan is clear and simple enough to execute safely now:** `skill_view("ctt:ctt","references/05-execute.md")`

## BRANCH
- Strategy shows assumption/fact is wrong or missing → `skill_view("ctt:ctt","references/02-research.md")` (RΔ)
- Decision requires user approval before proceeding → record blocker/HITL and `skill_view("ctt:ctt","references/07-close.md")` if cannot proceed now; else proceed to 04/05 with HITL noted
- New major option discovered → stay in 03, update decision

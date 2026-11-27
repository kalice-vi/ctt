# 05 - Execute

Prefer `ctt_task(action="decision", phase="execute")` when native tools are available; it uses the active host secret scope. Direct subprocess helpers below require a host-managed credential environment and must not open key files.

## Event-driven decision — execute
For runtime state with `workflow.decision_policy` equal to `event_driven` or `adaptive`, call this phase only for a material judgment, ambiguity, failed assumption or replan. Deterministic ready-to-next-step transitions are checkpointed through ctt_task without an extra inference. Legacy states keep the per-phase rule below.

Run this after each meaningful work unit (not every tiny edit), before continuing, replanning or handing off to verification:

`python3 "<CTT_ROOT>/decisions/decision_call.py" --state "<task-workspace>/mission-state.json" --phase execute`

The helper builds a typed question and closed options from state, calls **gemini-decision-1** through `POST /v1beta/decisions`, and persists this phase receipt. Read `ok`, `decision`, `next_step`, `confidence` and `needs_review`; use the answer to choose the route, update state, then load that step. Do not pre-decide and ignore the output. On low confidence, gather evidence/escalate. A model does not authorize an irreversible action.

`--phase` does not invent evidence: save the actual facts/results in state first. Use selected policy: deterministic skips are checkpointed; material semantic branches require a real call. Lite escalates before research, uncertainty or failures. Legacy phase_legacy keeps per-phase calls; loading a file is not itself a reason for inference.

Carry out the plan with tools. Make real progress each turn; do not narrate intent without acting.

## Execution loop
1. **Load context:** state, plan, goal, boundaries, HITL/fallback.
2. **Act:** run the next concrete step (read/search/patch/write/terminal/delegate as appropriate). Batch independent calls.
3. **Checkpoint after each meaningful step:** runtime observes every tool result automatically. Use `ctt_task(action="checkpoint", payload={progress,evidence,next_action})` for semantic results/verdict and source-backed next action (`continue|replan|assumption_wrong|blocked|ready_to_verify`). Raw tool success is not a verification verdict.
4. **Respect boundaries:** no out-of-scope/destructive/irreversible side effects without required confirmation. For external state changes, verify by read-back when feasible.
5. **Handle failure:** diagnose from actual output, try bounded alternative. On repeated failure, stop spinning → replan/branch/block.
6. **Persist:** update `progress`, `evidence`, `current_step_file`, `next_action` in state.

## Delegation (optional)
- Use `delegate_task` for independent, context-heavy, or parallelizable subtasks. Provide full context, expected output, and constraints. Verify child results/evidence before trusting.

---
## NEXT (required)
- **Work unit done or claim ready:** update state and `skill_view("ctt:ctt","references/06-verify.md")`
- **More execution steps remain and verdict is continue:** stay in 05 (ensure `current_step_file` remains 05) and proceed with next action

## BRANCH
- **`replan` / plan no longer fits:** `skill_view("ctt:ctt","references/04-design.md")`
- **`assumption_wrong` / missing facts:** `skill_view("ctt:ctt","references/03-strategy.md")` or `references/02-research.md` (pick closest root cause)
- **Blocked (permissions, quota, missing access/info, unrecoverable error):** `skill_view("ctt:ctt","references/07-close.md")`
- **High-stakes action needs confirmation not yet obtained:** pause, report clearly; if cannot continue this turn → `references/07-close.md` with status/next step

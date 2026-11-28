# 00 - Contract (load once at gate)

Canonical schemas for CTT. **Load once after gate (NEW/CONTINUE) and keep in context.** Do not reload every step unless context was compacted/lost.

## Runtime authority

After usable Gate, `ctt_task(action="route")` persists the policy-owned Lite/Standard/Controlled tier. Generic checkpoint cannot rewrite tiers or required phases. `references/09-router.md` supplies selected next steps.

`ctt_task(action="status")` returns the runtime-owned `mission_id`, `state_path` and `checkpoint_version`. SQLite journal is authoritative; JSON is a read-friendly projection. Use the supplied path, not a second ad-hoc state. Task intake hooks and post-tool observation hooks write checkpoint events automatically. Plan, evidence interpretation, verification and next action are explicit semantic updates through `ctt_task(action="checkpoint", payload={...})`.

- `step`: enter the next allowed step before acting.
- `checkpoint`: merge plan/constraints/evidence/progress/next_action; never set verification result or overwrite IDs/session/receipt tracking.
- If native tools are absent, use the bundled task_cli and inspect its `state` envelope. Never modify mission-state.json directly; it is regenerated from SQLite.
- `verify`: record result/checks/gaps. Passing checks must reference observed `source_tool_call_id` values; unknown references, blocking gaps and bare self-reported pass are rejected. Verification resolves handles against tool_observed journal events, never caller-written semantic progress or imported projections. This proves provenance linkage, not semantic correctness by itself.
- `close`: persist done/partial/blocked; done requires passing verification and an unambiguous model close verdict if one exists.
- A checkpoint does not authorize a side effect, prove readback or restart a process. Resume reads last confirmed operation and next action; unconfirmed external writes require inspection before retry.

## mission-state.json (derived per-task projection)
```json
{
  "mission_id": "string",
  "title": "string",
  "status": "active|verifying|done|blocked",
  "route": "NEW|CONTINUE",
  "current_step_file": "references/02-research.md",
  "goal": "decidable outcome",
  "boundaries": ["must not do ..."],
  "constraints": [],
  "assumptions": [],
  "evidence": [{"step":"02","claim":"...","source":"tool/path/output"}],
  "decisions": [{"step":"03","choice":"...","why":"...","risks":["..."]}],
  "plan": {"steps":[],"hitl":[],"fallback":"...", "core":"...",
           "criteria":[],"frame":[],"relations":[],"first_slice":"...",
           "quality":{"required":"...","stop":"...","optional_budget":"..."}},
  "progress": [{"step":"05","action":"...","result":"ok|fail","note":"..."}],
  "verification": {"checks":[],"result":"pass|fail|partial","gaps":[]},
  "next_action": "string",
  "updated_at": "ISO-8601"
}
```
Rules:
- Update `current_step_file` **before** loading/moving to that step.
- Append evidence/progress; never claim success without a `source`.
- One mission = one state file. New mission => re-init (archive old state if needed).
- For substantial plans only: checkpoint `core`, separate `criteria` and `boundaries`, whole-outcome `frame`, and consequential `relations` with `from`, `to`, `type`, `contract`, `check`. Endpoints name frame parts. No fabricated edges for independent parts and no forced section/branch count. Detail only the nearest branch; `first_slice` and `quality` name the first real check and bounded stopping rule. The registry owns a bounded `plan.revision/history` trail; never set or trust caller-provided revision/history. Legacy `steps/hitl/fallback` remains readable and Lite needs no ornamental plan.

## Decision packet (when asking/recording a decision)
- `question`: what is decided and what success looks like
- `context`: short facts/evidence already observed (with sources)
- `options`: 2-4 reasonable choices plus tradeoffs
- `risks`: main risks and points needing human approval
- `recommendation`: recommended choice and why

## Checkpoint/result (execute/verify)
- `done_criteria`: machine-checkable completion conditions, when available
- `observed`: actual observed output/evidence
- `delta`: remaining gaps
- `verdict`: continue | replan | assumption_wrong | blocked | done
- `next_step_file`: file to load next

## Evidence & reporting
- Evidence = tool output, file path, command result, diff, test log, URL/content read. Never use memory instead of evidence.
- Report honestly: verified, partial/assumed, or failed/not done. State remaining blockers/risks.

---
## NEXT (required)
The contract is loaded. Return to the router/state to choose the next step:
- **NEW:** load `references/09-router.md` and route after a usable Gate.
- **CONTINUE:** `skill_view("ctt:ctt", state.current_step_file)`.
- **Detailed gate/quota/fallback:** `skill_view("ctt:ctt", "references/01-gate.md")`.

## BRANCH
- State lost after compaction → read `mission-state.json` from disk; if absent, return to the Gate in `SKILL.md`.
- Direct answer only (SKIP) → no contract/state needed.

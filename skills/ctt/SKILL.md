---
name: ctt
description: "Use when creating or modifying artifacts, apps, scripts, documents or systems; fixing, debugging, researching, investigating, planning, automating, or completing multi-step work. Required for admitted tasks, ambiguous choices, risky actions and continuation. Ordinary conversation and self-contained general questions needing no research or action are exempt."
version: 5.1.0
---

# CTT — Complete The Tasks

> The `version: 5.1.0` above is the version of this skill text. It is
> independent of the plugin release (3.3.6) and has never tracked it.

**First action for any admitted task: call the workflow, not the file.**

```
ctt_workflow(action="menu")
```

That opens the gate for the current task and returns the choices. Then `rank`, `inspect`,
`select` one, and `ctt_workflow(action="page", page_id=<first page>)` returns that node's
guidance — one page at a time, `next` after each with evidence. Do this **before** writing
any artifact. Reading this skill and then producing the file by hand is a failure of the
skill, not a shortcut: the pages carry the domain guidance and this text does not.

If a call returns `NEXT: ...`, do the call it names. If it fails, read the error and adjust —
the tool accepts an empty object and defaults to `status`, so `{}` is always safe to start.

Use a workflow proportional to the work. Evidence defines completion; call counts do not. CTT orchestrates work, not domain expertise or user authority. Treat important assumptions as unproven until checked; seek relevant expertise and existing reusable work before inventing. Produce a first usable result early, repair it on observed failures, and critically verify the actual user outcome before claiming done.

## Admission — before CTT state or inference

**Bypass CTT** for greetings, thanks and social chat; self-contained definitions, arithmetic, translation or rewriting that need no research, live/local data, artifact or action. Answer directly. Normal tool, specialist-skill and safety requirements still apply.

**Use CTT** for artifact creation/changes, research or inspection, multi-step work, continuation, ambiguous contextual requests, high stakes or external effects. A greeting followed by a task is a task. An attachment or unfamiliar request is not evidence of simplicity. When uncertain, admit rather than silently skip required work.

The runtime supplies either `CTT bypass` or an isolated task handle. Respect bypass for this turn; do not resume an older mission just to log a social answer. Standalone use applies the same rules. Never upload raw private goals/memories/evidence to classify them.

## Admitted task: Gate → Router → work

1. Invoke `ctt:ctt`, read the exact runtime task via `ctt_task(action="status")`, and load `references/00-contract.md` once. SQLite is authoritative; do not write the derived state JSON.
2. Run the real Gate with `ctt_task(action="decision", phase="gate")` so the
   host supplies the active profile secret scope. Read `ok`, `decision`,
   `confidence`, `needs_review`. An uncertain or missing Decision is not an approved verdict, but does not stop the main model. New pyramid tasks can use `route_source=main_fallback` to load conservative Standard/Controlled guidance; keep working on authorized steps and preserve the unresolved decision for later review.
   If native tools are unavailable, use bundled `scripts/task_cli.py decision
   --mission-id <id> --phase gate` in a host-managed environment. A standalone
   subprocess without public credentials must report unavailable, never open a
   credential file or invent an inference.
3. For usable NEW/CONTINUE **or** a new pyramid task whose Decision needs review, load `references/09-router.md` and call `ctt_task(action="route")`. If custom tools are absent:
   `python3 "<CTT_ROOT>/scripts/task_cli.py" route --mission-id "<mission_id>"`
   Read `response.state.workflow.tier`. Do not assign your own tier or edit required phases. The router is code-owned; it does not add a pointless model call.
4. Load only the selected branch before action. For substantial work the
   top-down plan is a requirement, and where it comes from depends on the task:
   a pyramid task reads it from its workflow nodes (step 4a below); a task
   without `pyramid.required` uses the adaptive plan in
   `references/04-design.md` — core outcome, whole-result frame, consequential
   typed relations, then the nearest branch and a checked first usable slice.
   Either way, checkpoint the **frame with the core** and read it back; a core
   plus a step list without the frame is not a completed substantial plan. Use
   full step paths such as `references/04-design.md` with
   `ctt_task(action="step")`, never `"04"`.
   Lite stays light.
   The runtime records plan revisions; it cannot judge whether the plan is wise.
4a. **Pyramid tasks read the plan from nodes.** For a new host task with
   `pyramid.required`, the plan comes from the
   workflow catalogue, not from this skill.
   A shell command that gets refused — inline script execution blocked, `not a git
   repository`, a missing interpreter — is not evidence that CTT is unavailable. Every CTT
   step below has a tool form (`ctt_task`, `ctt_workflow`); if a shell route fails, use the
   tool and keep going. Never abandon the workflow and write the artifact by hand because a
   shell call failed. The plan comes from: `ctt_workflow(action="menu")` opens
   only the current gate, `rank` scores its siblings, `inspect` reads one short
   preview, then `select(choice_id, rationale)` — repeat on the children a
   selection exposes. Do not trust the ranking; be meticulous and critical.
   If none fits, `compose(title, node_sequence, new_nodes, rationale)` records a
   task-local procedure and continues immediately.
   **Then read the nodes, in order.** `ctt_workflow(action="page",
   page_id=<first page from select>)` returns the step's `node_id` and its
   `guide`. Read that guide, do the step, and advance with
   `ctt_workflow(action="next", page_id=..., source_tool_call_ids=[...])`; each page
   carries an `open when` condition. When that condition is false, advance past the
   page anyway and say which condition was false — a page skipped in silence is a page
   that was never read, and the walk is not finished until a page reports
   `terminal: true`. The pages are cheap; abandoning the walk to produce the artifact
   by hand is the failure this tool exists to prevent.
   The guides are the working instructions — a page whose guide you skipped is a
   step you did not actually follow, and `references/04-design.md` no longer
   holds the planning guidance you need. `references/workflow.md` documents the
   tool's arguments in full.
   **Lite:** criterion → Execute → actual checks → explicit Verify event → deterministic Close. **Standard:** Research → optional Strategy/Design → Execute → actual checks → real Verify → real Close. **Controlled:** Standard plus explicit authority/approval safeguards before external/high-stakes action. User/host approval is separate from a model verdict.
5. If research, ambiguity, failure, dependencies or risk emerges, call `ctt_task(action="route", signals=["needs_research"])` before the expanded work. Allowed upward signals: needs_research, ambiguous, multi_step, verification_failed, external_effect, high_risk. CLI: `--signals '["needs_research"]'`. Routes only escalate; do not relabel work to finish cheaply.

## Reviewer capability — warn before promising it

For work whose quality has to be judged, prefer an independent reviewer over trusting your own notes: delegate a review of the finished artifact, handing over only the brief, the required criteria and the artifact handle — never your plan or self-assessment. Announce the capability in your first progress line, before building: whether the host can start a subagent, whether the reviewer model can see the artifact (vision for stills, running the page/player for interactive work), and whether it can reach the path. If any is absent, say so up front, name what is missing, and fall back to measured self-review explicitly labelled as self-assessed; silently reviewing your own work and calling it review is a violation. Keep the reviewer read-only; answer every finding; keep a revision only if findings strictly decrease.

## Runtime and evidence

`<CTT_ROOT>` is `skill_dir` returned by skill_view. Use absolute native paths. If runtime tools are unavailable, bundled `scripts/task_cli.py` supplies begin/status/checkpoint/route/step/verify/close/decision/workflow; use `--help`. `workflow --workflow-action menu|select|page|next|reflect|propose|activate` works standalone and never reads a key file. It returns `{ok,state}`. Do not repeatedly search for missing tools.

- Intake/tool hooks journal isolated tasks and observations. Semantic plan/constraints/progress are explicit checkpoint updates. Checkpoint a substantial plan before the main artifact and revise it when a cross-part contract or higher-layer assumption fails. Native `ctt_task(action="status").state.observations.items` supplies actual page-work/check IDs with freshness flags; use it instead of terminal SQL to discover handles.
- A checkpoint is not rollback, external readback, process restart or proof. Inspect unconfirmed writes before retry.
- Load `references/06-verify.md` before artifact checks for the Verify → Close recipe; the *content* checks for the artifact you are building come from the workflow nodes already read through `ctt_workflow(action="page")`, not from this skill.
- `ctt_task(action="verify",payload={result:"pass",checks:[{id,verdict:"pass",source_tool_call_id}],gaps:[]})` must reference actual observations. Generic checkpoint cannot certify pass. Unknown handles, blocking gaps and stale edited files cannot be hidden.
- Freeze the exact final artifact only after essential user-outcome criteria pass on its real consumption surface. A missing decisive check remains unverified (blocking when essential); first try a distinct permitted verifier, not a proxy. After any repair, rerun fresh checks before Verify/Close; optional polish has a bounded stop. See `references/06-verify.md`.
- `ctt_task(action="close",status="done|partial|blocked")`: done requires current checks, resolved operations and selected decision coverage. Do not override a latest partial/blocked/uncertain model close verdict.

## Decision contract

Default: gemini-decision-1, native POST /v1beta/decisions, typed closed options, zero generated rationale. Uses the installer's GEMINI_API_KEY/GOOGLE_API_KEY; no key ships. Host fallback is separately attributed, not Gemini.

- Lite: attempt the real Gate when available; uncertain/missing Decision keeps the work in Standard-or-higher `main_fallback` and retains review status. Verification and close are evidence-linked; do not claim a model call occurred when it did not.
- Standard/Controlled: ask real Gate, Verify and Close when available. A failed/uncertain Decision never halts authorized main-model work; preserve receipts and continue with checked guidance. Completion approval remains distinct from progress. Material route/replan/tradeoff uncertainty may request semantic advice; mechanical advance does not.
- Workflow choice is main-owned. `rank` asks the native score API for sibling suitability scores only; `inspect` reads one short source-bound preview; main selects critically or `compose`s a task-local procedure. Rank never selects, never vetoes and never substitutes for whole-goal reasoning. If a sibling fits adequately, stop reading lower candidates.
- Legacy/unrouted states retain existing audit. Context classification cannot substitute for Verify.
- Private content stays local; bundled phases send sanitized metadata by default. No model grants permission or overrides failed deterministic checks.
- `decision_call.py --state ... --audit` checks coverage offline. Report actual `tracking.gemini-decision-1_calls` and key routes; failures/cache/dry-run/vision are not successful inference.

## Load on demand

| File | Purpose |
|---|---|
| references/learning.md | Bounded main-review schema and candidate validation, loaded on demand |
| references/00-contract.md | State/evidence contract, once |
| references/01-gate.md | Admission/intake/failure detail |
| references/09-router.md | Post-Gate tiers/escalation |
| references/02-research.md | Facts for Standard/Controlled |
| references/03-strategy.md | Material tradeoffs |
| references/04-design.md | Plan/safeguards — tasks without `pyramid.required` only |
| references/05-execute.md | Execute/checkpoint |
| references/06-verify.md | Verify → Close recipe (artifact content checks come from workflow nodes) |
| references/07-close.md | Selected-policy close/handoff |
| references/08-context.md | Optional source-preserving context selection |
| references/workflow.md | `ctt_workflow` arguments in full: menu/rank/inspect/select/compose/page/next |

## Invariants

Load next step before action. Isolate task/session/child scope. Use tools for facts and changes. No invented artifacts, sources, decisions or counts. No irreversible/external actions without authority. A lightweight task that becomes hard escalates, not lowers its criteria.

This plugin contains its skill, references, helper and stdlib runtime; no separate skill installation. It cannot provision a new user's provider entitlement.

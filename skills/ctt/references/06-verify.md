# 06 - Verify (P4)

Prefer `ctt_task(action="decision", phase="verify")` when native tools are available; it uses the active host secret scope. Direct subprocess helpers below require a host-managed credential environment and must not open key files.

## Selected policy first
For adaptive Lite, perform actual checks and register explicit source-linked Verify, then close deterministically. Do not call the verify phase solely for coverage. If checks fail, research/ambiguity/risk emerges, escalate via route signals before repair. Standard/Controlled and legacy policies keep their required Verify inference. This paragraph scopes the model-call recipe below; it does not waive testing.

## Runtime evidence shape

Artifact verification is separate from process learning. A passing artifact
check does not create a review finding, and a review does not replace a
check. Do not flatten `references/learning.md` into this step: load it on
demand only after the final delivery page and a current Verify pass.
Passing verification must reference an execution tool's actual zero exit status
or returned `verdict: pass`, not an instruction read, status query or write.
For browser checks, assert observed behavior and print a JSON validation verdict
only after the assertions pass. Failed and stale results are refused. Successful
execution and provenance do not establish semantic coverage by themselves.

Before decision, use `ctt_task(action="verify", payload={result,checks,gaps})` or task_cli `verify --payload <JSON/file>`. Each check has `id`, `verdict=pass|fail`, `source_tool_call_id` from runtime progress (inspect ctt_task status) and `source` (actual tool/artifact handle); each gap is `{id,blocking:true|false,source}`. A requirement not tested is blocking; an explicitly out-of-scope limitation is nonblocking. Keep raw private text local; the phase helper sends aggregate pass/fail/blocking-gap/unfinished-operation counts. Marking pass in JSON is not itself proof; keep real checks.

## Self-contained verification adapters
Use these recipes from this bundle; installing another skill is not required.

### HTML/browser artifacts
1. Load this Verify step before the first verification call. Open the actual output file, not a different development copy. Read the browser_exec tool schema: its Python environment exposes helpers, not a browser object. A minimal supported call is:
```python
# Open the actual artifact for behavior checks
import time
new_tab("file:///absolute/forward-slash/path/index.html")
cdp("Page.bringToFront")
time.sleep(1)
print(page_info())
print(js("({visibility:document.visibilityState, focused:document.hasFocus()})"))
print(js("({url:location.href, text:document.body.innerText, buttons:[...document.querySelectorAll('button')].map(b=>({id:b.id,text:b.textContent}))})"))
```
2. For display/timer cadence, confirm the page is visible before testing. Background tabs legitimately throttle timers; use `cdp("Page.bringToFront")` and inspect `document.visibilityState`. Distinguish rendering throttling from elapsed-time correctness before changing the implementation.
3. Choose selectors from the actual DOM. Click via `js("document.querySelector('actual-selector').click()")`; sample output before and after the expected elapsed interval. Check positive behavior and its negative control (for example paused state remains unchanged); exercise reset/resume, repeated clicks, relevant timing boundaries and layout. Compare sampled clocks with an explicit tolerance appropriate to the display refresh interval; pause must preserve the actual elapsed duration, not just the last timer tick.
3. On NameError/unsupported browser API, reread the tool schema and replace the call with `new_tab`, `page_info`, `js` or documented `cdp` helpers. Do not repeat the same unsupported expression or stop while a documented local alternative exists. Failure remains evidence and cannot count as a pass.
4. Capture the observed check results in an artifact plus tool output; these are the provenance for semantic verification, not an automatic certification.

### Explicit evidence → runtime → Decision → Close
After real checks, complete all four steps in order:
1. Read `ctt_task(action="status")` and use `response.state.observations.items`:
   each entry carries an actual `tool_call_id`, `tool_name`, `observed_check`,
   `observed_failed` and `eligible_for_verification`. This compact native query
   does not mutate the task. Obtain page-work and check IDs here, not by running
   SQL against the journal in `terminal`; arbitrary execution after a final check
   is a possible mutation and makes the earlier check stale. A stale-check refusal
   requires rerunning the artifact check and then using native status, not retrying
   the same old ID. The view is advisory; Verify rechecks authoritative events.
   Standalone CLI returns full `response.state.progress`; prefer native status
   when available. Do not guess an ID or cite a file-writing tool as a check.
2. Save a semantic payload whose check verdicts match the observed results. Example shape (replace handles with real observations):
```json
{"result":"pass","checks":[{"id":"artifact_behavior","verdict":"pass","source_tool_call_id":"actual-observed-call-id","source":"actual-verification-result-path"}],"gaps":[]}
```
Run `python3 "<CTT_ROOT>/scripts/task_cli.py" verify --mission-id <id> --payload <payload-file>`, or the native `ctt_task(action="verify", payload=...)`. Inspect `ok` and `response["state"]["verification"]`. If a check failed, use result fail/partial and blocking gaps; never relabel it to make the gate accept.
3. Only after the explicit verification update succeeds, run `python3 "<CTT_ROOT>/decisions/decision_call.py" --state <exact-state-path> --phase verify` as its own terminal call. A local preflight rejection means no inference occurred: complete the missing runtime/evidence step, not repeat the rejected call unchanged. Load the returned step. Correct actual failures and gather fresh evidence when needed; same-evidence retries to obtain a preferred label are not verification.
4. If routed to Close, load `references/07-close.md`, run the Close decision and persist its accepted outcome through task_cli `close --mission-id <id> --status <outcome>` or ctt_task. Audit phase coverage before final reporting. A returned partial/blocked or needs_review is not permission to set done.

## Required decision — verify
Run this after running fresh decisive checks and saving their observed results, before classifying pass/fail and routing:

`python3 "<CTT_ROOT>/decisions/decision_call.py" --state "<task-workspace>/mission-state.json" --phase verify`

The helper builds a typed question and closed options from state, calls **gemini-decision-1** through `POST /v1beta/decisions`, and persists this phase receipt. Read `ok`, `decision`, `next_step`, `confidence` and `needs_review`; use the answer to choose the route, update state, then load that step. Do not pre-decide and ignore the output. On low confidence, gather evidence/escalate. A model does not authorize an irreversible action.

`--phase` does not invent evidence: save the actual facts/results in state first. Follow selected required phases; Lite uses actual verification and deterministic runtime close. Material new work escalates. Legacy phase_legacy keeps per-phase calls. Loading a file alone is not a required inference.

Evidence before claims. **Iron law:** no completion/success claim without fresh verification evidence in this turn.

## Gate (before any "done/fixed/passing/ready" claim)
1. **IDENTIFY:** what command/check/artifact proves the claim?
2. **RUN:** execute it fully now (fresh, complete).
3. **READ:** full output, exit code, counts/failures, actual artifacts/diff.
4. **VERIFY:** does evidence confirm the claim and satisfy goal/boundaries?
5. **ONLY THEN:** report the claim with evidence. If not confirmed, report actual status.

Red flags (do not claim): "should/probably/seems", satisfaction before evidence, partial checks presented as proof, relying on prior runs, or trusting agent/self reports without checking real outputs/diffs/artifacts.

## Verify
1. **Map each criterion to the actual user outcome.** Write a compact criterion → observation → status checklist for every essential requirement and consequential cross-part relation; test integration contracts rather than isolated parts alone. Use the final delivered artifact and its real consumption path, not the builder's confidence, a file-exists check or an easier proxy. Explicitly choose a counterexample that could disprove each high-risk claim. A process decision or source-linked pass is not evidence that an untested criterion was met.
2. **Run fresh checks and read complete output:** use relevant build/type/lint/tests, runtime/smoke/E2E, artifact inspection, diff review, security/sanity and external read-back/reconciliation. Capture the actual command/tool result, exit status and failures. For an output that must be viewed, heard, operated or used, inspect that real surface (or an independent qualified review); XML, pixel/color counts, bounding boxes and metadata cannot establish subjective or perceptual quality. The check must cover the whole claimed requirement, not merely one sample or a convenient region.
3. **If a decisive check is unavailable:** try a distinct permitted verifier or independent reviewer. If that also fails, record the affected criterion as **unverified** and a blocking gap when the user outcome requires it; never silently promote a proxy to a pass. Keep the usable artifact and report what remains.
4. **Adversarial final review:** ask what is most likely wrong or missing despite passing tests. Recheck the actual result after revisions; an earlier pass cannot certify changed bytes. Stop polishing only when essential criteria pass at their intended surface and remaining improvements are low-value or constrained by the agreed budget, or report partial/blocked honestly. Perfection is not an unbounded retry license.
5. **Classify result:** `pass` | `fail` | `partial` | `blocked` from the observed criterion-level evidence, not the number of model calls. Bugfix/regression — prove the original symptom red/green; delegated work — inspect actual artifacts/diff/output rather than trusting the agent's report.

For substantial or subjective work, keep technical validity, workflow
completion and perceived quality as separate verdicts. Trace criterion →
observation → weakness or evidence-backed no-change → bounded repair → fresh
observation of the changed result. If the real user-visible consumption surface
cannot be inspected, report that criterion unverified rather than substituting
a proxy or inventing a quality win. This does not alter runtime authority.

## Completion freeze and bounded checks
Do not freeze at the first structural pass: `staging artifact → core check → essential repair → all criteria pass → freeze exact final bytes → Verify/Close`. Polish is allowed before freeze only to satisfy a stated criterion; optional polish is a separate task after closure. A suspicion is a hypothesis: test it against the real behavior or consumption surface once; if it is disproved, do not edit speculatively. A later edit invalidates the old verdict: rerun decisive checks on the final bytes and register fresh evidence before another Verify/Close. Disclose genuinely out-of-scope limitations, but an untested required criterion is blocking even if the test tool is unavailable. Reserve enough time for evidence registration and handoff; a budget limit yields partial work, not a fictional pass.

## Report honestly (audit style)
- ✅ verified (with evidence)
- ⚠️ partial / assumed / not fully verifiable
- ❌ failed / missing
Include gaps, residual risks, and what was not tested. If verification cannot be run (env/tool/data limit), state that explicitly; do not fake confidence.

Keep fixes inside verify only if trivial and obvious; otherwise route back with failing evidence.

---
## NEXT (required)
Update `verification` and `current_step_file`, then:
- **Pass (or acceptably complete with stated ⚠️):** `skill_view("ctt:ctt","references/07-close.md")`
- **Blocked from verifying (missing env/access/data):** `skill_view("ctt:ctt","references/07-close.md")` (report blocker)

## BRANCH
- **Fail due to implementation bug / fixable in execution:** `skill_view("ctt:ctt","references/05-execute.md")` with failing evidence
- **Fail due to bad plan/guardrails:** `skill_view("ctt:ctt","references/04-design.md")`
- **Fail due to wrong strategy/assumption:** `skill_view("ctt:ctt","references/03-strategy.md")` or `references/02-research.md`
- **Flaky/unclear:** gather more evidence (small RΔ) via `references/02-research.md` or targeted re-run, then re-verify

# Pyramid workflow tool (new host tasks)

For a task created by the intake hook, `pyramid.required` is true. The
`ctt_workflow` tool is the only supported way to select, read and advance a
workflow. A legacy task keeps its previous policy; do not try to promote it
through a checkpoint.

## Order of operations

1. Real Gate when available (`ctt_task(action="decision", phase="gate")` or the bundled helper), then `ctt_task(action="route")`. An absent/uncertain Decision on a new pyramid task records a conservative `main_fallback` route with `needs_review`, not a forged receipt; keep the main model working on permitted parts. Never assign a tier yourself. `menu` still needs a routed tier.
2. `ctt_workflow(action="menu")` — opens **only** the current gate. The menu
   carries a catalogue `fingerprint` and `revision`, tier eligibility and at
   most one page of choices. There is no full-tree dump.
3. `ctt_workflow(action="rank")` — one native score request scores only the
   current siblings against a fixed suitability rubric and returns
   `score`, `confidence`, `summary_source`/`summary_hash` per candidate. It
   never selects and never reads lower levels. No credentials, malformed
   scores, ties or all-low results keep catalogue order and a main-owned
   continuation path.
   `ctt_workflow(action="inspect", choice_id=...)` returns one short
   source-bound Markdown preview plus critical-selection guidance. Read in
   descending score order and stop at the first *sufficiently suitable*
   candidate; ranking is advice, not proof of fit. Only then call
   `ctt_workflow(action="select", choice_id=..., rationale=...)`. Selecting a
   family exposes only its children; repeat rank→inspect→select there.
   If no candidate fits, `ctt_workflow(action="compose", title=...,
   node_sequence=[...], new_nodes=[...], rationale=...)` records a task-local
   procedure from the plan and shared nodes and continues immediately;
   reusable promotion is a later, separately reviewed step. Legacy automatic
   `select` remains only for states without the ranking workflow.
   Context/packet rules: fixed labels (`domain`, `task_type`, `artifact_type`,
   bounded booleans, intake/menu revision) plus public previews; no raw goal,
   path, name or secret crosses the boundary. Never fabricate a Decision
   receipt for a rank, inspection, selection or composition.
4. `ctt_workflow(action="page")` — returns **only** the current page and its
   node: immutable `content_hash`, node `source_ids` with hashes, and the guide.
   A later `page_id` that is not current is refused.
5. Do the page's work with real tools. Then `ctt_workflow(action="next",
   source_tool_call_ids=[...])`. The next page is derived from the frozen
   catalogue's `page.next`, never from a caller-supplied value. Sources must be
   successful observed `tool_call_id` values produced after reading the current
   page, unique across pages; stale, failed and replayed observations are
   refused. Obtain actual page-work handles from
   `ctt_task(action="status").state.observations.items`, not terminal SQL.
   Terminal `next` returns `current_page: null`. For the final delivery page,
   perform fresh delivery work with real tools (for example read the exact
   artifact and emit its verified handoff/limits), then advance using that
   post-page observation before fit/close. A checkpoint/status query alone is
   bookkeeping, not delivery work. Do not reuse a previous page's observation.
6. Run real artifact checks and record them with `ctt_task(action="verify",
   payload={result,checks,gaps})` using observed `source_tool_call_id`s. An
   instruction read, status query or successful write is not a passing check.
   Run assertions in an execution tool returning zero exit status, or return
   a structured `verdict: pass` from actual browser/behavior validation.
   This proves successful execution and provenance, not semantic truth alone.
6b. **The output reviewer grades, and its grade is the goal.** `ctt_task(action="verify")`
   records what *you* ran; it is not the grade. After the artifact exists, the `review-output`
   page's independent reviewer decides each criterion, and you record its answer with
   `ctt_workflow(action="grade", reviewer="<who reviewed>", criteria=[{criterion_id, verdict,
   source_tool_call_id, evidence}])`. Only `done-review`, `failed` and `unverified` are
   verdicts; an unnamed reviewer and an id the plan does not hold are both refused. The task
   goal reads this record and nothing else, so `goal_met` stays false until every Tier 1
   criterion is `done-review`, however clean the build checks were. `ctt_workflow(action="page")`
   returns the goal (`tier1_met`, `tier1_open`, `goal_met`) and a `trigger` that says whether
   stopping is allowed.
7. **Main review is the default discovery path.** After the final delivery page
   and a current Verify pass, call `ctt_workflow(action="review",
   payload={action, rationale, findings, source_tool_call_ids})`. `action` is one
   of `keep`, `improve`, `create_child`, `core_proposal`; `rationale` is one string
   of at most 1200 characters; `findings` has at most 12 items whose `weakness`
   and `change` are each at most 400 characters. Source IDs must be actual
   post-final-page observations, not page reads or checkpoints. Load
   `references/learning.md` on demand for the full review schema and validation
   recipe — not a full workflow flattening. A later edit invalidates the review.
8. **Optional native fit is a separate, explicit compare**, never a relabelled
   main review. It stays metadata (`instruction_bytes_before/after`,
   `steps_before/after`, `rework_count`, native handles); legacy tasks do not
   fabricate a comparison. `turn_origin()` is optional host provenance metadata.
9. Only for `improve`/`create_child`: `ctt_workflow(action="propose",
   node_sequence=[...], title=...)` reuses existing node IDs first. The
   canonical candidate is persisted in profile `plugin-data/ctt/missions/<id>`
   and recorded in the journal. `core_proposal` returns a patch for independent
   review and is never applied.
10. `ctt_workflow(action="activate", evidence={...})` accepts only a passive
   learned candidate with a hash-bound two observed checks and one distinct
   observed independent candidate test, all bound to the candidate hash.
   Validation JSON must return `candidate_hash`, `verdict` and `reviewer`;
   `coverage_before`, `coverage_after` and `regression_count` are actual integers.
   Executable source is staged by `prepare` only, never autoexecuted.
11. `ctt_task(action="close", status=...)`. `done` requires completed pages, a
   current review or explicit keep, passing verification, resolved operations and
   the selected decision coverage.

## Final tail (main review, no callback loop)

The end-task tail is: review the actual instructions, work and possible reuse →
targeted research only where useful (license, version, dependency compatibility,
actual tests; never autoexecute staged source) → `propose` → candidate validation
and independent review → `activate` or **retain the proposal** with an honest
report. Write instructions before phases. Do not add a `post_llm_call` callback
that pretends to continue a finished loop. Artifact checks belong to Verify;
process learning belongs to this tail and never replaces those checks.


## Standalone CLI

When the native tool is unavailable, the bundled CLI uses the same service.
For new explicit work, start with
`python3 "<CTT_ROOT>/scripts/task_cli.py" begin --session <session> --goal "<goal>" --key <intake-key>`.
Read `state.mission_id`: `begin` records intake and enables the progressive
contract, but does not invent a Gate receipt or assign a tier. Repeating the
same intake key reuses its task. `status` does not upgrade old tasks.
After a usable real Gate and `route`, use
`python3 "<CTT_ROOT>/scripts/task_cli.py" workflow --workflow-action menu --mission-id <id>`
and likewise `select`, `page`, `next`, `reflect`, `propose`, `activate`.
Read workflow menus from the response's `menu` object, not a guessed top-level
`choices` field.
`task_cli.py decision --phase gate|verify|close ...` provides a real phase
decision when the helper cannot be invoked directly. The CLI never reads a
credential file; without an injected public secret scope it fails cleanly as
unavailable. Bind a scope from the tool's `agent.secret_scope` or the documented
profile secret provider when one is available.

## NEXT (required)
Follow the `next` footer returned by every tool response. Never skip a page,
never reuse an observation, never treat a fixture/test-mode receipt as a real
selection, and never send private goal text to the Decision API.

This optional native fit is metadata only; never a silent relabel.

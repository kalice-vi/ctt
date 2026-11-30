# Main-owned workflow ranking implementation plan

> **For Hermes:** Implement with test-driven-development, scoped changes and independent review.

**Goal:** Give the main model a scored sibling list and progressive previews, keep all selection main-owned, and allow task-local procedure composition when nothing fits.

**Architecture:** Preserve the shared catalog and node material. Native score questions rank one sibling group; source-bound Markdown previews load individually. Main-owned selection is independent of score confidence. Task-local procedure execution and reusable catalog promotion are distinct lifecycles.

**Tech Stack:** Python standard library, SQLite journal, native Gemini Decisions score API, Markdown summaries, current CTT host/CLI.

## 1. Native sibling scoring

- Modify `skills/ctt/decisions/decision_call.py` without changing existing phase/choice behavior.
- Add `rank_options(options, evidence, ...)` and `rank_fingerprint` using independent `type: score` questions, a fixed ordered suitability rubric and exact candidate IDs in instructions.
- Validate exact response IDs/types, finite numbers, rubric level distribution and legend, and expected score. Return every candidate's score/confidence without committing a workflow.
- Preserve fixture/error receipts; no fixture, cached result, dry run or fallback can become native inference.
- RED tests in `tests/test_workflow_ranking.py`: full sibling scores, score-versus-confidence, all-unsuitable, malformed/missing/extra answers, stable ties, safe sanitizer and no credentials.
- Verify RED with `python -m unittest discover -s tests -p test_workflow_ranking.py -v`, implement, rerun existing `test_workflow_decisions.py` and credential tests.

## 2. Short source-bound previews

- Add `summary.md` under each workflow directory and `workflows/gates/<id>.md` for offered families.
- Modify `ctt_workflows.py` to expose preview paths/hashes and read a single preview by current gate and choice ID.
- Derive summaries from actual node order and fit/non-fit/outcome criteria; do not copy full node guidance into them.
- Include preview bytes in revision and workflow source hash; validate required previews, bounded size, traversal and symlink handling.
- RED tests: all built-ins previewable, single preview does not load child guide content, modified preview invalidates identity, malformed/absent preview is reported.

## 3. Main-owned ranking/inspection

- Modify `ctt_workflow_service.py`, `ctt_runtime.py`, `ctt_host.py` and `skills/ctt/scripts/task_cli.py`.
- `rank` derives only current sibling options from the authoritative state/catalog, journals actual advice and returns no selection. Reuse identical current advice, preserving origin/uncertainty.
- `inspect` returns one preview and a critical evaluation footer. `select` without `choice_id` is advisory; explicit main choice records rationale and current source/menu binding.
- Explicit main-owned choose remains available if rank fails. Singleton does not automatically freeze.
- Behavioral tests: top candidate rejected, early stop at second candidate, descend over only selected children, singleton, absent credentials, stale menu/summary, direct checkpoint cannot forge ranking or selection authority.

## 4. Task-local no-fit composition

- Add an explicit `compose` operation whose task-local plan references shared nodes and optional new task-local node material.
- Reuse authoritative journal for immutable task-local procedure content; keep private plan/material in plugin-data, never public catalog or external ranking packets.
- Structural validation checks references/cycles and current scope; procedure guidance is not permission to execute embedded source.
- Reuse page reading/observations/whole-goal checks without requiring a previously completed catalog workflow to compose.
- Only after actual successful use may a privacy-safe candidate enter the separately reviewed reusable promotion path.
- Behavioral tests: no-fit immediately usable, new nodes, many output outcomes, resumed task, source drift, privacy and no autoexecution or fake done.

## 5. Release acceptance

- Reconcile old Gate-refusal assertions explicitly with the new continuity contract; preserve all prior failed receipts.
- Sync skill/bootstrap/CLI/reference descriptions and verify commands on the actual code.
- Freeze a clean development commit, independent review and complete per-file full suite on exact bytes; run privacy/package/doctor.
- Fresh uncued hierarchy/no-fit scenarios must verify actual ranking, preview reads, stop position, source binding and whole-goal work.
- Deploy only reviewed bytes. Preserve frozen comparators and run only the requested CTT treatment artifacts, within the standing creative cap.

# CTT Adaptive Snowflake Implementation Plan

> **For Hermes:** Implement task by task with RED/GREEN tests and independent review.

**Goal:** Make complex CTT plans explain an outcome, major parts and their consequential relationships before building, while keeping small tasks light and preserving fail-closed workflow safety.

**Architecture:** Extend existing `plan` payload rather than creating a separate service. Runtime validates plan checkpoint shape and retains bounded revisions; guidance teaches the semantic method. Existing event journal and Gate/Verify/Close remain authoritative.

**Tech Stack:** Python stdlib/unittest; Markdown skill, workflow nodes; Git/Plugin Doctor.

---

### Task 1: Fix preexisting Gate-fixture regression
**Files:** `tests/test_runtime.py`, possibly `ctt_runtime.py`.
1. Run `python -m unittest discover -s tests -p test_runtime.py -v` and read two failures.
2. Identify explicit legacy compatibility in fixtures; add tests that no new unrouted mission can close done, then update only fixtures to use an explicitly legacy policy for the two lifecycle tests.
3. Rerun targeted `test_runtime.py` and `test_adaptive_gate_router.py`; preserve fail-closed Gate.

### Task 2: Domain-neutral behavioral plan checkpoints
**Files:** `tests/test_plan_checkpoint.py`, `ctt_runtime.py`.
1. RED: checkpoint a substantive plan and observe that a revision/history is missing; test unrelated updates and old mission shape still work.
2. GREEN: add a bounded revision ledger to `plan` when substantive fields change, preserving existing `steps/hitl/fallback` and rejecting invalid value shapes.
3. RED: route a substantial mission, attempt to start Execute without any substantive plan; check honest waiver/legacy path and no artificial branch-count gate. GREEN: implement a plan-semantic checkpoint, not a keyword-counting validator. Check only what the runtime can observe, not imaginary agent cognition.
4. Rerun targeted tests.

### Task 3: Teach Snowflake + relations at instruction surfaces
**Files:** `skills/ctt/SKILL.md`, `skills/ctt/references/04-design.md`, `05-execute.md`, `06-verify.md`, `nodes/design/guide.md`, `nodes/build/guide.md`, `references/00-contract.md`, user-facing docs.
1. RED: consumer-behavior tests with positive and adversarial prompts on a real fresh plugin/agent where feasible; static strings may serve only consistency checks.
2. GREEN: frame before detail, typed minimal relationship map and explicit integration check, risk-first exception, first usable slice, replan vs local repair, bounded polish; no SVG-specific rules.
3. Run focused tests and review no contradictory closure instructions remain.

### Task 4: Verify frozen source and install
**Files:** tests/docs above.
1. Run full `python -m unittest discover -s tests -v`, strict catalog/privacy/package source, `git diff --check`, Plugin Doctor.
2. Independent review including adversarial invalid/legacy/no-plan cases. Correct and rerun targeted/full checks after changes.
3. Commit clean source, verify staged blobs/package then install in isolated profile and run smoke with matched source, read back installed bytes and receipts.
4. Publish only after exact source evidence; GitHub/gallery/benchmark are separate acceptance states.

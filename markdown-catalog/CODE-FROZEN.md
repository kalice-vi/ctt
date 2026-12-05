# Code direction: FROZEN at suite-351

Status: **frozen, not fixed.** The plugin's code path is preserved exactly as it stands so
that it can be rolled back to and compared against. No further edits here until the
markdown catalog has been benched.

Frozen at: suite-351 result, `5 failed, 813 passed, 2 skipped, 625 subtests passed`
(1648.42s, EXIT=1).

> **Status now: the freeze is lifted.** The markdown catalog has since been benched, the
> refusal rules in Class 1 below were changed as the user directed (a receipt withholds
> approval, it does not halt work), and the plugin can be edited again. Current result on the
> same suite: **`932 passed, 2 skipped, 625 subtests passed`** (1887.94s, EXIT=0), plugin
> 3.4.9. The narrative below is kept as the record of why the freeze happened, not as a
> current instruction.

## Why frozen

Six consecutive repair rounds each fixed one refusal and revealed another. The last one was
a crash inside the repair itself: a three-argument format string given two arguments, with
an `except Exception` above it swallowing the `TypeError`, so the gate looked like it was
declining when it had actually broken. That is the signature of a design that is too hard to
change safely, not of a bug that needs one more pass.

The markdown catalog carries the same guidance with no loader, no schema and no validator to
disagree with, so it is the cheap thing to test next.

## The five failures, classified honestly

All five report the same symptom — `ValueError not raised` — but they are **two different
rules**, and only one of them is the rule I meant to change.

### Class 1 — the rule I deliberately changed (3 tests)

These assert that an absent, stale or unbound Gate receipt *refuses routing*. That is the
rule the user struck: a receipt may withhold approval, never halt the work.

The behaviour now is: route on main-model signals, `needs_review=True`,
`route_source='main_fallback'`, `gate_approved=None`, `decision_used=None`. Nothing is
credited that was not earned.

| test | what it binds |
|---|---|
| `test_adaptive_policy_boundary.py::test_router_requires_latest_usable_gate_not_old_success` | an old success is not the latest usable Gate |
| `test_execution_classifier_boundaries.py::test_unbound_native_gate_cannot_be_stamped_current_at_arrival` | a native receipt with no revision binding |
| `test_execution_freshness_gate_binding.py::test_inflight_intake_change_keeps_old_revision_and_rejects_route` | intake changed mid-flight; old revision must not route |

Two further tests of this same class were already rewritten to the new rule during the last
round (`test_adaptive_gate_router.py`, `test_native_phase_contract.py`) and now pass.

**These three still need the same rewrite before the code path could be called green.** The
assertions are not wrong about the world; they are asserting the withdrawn policy.

### Class 2 — a real regression I introduced (2 tests)

These are **not** the withdrawn policy, and the guard they test must survive.

| test | what it protects |
|---|---|
| `test_adaptive_integrity.py::test_new_context_risk_escalates_before_unexpected_lite_tool` | a task routed `lite` as "create JSON file", then the goal becomes "then upload to external API" |
| `test_adaptive_review_regressions.py::test_continuation_new_intake_requires_fresh_gate` | continuation with new intake needs a fresh Gate |

The rule here is different: **a material change of scope or risk invalidates the basis of
the existing route.** That is not "missing receipt halts work" — it is "do not keep routing
at the old tier after the goal changed under you." Silently continuing at `lite` while the
work now has an external side effect is a safety regression, not a convenience.

Both tests sit in the same `if not usable:` block I narrowed, so removing the refusal took
the escalation guard with it. **This is my error, not an old test being obsolete.**

### What the fix would be, when unfrozen

Route only when the intake revision is unchanged since the last route; if it changed, refuse
routing **and say what changed and what to re-run** — which is the actionable-refusal rule
applied to a case where refusing is correct. Do not restore a bare `raise`.

## Files frozen

- `ctt_runtime.py` — `route_task` / `_route_in_txn` no longer raise on an unusable receipt
- `ctt_workflow_service.py` — `_gate_descent` helper; `select` options payload
- `tests/test_adaptive_gate_router.py` — two tests rewritten to the new rule
- `tests/test_native_phase_contract.py` — two tests rewritten to the new rule

All four trees (`plugins`, `profiles/bmcttsol`, `ranked-workflows`, `repo`) are byte-identical.

## Unchanged and still good

- `close_task` refuses `done` without evidence, and its tests still pass. Withholding a
  completion claim was never the problem; withholding the work was.
- The 21-node / 16-workflow markdown catalog is independent of this code and is where the
  next move happens.

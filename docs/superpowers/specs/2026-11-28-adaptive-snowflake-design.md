# Adaptive Snowflake planning for CTT — design

## Intent
Make CTT's nontrivial plans useful before implementation: preserve the whole outcome, explain consequential relationships between parts, probe frame-invalidating unknowns, deliver a usable end-to-end slice, and revise from evidence rather than polish a wrong frame. Keep this domain-neutral and proportional to task complexity.

## Goals and boundaries
- Core: one concise outcome statement; separate acceptance criteria, restrictions and unknowns so a sentence does not erase multiple objectives.
- Frame: cover the main outcome branches, not an exact 3–5 count. Map consequential typed connections (`from → relation → to`, interface/constraint, observable check) before detailing one branch. Genuinely independent parts need no invented arrows. Plain text by default; diagrams only when complexity warrants.
- Nearest branch: record inputs, outputs, dependencies, reuse candidates, risk, acceptance check. Keep distant branches at milestone level; revisit the frame when evidence changes it.
- Deliver a real, minimal end-to-end result before optional polish; run checks on its consumption surface. Fix local defects locally, replan structural defects at the affected layer.
- Explicit quality bar, bounded polish budget, stop condition and final-byte re-verification; essential criteria cannot be traded away for aesthetics or process completion.
- Never weaken existing Gate/Verify/Close, user approval or privacy protections to satisfy new plan checks. Existing missions and Lite may retain their legacy plan shape.

## Approaches
- Prompt-only: smallest migration risk but offers no traceable semantic plan or revision evidence.
- Strict universal plan schema: easy to count fields but burdens simple work and invites shallow plans crafted to pass validators.
- **Chosen: proportional semantic guidance plus bounded runtime evidence.** Store plan fields alongside old `steps/hitl/fallback`, record revisions when substantive plan fields change; check valid shape and traceability only at a semantic checkpoint for newly routed substantial work. Prefer actual artifact tests over section counts. Avoid intercepting arbitrary tool writes where a pre-tool guard does not exist.

## Relationship examples, not plugin specializations
App: auth state → grants access → UI; expected handling checked end to end. Analysis: source → supports → claim; citations and counterexamples checked. Visual: route → connects → landmarks; check rendered navigability. Finance: source → reconciles → ledger; verify exceptions and totals. These are examples for testing, not instructions baked into the plugin.

## Acceptance
- New plan guidance describes core/frame/relation/detail/first slice, risk-first exception and replan/freeze boundaries in the CTT skill and shared design/build nodes.
- New runtime plan checkpoint persists revision history without overwriting old fields; malformed or unrelated state cannot pass as a substantive plan; old missions can still read/close under original policy.
- Existing fail-closed Gate regression remains enforced; two legacy runtime fixture failures corrected by explicit fixture policy, never by relaxing the guard.
- Behavior tests cover positive and negative scenarios (empty plan, invented graph/independent work, old state, stale plan, plan revision). Full suite, Doctor and source/privacy/package checks pass before installation/publication.
- A single creative rerun is illustrative, not proof of general planning improvement; evaluate matched tasks from multiple families separately.

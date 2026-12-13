# Round 535: delivered candidates, acceptance still open

## What actually completed

All three arm processes returned 0 and delivered an SVG. Each mission contains records 1 through 10 with no missing record; the architecture reader found accepted reviewer spawns (6 village, 10 harbour, 11 pelican). These counts establish observed workflow coverage, not final artwork quality or whole-goal completion.

| Subject | SVG bytes | Elapsed seconds (arm receipt) | Records | Accepted spawns |
|---|---:|---:|---:|---:|
| village | 18,344 | 5,231.14 | 10/10 | 6 |
| harbour | 30,734 | 5,972.01 | 10/10 | 10 |
| pelican | 14,000 | 7,314.44 | 10/10 | 11 |

Elapsed values come from the raw arm receipts; queue timing includes supervisory overhead.

## Queue exit code 1

The queue reports three successful arm exits but one integrity warning: village began at `88ef68b` and finished at `2173ec4`. The exact Git diff names only `README.md` and `docs/bench-notes/round534-nine-panel-matrix.md`; the catalog hash remains `6bbe3ab3352cdd31fe91163bf27e0e35d5189327c5926d4cda18dc3a1953bf47`. This bounds the warning; it does not erase it or turn the run into a clean frozen-repository run.

## Limits in the missions themselves

Village's final Tier 1 review is recorded as 10/10 done. Its Tier 2 art-direction criterion explicitly has `kind: aim`, but the final comparative grade is **unverified** after a comparator-image vision 404. A prior 6/10 score was stale after a label change and correctly was not reused. This is not evidence that aim never executes or cannot improve work; it is a missing final grade for this candidate.

Harbour's final review records 10/10 Tier 1 and 2/2 Tier 2, with a busy but connected market junction as a non-blocking observation. Pelican records 7/7 Tier 1 and 2/2 Tier 2, with a wing-root polish concern and no reduced-motion mode (not required by that brief). Independent acceptance must still check these author/reviewer claims.

The local XML/vector-property checker returned PASS for all three files. That test does not establish anatomy, playable geometry, motion attachment over a whole cycle, or superiority.

## Independent review in flight

Ten actual isolated Hermes children were dispatched, using the configured `gpt-6-luna-silicloud` / `vilao` reviewer route. Configuration is not yet runtime-model proof; verify returned session provenance before tallying.

Each child receives only neutral lettered artwork, matching full-size frames and the verbatim briefs. All candidates are rendered by one CDP renderer with no-preference motion. Maps use 1200x800; every pelican uses 400x400 so a fixed-width SVG is not penalized against viewBox-only files. Three frames (0.1, 1.5, 3.0 s) do not prove whole-cycle mechanics.

The comparison is explicitly **CTT round 535 vs saved comparator round 534**. It is candidate selection, not nine new synchronized runs or a causal estimate. The original 1–5 rank/requirements margin rule is retained; pairwise preference explanations are supplementary, not a new pass rule.

The earlier raw-API paired panel was stopped before any result was accepted: its prompt exposed arm names, it had no successful calibration, and it showed only one frame per artifact. That instrument cannot supply the requested blind ten-subagent acceptance.

## Whole goal

Condition 1 is pending, not passed. Condition 2 has observed coverage but needs semantic/provenance reconciliation. Condition 3 is not established by XML PASS or reviewer self-report alone. Condition 4 must follow verified 1–3; it has not been completed.

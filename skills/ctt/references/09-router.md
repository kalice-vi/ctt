# 09 — Router (after real Gate)

Run `ctt_task(action="route")` after a usable NEW/CONTINUE Gate, or on a new pyramid task whose Gate is absent/uncertain. In the latter case the runtime records `route_source=main_fallback`, `needs_review=true`, and a conservative Standard/Controlled tier; this is guidance access, not an invented Decision approval. Or:
`python3 "<CTT_ROOT>/scripts/task_cli.py" route --mission-id "<mission_id>"`
Read `response.state.workflow`, not top-level fields. SQLite persists tier and required phases. No extra inference for deterministic routing. A Gate outcome guides the route when usable; `main_fallback` is an explicitly unapproved continuity path, not successful model inference.

| Tier | Selection | Branch | Required real workflow decisions |
|---|---|---|---|
| Lite | Narrowly recognizable small JSON/CSV/text local artifact, no research/dependencies/risk | criteria → 05 Execute → 06 actual Verify → 07 deterministic Close | Gate |
| Standard | Default, unknown/nontrivial/multi-step task | 02 Research → optional03/04 →05 →06 →07 | Gate, Verify, Close |
| Controlled | Risk or external effect | Standard + authority checkpoints and safeguards | Gate, Verify, Close + material decisions |

Controlled does not grant permission and is not a universal external-tool firewall. Before consequential actions confirm scope/authority with user/host, least privilege and exact target. Record required approval/evidence; stop when absent. A short payment/deletion request is not Lite.

On Lite, skip unnecessary Research/Strategy/Design but load Execute before creation and Verify before tests. Record one concrete criterion, execute, read/parse the exact output, register source-linked Verify, and close via runtime. Do not add Gemini Verify/Close merely to reach a call total. If any failure/unknown/research/external action appears, escalate before continuing:
`ctt_task(action="route",signals=["verification_failed"])`
CLI `route --mission-id ... --signals '["verification_failed"]'`.
Valid signals: needs_research, ambiguous, multi_step, verification_failed, external_effect, high_risk. No downgrade. Route is not writable through checkpoint or projection JSON. Local derived features are heuristics, not proof of general semantic classification; uncertain work is Standard.

## NEXT
Load 05 for Lite; 02 for Standard/Controlled, or retain the current incomplete phase on continuation. A previous Verify/Close cannot certify newly changed work. Before completion audit selected coverage and actual evidence, not total calls.

# Main-owned hierarchical workflow selection

Status: user-directed design; implementation and release evidence pending.

## Outcome and authority

CTT helps the main model finish every requested outcome. Decision provides a ranked shortlist, not a selected procedure, an execution veto, or a completion verdict. Before selection, the main model is prompted to be meticulous, objective, skeptical and critical: challenge scope, assumptions, missing outcomes and unsuitable steps rather than trusting rank.

## Chosen approach

Keep the existing shared node pool and family/child graph. Add a concise `summary.md` for every offered workflow and family. At each level, score only the current sibling candidates through independent native `score` questions in one Decisions request. Expose IDs, score, confidence and source-bound summary handles; do not dump child branches or all guides. Main reads one summary at a time in descending score order, chooses the first sufficiently suitable procedure and stops reading lower candidates. For a selected parent, repeat over only its children. No exhaustive scan or numerical acceptance threshold is required.

A single-select vote followed by forced automatic selection was rejected: even its highest probability cannot establish that any candidate fits. Flattening all descendants was rejected: it spends context on irrelevant branches and removes the hierarchy. Independent rubric scores fit the requested interface and can represent all candidates being unsuitable.

## Candidate summaries

Use short English Markdown with purpose, fit conditions, non-fit conditions, node sequence and outcome checks. A summary is a preview, not a replacement for the selected node guides. Bind its actual bytes to the catalog revision and selection. Keep reusable public summaries free of task data. Missing or invalid previews become explicit catalog repair feedback; never permission to invent an observed source.

## Ranking contract

Use the provider's native score schema: ordered rubric descriptions, per-level probabilities, expected score, legend and confidence. Validate exact answer IDs, numeric types, finite ranges, normalized distributions and score/legend consistency. Do not rename single-choice probabilities as absolute suitability scores. Score values are advisory; confidence is disclosed, never a veto.

The external request contains public candidate summaries and the existing sanitized task-feature contract. Private raw goals, local paths, names and source data stay local. Fixed task labels can lose detail; the main model retains the original whole goal and makes the final fit assessment. Unknown labels, absent credentials, low confidence or transport failure retain an unranked list and a main-owned continuation path. Stable ties preserve catalog order. One candidate needs no ranking inference but still requires main assessment.

## Main inspection and choice

`rank` returns only the current sibling scores/handles and critical-selection instructions. `inspect` reads one candidate summary. `select(choice_id, rationale)` records main ownership and checks current task/menu/revision and actual catalog membership. Stop at sufficient fit, not at an alleged global optimum. Read a lower candidate only when the current one has a material mismatch. Ranking and candidate inspection cannot execute node source or mark work complete.

Default selection must be advisory for newly ranked tasks; no absent `choice_id` can commit a ranking winner or singleton. Legacy automatic receipts may remain readable but are not the new selection workflow.

## No fitting candidate

Compose a task-local procedure from the whole-goal plan and existing nodes; add a new node when there is a concrete missing capability. Task-local use is distinct from promotion into the reusable catalog. Validate structural references and retain ordinary user/host authority for consequential operations, but do not require a completed old workflow or an auxiliary approval to begin the new task-local plan. Reusable promotion follows actual execution, checks, privacy review and source-bound review. Unsafe or malformed catalog writes are refused while permitted task work continues.

## Acceptance

- Each shipped candidate has a short source-bound Markdown preview.
- Ranking is one request for current siblings, never the flattened descendant set.
- Real score responses, not synthetic inference, order the list without selecting.
- Main can reject the highest rank, stop at the next adequate fit, and descend only into its chosen parent.
- No candidate fit leads to a usable task-local plan/node path, without mandatory promotion.
- Missing advice, uncertain labels and invalid ranks do not halt authorized work or forge a receipt.
- Exact-source tests include stale summaries, malformed scores, negative constraints, many outputs, singleton and no-fit cases.
- An uncued agent trace must demonstrate critical inspection and early stopping; API/static tests alone do not establish this behavior or quality superiority.
- Full suite, privacy, packaging, independent review and fresh deployment checks precede release and creative comparison runs.

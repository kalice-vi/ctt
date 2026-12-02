# Reflection: read the evidence, then prune

Read this when a pass has finished and the approach itself is worth questioning.

## Do not reconstruct the run from memory

A run that closed by claiming a throat pouch and pedalling legs that were not in its own file
cannot be trusted to describe what went wrong in it. Read instead:

- both reviewers' findings, with their `apply_now` and `carry_forward` lists
- the tool ledger: calls per step, failure rate per tool, and the share of the budget the
  protocol consumed rather than the work
- what each step produced that a later step actually used

Name redundant and idle steps with the count that proves it — "33 page advances, 12 refused,
0 guide reads". A step whose output no later step consumed is redundant; a step that ate a
fifth of the budget and changed nothing is idle.

## Propose a change only with evidence

Keep or reuse existing material before proposing anything new. A change needs observed checks
and measured counts, not an impression. Targeted research — licence, version, dependency
compatibility, real tests — comes before the proposal, not after.

A child candidate needs two observed checks plus one independent test with actual
`coverage_before` / `coverage_after` / `regression_count` integers. Instructions come before
phases; completion metrics are not measured savings. Route core changes as a proposal only.

## What may be pruned, and by whom

Criteria may be added freely; removing one is a separate, evidenced act.

- A **Tier-2 criterion** may be retired only when the ledger shows it was graded at least
  three times across runs and never passed. State the ledger, not an opinion.
- A **Tier-1 criterion** may never be retired by you. It came from the user's words;
  dropping it needs the user's decision, recorded with date and reason.
- An added criterion carries its source — run id and the observation behind it. Criteria
  without a source are dropped from the next revision, not inherited.
- Every change to a workflow or node is versioned and attributable, and its effect is
  measured on the following run rather than asserted in this one.

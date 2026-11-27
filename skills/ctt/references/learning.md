# Progressive learning — bounded main review (loaded on demand)

Open this reference **only when final-page work is done and artifact acceptance is
settled**. It is a small prompt, not a full workflow flattening: keep reading
one workflow page/node at a time. Learning is a separate process from artifact
verification. A passing `ctt_task(action="verify")` is the current prerequisite;
a checkpoint, status read, successful write or instruction read is not.

## 1. Default main review (discovery)

After the final delivery page and a current Verify pass, the main model performs
one bounded review with `ctt_workflow(action="review", payload={...})`:

| Field | Rule |
|---|---|
| `action` | exactly one of `keep`, `improve`, `create_child`, `core_proposal` |
| `rationale` | one string, at most 1200 characters; `keep` is valid only with a substantive rationale |
| `findings` | list of at most 12 objects; each `weakness` and `change` is a string of at most 400 characters |
| `source_tool_call_ids` | actual post-final-page observed handles from `ctt_task(action="status").state.observations.items` |

Source IDs must be successful observations produced **after the final page was
completed**. Each non-keep finding needs at least one unique observed source.
Reading the actual guide or output can support a process finding; reading only
instructions or status cannot certify the artifact. Checkpoints, log lines,
status queries and failed or replayed observations are not review evidence.
Never fabricate a finding or a receipt. An identical review is idempotent; do not
change its conclusion repeatedly within the same verification cycle.

## 2. Optional native compare

A native fit comparison is **optional and explicitly requested**. Do not relabel
a low-confidence native fit as a main review. When present it stays metadata
only: `instruction_bytes_before/after`, `steps_before/after`, `rework_count`,
and the native observation handles. These are **completion metrics** describing
the selected materials, not measured savings. Legacy tasks do not gain a
fabricated comparison. Public `turn_origin()` is optional host metadata for
notification provenance; missing, failed or malformed accessors mean unknown
provenance, never an invented origin or a fabricated comparison. No Hermes
update is required for this feature.

A small prompt correction is legitimate when observed: a clearer instruction can
improve relevant coverage, but it is **not** permission to force a branch, skip
verification, or claim token savings. State what was observed and what was not.

## 3. Actionable final tail

`review` → **targeted research if needed** → `propose` → validate/independent
review → `activate` or **retain the proposal**. Targeted research means checking
external materials for license, version, dependency compatibility and actual
tests; research facts are recorded, executable material is staged as source only
and never autoexecuted. This is an explicit tail of instructions; do not add a
`post_llm_call` callback that pretends to continue a finished loop.

## 4. Candidate validation recipe

Proposal freezes a canonical `candidate_hash`. Activation accepts only a passive
candidate with:

1. **two observed checks** with distinct real `source_tool_call_id`s, both bound
   to that `candidate_hash` and to the candidate's exact bytes;
2. **one independent candidate** test by a distinct reviewer, returning JSON with
   `candidate_hash`, `verdict` and `reviewer`;
3. actual integer observations `coverage_before`, `coverage_after` and
   `regression_count` from comparing the selected materials with the candidate.
   For the quality-gain lane these facts must agree across both checks and the
   independent test. A smaller candidate can instead use actual material
   reduction with passing acceptance. Caller-supplied booleans, printed hashes,
   failed runs and cosmetic bookkeeping are not validation. Any observed positive
   `regression_count` prevents activation, even for a smaller candidate.

The runtime verifies observation handles, candidate binding and reported reviewer
identity; a reviewer string alone cannot establish real organizational or model
independence. Use an actual separate reviewer, preserve its substantive report,
and never claim that different labels from the same author prove independence.

Execution checks may conservatively invalidate artifact verification. After all
candidate checks, rerun the exact artifact checks, record fresh Verify, then
resubmit the **same original review payload** to rebind it to that Verify. The
frozen candidate, findings, sources and workflow stay unchanged; changing the
justification is refused. Only then request activation.

Instructions come before phases: write the rationale, findings and validation
recipe before proposing, then run the phases against the frozen candidate.

## 5. Boundaries

Keep raw private URLs, exfiltration attempts and credentials out of reviews and
candidates; refused privacy is refusal-only, never byte-changing redaction.
Shipped core, protected instructions, host installation, configuration and
releases are immutable here: `core_proposal` produces a patch for independent
review, never an in-place update. Reusing an existing node before authoring a
new one remains the default.

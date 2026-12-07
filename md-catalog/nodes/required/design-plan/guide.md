# Design plan: define and checkpoint criteria before building

Select the workflow, read its guidance, research as needed, then write and review the plan before creating any artifact. Map every mandatory request to a criterion; separate independent requirements rather than hiding them in a broad “looks right” test.

## Three tiers

- **Tier 1 — user outcome:** the core promise. At least one criterion must test it.
- **Tier 2 — quality bar:** measurable quality conditions. Include at least one.
- **Tier 3 — optional additions:** proposed polish or scope, each with its cost. Present these for user approval; never assume approval or block the task waiting for it.

Tier 1 and Tier 2 are committed criteria and go to input review. Tier 3 is a proposal, not a pass/fail requirement.

## Canonical criterion schema

Use exactly these six required field names for every criterion: `id`, `tier`, `statement`, `observable`, `relation_and_falsifier`, `evidence`.

- `id`: stable slug used by reviewers.
- `tier`: `1`, `2`, or `3`.
- `statement`: one outcome, not multiple joined outcomes.
- `observable`: where and how to decide pass/fail, with a concrete threshold where applicable.
- `relation_and_falsifier`: name required connections/relations and what plausible wrong result would disprove the criterion. For criteria without a relation, still state a falsifier.
- `evidence`: the file, view, measurement, or output a second party can inspect.

A criterion must be observable and falsifiable. Replace vague adjectives with visible features or values. For any “X acts on Y” requirement, name both parts, their relation, and where their contact/dependency is checked: e.g. body touches saddle; floating above it fails. Treat contact, containment, sequence, continuity, and alignment as relations. Every mandatory request must map to a criterion; split distinct outcomes and relations into separate IDs.

## Record the plan

Checkpoint before writing any artifact. Preserve the field names exactly:

```python
ctt_task(action="checkpoint", mission_id="<mission id>", event_key="plan-frame",
         payload={"plan": {"frame": ["<deliverables>"],
                           "core": "<one-sentence outcome>",
                           "criteria": [
                             {"id": "offline", "tier": 1,
                              "statement": "the page renders without network access",
                              "observable": "load offline; all regions render and no fetch error appears",
                              "relation_and_falsifier": "inline assets only; any remote asset reference falsifies this",
                              "evidence": "page render and console output"}]}})
```

Read back the checkpoint. Confirm criteria are present, include Tier 1 and Tier 2, and each has `observable` and `evidence`; repair the write if not. Keep the plan in mission state, not only in prose.

The checkpoint call you just made is the evidence that clears this page, and `next` is refused without
its id. Get the id from `ctt_task(action="status")`: read `state.observations`, take the entry whose
`tool_name` is `ctt_task` and whose arguments carry this checkpoint's `event_key`, and pass its
`tool_call_id`. Copy the id exactly; an id this mission never observed is rejected and the advance
does not happen. Do not paste an id that already advanced an earlier page, and do not call `next`
with an empty list - an empty list says the page was read and not acted on.

## Input-review handoff

Before building, give an independent input reviewer the user's request verbatim, the plan as written (`core`, `frame`, `relations`, and Tier 1/Tier 2 criteria), and the explicit policy statement—nothing else. The reviewer cannot read mission state, so paste that material into the delegated goal; a goal naming only the mission ID returns an abstention. The reviewer must identify fix, redundant, or missing criteria and any plan step that cannot produce its claimed outcome. Use a fresh independent reviewer for each loop; record the review in `plan.review_loops.input`. Apply fixes, remove redundancy, and add missing coverage before proceeding. If independence is genuinely unavailable, record that honestly as self-assessed and unapproved; do not imply an independent pass.

## Where this page sits

Authority and policy told you what the work must satisfy; this page turned that into a plan
with three tiers of criteria. A plan nobody checked is a plan built on your own reading of
your own reading.

Next: **review-input**. Hand the plan to an independent reviewer before you build anything.
Call `ctt_workflow(action="next")` and the review-input guide arrives with the response.

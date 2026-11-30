# CTT domain-neutral intent and outcome-quality redesign — proposal

**Status: design direction approved; implementation remains work in progress, unreviewed for release.** This document does not establish that any future artifact will be better.

## Purpose and non-goals

CTT should route diverse tasks without silently replacing a requested result or treating quoted source material as an instruction. Its workflow should help an agent improve the actual user-visible result, not merely complete a procedural checklist. Keep CTT general-purpose: no subject-specific grammar, visual style rule, artifact-specific quality score, or new authority to execute. Retain existing admission, risk, provenance, specialist-skill, verification and user-approval boundaries.

## Observed problems

- `ctt_intent_frames.py` recognizes an explicit output in `Create a PDF`, but `_artifact` discards it. `Write a report in JSON` marks JSON as input, then returns a report artifact. `Export records in JSON` also loses the output role. Parent direct-parser probes reproduced all three.
- Action matching masks quotes, but `_multiple_outputs` and `_unsupported_output` inspect the unmasked body before scope is finalized. `_formats` removes quote delimiters without masking the content. A conversion phrase quoted inside a writing request can therefore poison its classification.
- Some unfamiliar format names abstain, while others resolve with a misleading artifact. `classify` flattens non-resolved results to `general/general/none`, which the workflow packet cannot distinguish from a genuinely general task.
- `ctt_policy.intent_text` misses relative local paths. Sample feature packets contained fixed labels only, but the helper is not a complete outward-facing privacy boundary.
- Runtime checks plan shape and verification provenance/freshness. Ideation, comparative critique and bounded repair remain mostly prose guidance in the strategy/design/execute/verify references. A correct classifier by itself cannot improve an artifact's aesthetic or usability.

Passing tests from another revision or incomplete test shards on the rejected one do not certify this proposal. Multiple independent semantic reviews found concrete cross-domain failures.

## Alternatives and recommended choice

1. **Add keyword exceptions:** small patch, but cannot recover lost action–output or quoted-content relationships. Reject.
2. **Unrestricted model parser:** potentially more language coverage, but transfers raw private goals, introduces stochastic routing/provider dependence and weakens the authority boundary. Reject.
3. **Bounded local typed relations plus conservative projection (recommended):** retain scope and ownership, emit fixed labels only when supported and otherwise block selection locally. This costs more implementation and testing and may abstain more often; it avoids silent wrong routing.

For outcome quality, start with domain-neutral Design → Execute → Verify guidance. Consider an optional runtime provenance contract only if diverse-task measurements show agents skip critical critique. Do not add an automatic aesthetic judge or cyclic catalog graph.

## Parser contract

1. Tokenize locally while retaining quote/sentence boundaries and path roles. Bound input length, nesting and frame count; overflow abstains rather than classifying a prefix. Model example, explanation, quotation, hypothetical and negation as owned scopes, not text discarded before later checks.
2. Give each directive an action, target, source/input, destination/requested result, attachment/capability and coordination relation. A target noun describes *what* is made; explicit output encoding describes *how* it is delivered. An input format must not become an output. An embedded capability is not automatically another deliverable.
3. Interpret `in/as/to/from` in the owning action and clause rather than one global regex. A quoted filename in a direct edit slot may be the target; quoted instructions in a document are content. If a destination format has no safe representation, or the single-artifact contract cannot represent multiple distinct results, abstain before inference or state mutation.
4. Direct helpers and `WorkflowService._features` consume one pure local parse/project result. Preserve `resolved|ambiguous|unsupported|limit_exceeded` and fixed, bounded local reason codes. On unresolved results, a local selection block must stop even a deterministic single-choice selection; the compatibility tuple `general/general/none` is not permission to proceed. External decision packets contain only allowlisted enums and booleans, never raw goals, names, paths, spans, frame text or user-bearing reasons. Preserve existing `needs_review`, confidence and monotonic risk checks.
5. Cover relative, dot-relative, home, drive, UNC and absolute paths on outward-facing text surfaces without consuming URL schemes or punctuation. Test actual packet, receipt and telemetry surfaces, not only one redaction regex. Keep raw semantic parsing local so a legitimate filename can still guide local operations.

## Outcome-quality contract

For substantial or genuinely subjective tasks, frame the whole outcome and decisive criteria before building. When there is a real tradeoff, record the selected approach, a materially different alternative and a falsifier; never require a decorative number of alternatives. Produce a first usable artifact, inspect its real consumption surface, record a specific weakness or evidence-backed no-change decision, repair essential failures within a bounded budget, then check the changed bytes. Treat technical validity, workflow completion and perceived quality as distinct verdicts. Keep straightforward objective tasks lightweight.

A later optional runtime field may bind criterion → observation → weakness → change → fresh observation to real tool IDs and the current artifact revision. Runtime would validate shape, provenance and staleness—not taste, beauty or the truth of qualitative judgments. Add it only after the lightweight guidance has shown value on unrelated work.

## Output-ownership interpretation for the implementation (WIP)

The approved single-artifact contract needs one consistent distinction before changing old assertions. These are **implementation decisions under review**, not a new claim of user approval or release:

- A produced result is **coequal** if it is requested by its own producer clause (`write`, `create`, `generate`, `build`, `export`, etc.) and no explicit same-result link binds it to another result. Two coequal results, including software plus a standalone document or a document plus a data export, are `ambiguous/multiple_outputs`; catalog precedence must not silently discard one. `then`, a period, or a semicolon alone does not establish a primary result.
- An **auxiliary** result is explicitly about/for documenting the first result, e.g. `improve the app and document the changes` or `improve HTML and write a presentation about the changes`. The primary artifact label stays with the owned first result. An explicit `export the result as CSV` describes the encoding/delivery of the same result rather than a new independent result; `export JSON records as CSV` names a separate input and remains coequal with an unrelated document request.
- A constraint is not a producer. `Do not change configuration and upload client records` has unresolved shared negation and cannot grant upload permission. A contrast (`but upload...`) or independent clause after a strong boundary (`; upload...`) may establish separate affirmative scope. Vague coordination must abstain rather than guess.
- Format names belong to destination roles, not arbitrary adjectives, source formats or topics. Unknown named output encodings abstain; the parser may over-abstain when it cannot distinguish an unfamiliar encoding from a style/language, but it must not call an unlabelled output safely resolved.
- Migration review must explicitly update prior tests that assumed `software wins` or `last export wins` for two unrelated outputs; never rewrite an expectation merely to get green. Keep same-result positive controls and report any loss of supported general-purpose behavior.

Release requires behavior-level direct parse, `_features`, sanitized packet and singleton-selection tests for all these boundaries, then independent held-out review and full suite on the same final bytes. This implementation note is **unreviewed WIP** and does not itself authorize installation or creative trials.

## Falsifiable acceptance and release gate

- Assert parse status, reason code, role ownership, action/target relationship and exact projected tuple for held-out cases across all ten catalog families. Include input/output order swaps, explicit producer outputs, unfamiliar formats, quoted examples, alternatives, mixed polarity, attachment versus target path, multiple deliverables and overflow. Renaming a subject or storage directory should not alter unrelated output labels.
- Verify direct-helper and sanitized-packet parity; reject leakage of private text, paths, basenames or unbounded reasons in packets/receipts/telemetry. Vary intake/routed risk flags independently and require monotonic preservation. Unresolved parses block selection without reducing authority checks.
- Run RED→GREEN focused regressions, packaging/import checks, privacy scan, catalog validation, plugin doctor, full test suite and independent adversarial semantic review on **the same final source and test bytes**. Any edit invalidates prior results. Keep rejected revisions visibly unapproved and uninstalled.
- Measure quality guidance on unrelated objective and subjective tasks with criteria fixed ahead of time. Track artifact validity, user-visible outcome, reviewer agreement, repairs, regressions and time/cost. One attractive result does not prove a general improvement.

## Decision point

Recommended sequence: approve the semantic and quality contract; implement and test the parser/privacy boundary independently of the quality-guidance change; review the guidance as a separate small change; pass all final-byte release gates; only then run bounded treatment-only artifact trials under fixed comparison conditions. Stop at the agreed cap or report that superiority was not demonstrated. A plan or passing tests alone are not approval to install or claim improvement.

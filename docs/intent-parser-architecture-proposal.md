# Proposed domain-neutral intent projection — design only

**Status:** Draft for approval. No implementation, release installation, or CTT creative benchmark run is authorized by this document. The two corrected Tea Ride HTML comparator builds and the four comparator SVGs remain frozen; the five-cycle CTT-only treatment cap is unspent.

## Problem and evidence

The current `Event(verb, object, clause, role)` retains unstructured object text but not its relationships. Before catalog projection, regexes delete explanation/example spans, split clauses, infer target kind from keyword occurrence, and select format prepositions. Review v5 identified ten new potential logic failures. The 15 new packet-level cases in `tests/test_workflow_active_intent.py` were executed locally and failed on the reviewed source. A 90-file, 664-test archival pass applies to an earlier test hash and **does not** approve current source. The independent read-only architecture diagnosis in `film-video-benchmark/ctt-intent-architecture-diagnosis-gpt61.json` returned `passed=false`; its proposed architecture is not an implementation result. The requested custom probe was blocked by execution policy, so distinguish source inspection from execution evidence.

## Alternatives

1. **Continue adding keyword exclusions (reject):** smallest edit, but changing precedence fixes one domain while breaking another; it cannot recover relationships already discarded.
2. **Unrestricted language-model parser (reject):** may handle paraphrases, but introduces private-goal transfer, nondeterminism, provider dependence and a new authorization boundary.
3. **Bounded local relation parser (proposed):** lex punctuation, paths, contractions and balanced quotes; retain scope and argument ownership; project only fixed labels. This sacrifices recall on unsupported language and must explicitly abstain rather than guess.

## Proposed representation and pipeline

Keep a local, ephemeral `ParseResult(status, frames, fixed_reason_codes)` with statuses `resolved`, `ambiguous`, `unsupported`, `limit_exceeded`. Each bounded `ActionFrame` records normalized action, affirmative/prohibited/uncertain polarity, directive/quoted/example/explanation/hypothetical mode, target, optional input and output, coordination relation and parent scope. Targets record a head kind, optional fixed file-type class, and path role (`identity`, `storage`, `input`, `attachment`, `unknown`). Outputs record a fixed-format class, role (`requested_result`, `capability`, `attachment`, `example`) and owning action. Raw spans and paths remain local only.

Order matters: (1) tokenize without discarding boundaries; (2) mark quote/example/explanation and negation scopes; (3) resolve independent versus coordinated/alternative/auxiliary clauses; (4) bind head target and component/path relation; (5) bind source input versus requested result destination; (6) project affirmative directive frames through one pure catalog mapping to domain/task/artifact enums. A quoted filename in a direct edit slot is a target; a quoted command in a handbook is content. A path suffix may type a script/dashboard target, but must not turn a brochure or storyboard stored in a JS path into software work. `records in JSON to CSV` yields CSV, while the JSON is input. `with timestamps to CSV` retains the destination. `an app that exports JSON` describes capability, not a separate JSON deliverable.

Preserve the existing ten catalog families, specialized task labels and documented explicit-software precedence in mixed tasks. Where primary work, target identity or multiple results are genuinely unresolved, return `general/general/none` with a **local selection block**, including the deterministic single-choice path; a default tuple alone must not hide uncertainty. Proposed initial bounds (4,096 characters, 512 tokens, nesting depth 4, 16 frames) require compatibility measurement against actual tasks. Overflow must abstain rather than classify a prefix.

## Authority and privacy contract

Raw helper calls and `_features` must use the **same raw-goal parse-and-project function** and return allowlisted enums before the packet is built. `policy.intent_text` may still serve its existing admission/risk purpose but must not erase an explicitly targeted local file before semantic classification. No raw goal, path, filename, parse reason or frame is serialized into packets, receipts or telemetry. Monotonic intake/routed risk flags, catalog binding, journal provenance, test-mode rejection and existing selection/activation safeguards stay unchanged. Parser uncertainty may block selection; it cannot clear authoritative flags or grant permission.

Receipt validation is a separate change: test `_check_choice` against supported nested/top-level `needs_review` and missing, Boolean, nonfinite, out-of-range, inconsistent or subthreshold confidence, preserving valid native receipts at the existing threshold. The source-visible gap is defense in depth, **not** a demonstrated live bypass; do not lower thresholds.

## Falsifiable acceptance before installation

- Keep every current RED expectation unchanged. For each case, compare exact `(domain, task_type, artifact_type)` from raw helpers, `_features` and sanitized packet; count failing **subcases**, not only unittest methods. Exercise negatives, quotation styles and sentence boundaries, example/hypothetical scope, destination/input formats, target head and path attachment.
- Add held-out, domain-neutral metamorphic cases: replacing a topic noun or renaming a storage directory must not change labels when target/output relationships are unchanged; replacing the target head or destination should. Include unknown/conditional/alternative or multiple-output cases that must abstain before inference and state mutation.
- Assert only supported enums and no raw path or goal text leaks. Independently vary intake/routed flags and require monotonic preservation.
- Verify package inclusion/import from standalone CLI, privacy scan, plugin doctor, catalog checks, full bounded per-file suite and independent adversarial review on **the same final source and test hashes**. A later edit invalidates both approvals.
- Only after those gates, install the exact verified bytes into an isolated CTT profile. Then run no more than five CTT-only cycles of two SVGs and one offline HTML film against the frozen comparators. Technical validity and blinded artistic superiority are separate verdicts; no win follows from tests alone.

**Tradeoff:** A restricted grammar will abstain more often than an eager keyword classifier. This is preferable to confidently routing unrelated or prohibited work. Track fixed local reason codes to learn which relations deserve a later generic grammar extension, without leaking private text or tuning to the benchmark subjects.

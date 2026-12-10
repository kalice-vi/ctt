# 08 — Context Controller (load when candidate selection matters)

## Contract

Use `ctt_context` on eligible candidate metadata or source fragments. The controller is not a replacement for the existing memory/LCM provider, skill catalogue, main model or tool verification.

Input: `goal`, `kind=skill|memory|research|evidence`, `candidates=[{id,text,source,privacy,mandatory,scope?,revision?}]`, `public_goal=false` by default. Unknown/privacy-private input is local. Never relabel personal/company/accounting data public merely to obtain free inference.

Output: selected source-preserving candidates, dropped and uncertain IDs, decision receipts, request/question counts, mode and network flag. `shadow` retains the original scoped candidates while recording recommendations; `active` is an opt-in selection lane. Source alignment is not proof a source is true. Low confidence or provider/quota failure retains context.

## Workflow

1. Identify the concrete subgoal/claim and available sources; use retrieval tools before judging.
2. Scope/tenant/time/privacy and required user/system context rules apply before scoring. Mandatory instructions, corrections and skills cannot be dropped by scores.
3. Let local FTS5 shortlist candidates. For multi-label skill relevance ask independent candidate questions, not a forced mutually exclusive route.
4. Shared-input questions are independent. Split dependent checks into another round; do not assume one question can see another answer.
5. Preserve URL/path, quote/excerpt, revision/time and content hash with IDs. Load original skill/source when needed; do not treat a model score as a citation.
6. Use code for numerical/schema/authority checks and main model for new query/hypothesis/plan generation. A classifier cannot choose a missing option.
7. Record the observed selection and downstream test outcome in the runtime task journal. Memoization is valid only for matching goal/scope/source hashes/rubric/policy/model version and never counts as inference.

## Privacy and budget

Free-tier Google input may be used to improve products. Private memories stay on-machine by default; selection changes the context view, not storage. The plugin does not delete or rewrite memory providers. Public web results are processed in shadow mode by default.

Quota is shared project capacity: request, question, input token and in-flight caps are tracked separately. No minimum calls/task, key rotation to evade limits, or background quota-filling loop. Reserve foreground capacity. Repeated identical evidence should use a valid cache rather than another call.

## Return

Resume the current task phase. Context scoring augments source-backed decisions; it does not advance a phase or mark the artifact done by itself.

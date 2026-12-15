## Optional origin and main-owned learning

Notification intake optionally reads the official `ctx.turn_origin()` accessor.
Only actual `process_notification` and `delegation_result` metadata suppress new-task
admission; content prefixes and hook kwargs never grant an exemption. Missing, failed
or malformed accessors report unknown provenance and leave all core hooks/tools
operational. The optional origin capability is newer than the numeric manifest floor;
older builds use the documented unknown-provenance fallback. Verify the actual build
and both capability-present and capability-absent cases; no source monkeypatch or
private database lookup is used.

Main review is the default discovery step after artifact Verify: a typed
keep/improve/create_child/core_proposal record with bounded rationale, concrete
post-final-page findings and observed source IDs. Native fit is an optional explicit
metadata compare; legacy tasks do not fabricate one. The final tail is review →
targeted research → propose → validate and independent review → activate or retain the proposal.

# CTT pyramid workflow architecture

```text
Admission → real Gate → tier Router → Workflow Gate → nested niche gates
  → one blueprint page → shared node → real tools → observed completion → NEXT
  → exact artifact checks → real fit assessment → keep / improve / child / core proposal
  → tier-required Verify / Close → persisted outcome
```

## Source contract

`nodes/` is one reusable materials pool, initially 16 nodes for 25 workflows.
Each node has `node.json`, `guide.md`, and optional reviewable source files:

```json
{"node_id":"research","title":"Research","summary":"Ground the task in sources.","version":"1.0","kind":"guide","executable":false,"source":[]}
```

Blueprints under `workflows/` contain `workflow.json` and a separate file for
each page. A page references material and the allowed next pages, not duplicate
instructions:

```json
{"page_id":"02-research","node_id":"research","next":["03-review"]}
```

The model loads only the current page/node and, when it finishes a row, appends a
record to the mission file beside the artifact. There is no `next` call and no hash
handshake in 4.0.0: the plugin has no runtime, so the ordering is prose the run
follows and the evidence is the record it writes.

## Hierarchy and learning

Ten root work families expose generic and specialized workflows. App development
includes build-app, design-2d-game, fix-app and website-api. Activated learned
blueprints also expose virtual niche gates: their own blueprint is the generic
fallback; later learned children attach below it. Menus are derived from source,
not a mutable registry metadata export. Depth 4, fanout 12, finite paths and
activation budgets prevent unbounded growth. A single eligible option is selected
deterministically without a fabricated model receipt.

End-task fit uses final checks and measured page/material work. `keep` writes
nothing. Mismatches may create one child or improved version, reusing existing
nodes first. Prefer reusable scripts/tools for repeated mechanical work, then
compact guides. Candidate sources stay inside plugin `nodes/learned-*` and
`workflows/learned-*`; they never enter public packages. Canonical candidate
records, evidence and receipts stay in profile `plugin-data/ctt`, not in source.

Main review is the default discovery step after artifact Verify: a typed
keep/improve/create_child/core_proposal record with a bounded rationale, concrete
post-final-page findings and observed source IDs. Native fit is an optional explicit
metadata compare; legacy tasks do not fabricate one. The final tail is review →
targeted research → propose → validate and independent review → activate or retain the proposal. Passive activation requires exact candidate-hash-bound passing observations,
an independent test, privacy/invariant checks and measured size/work reduction
without quality regression. Executable candidates are prepared as source only;
they are never automatically run or activated. Core changes produce proposals
for separate tests/review/PR. The pinned bundled engine is never self-updated.

## Authority, recovery and limits

Runtime SQLite is authoritative; task JSON is a derived view. Frozen source,
source-linked verification, real typed receipts and task checkpoints are distinct.
Edited material or failed/missing checks cannot certify done. Choice receipts
carry the exact bounded public criteria, option IDs and criteria fingerprint;
the authoritative checkpoint derives those criteria from the current catalogue
or fixed fit menu. Genuine inference over a caller-altered menu cannot authorize
selection or final fit. Choice receipts bind the current intake revision as well
as tier and menu. Fit receipts bind the frozen workflow, completed-page
fingerprint and exact verification-check fingerprint, with their journal event
after final page completion; pass-to-pass changes during inference cannot commit
an old fit. Intake Gate receipts retain the revision/fingerprint evaluated
before inference; arrival cannot rebind an old Gate to newer task intake.
Potentially mutating execution observations invalidate both verification and
fit, and old check handles cannot recertify an artifact after that boundary.
Read-only exemptions inspect complete bounded command/expression forms, not
an executable prefix or caller-supplied `read_only` flag. Exact current-task
phase/close housekeeping is separately recognized; unobserved side effects
and arbitrary program truth are not guaranteed. Shell line breaks are control
boundaries, not whitespace inside a read-only exemption. Bypassed turns that
expand into mutating/unknown `execute_code` work are promoted into isolated
tasks, while bounded pure arithmetic stays bypassed. Mutation classification
uses complete original execution arguments/results before privacy redaction or
truncation. Only the derived boolean survives in the journal; invalidation and
stale-check ordering consume that same fact. Public observation checkpoints
cannot replace this derived classification with their own read-only assertion.
Explicit check/failure facts are also derived from complete original tool
results before privacy compaction, so a trailing failed verdict cannot become
a passing outer exit code. The same mutation predicate drives bypass promotion
and write-ahead intent tracking across supported execution/desktop/process
surfaces; outstanding mutating operations prevent `done` closure. Structured
verdicts in mixed log output are scanned within explicit character/line/object
budgets. Exhaustion fails closed instead of certifying an outer successful exit
code from an incomplete prefix. The `file` command has no blanket read-only
exemption because compiling magic databases mutates artifact bytes. Test
suites also execute arbitrary project code and are not read-only exemptions;
their same post-execution observation may certify the newly current revision.
Background-start acknowledgements retain the launch as unfinished and are not
checks. A matching `process_manage` exit observation resolves its bound handle;
foreign handles, polling while running, timeout and interruption do not. Explicit
rollback remains available without a time-based auto-clear.

Reserved task phases use the prescribed public question, criteria, route mapping
and answer key. Helper preflight compares the complete state-derived packet
before network; native receipts retain a privacy-safe phase-contract fingerprint.
Route and done-coverage validate that identity and reject explicit fixtures or
non-native phase receipts. Schema-less historical receipts retain the documented
migration fallback; they are not evidence of new native inference. An
`insufficient_evidence` fit requires more evidence/reassessment or partial
closure, never `done`.

Lifecycle recognition accepts the host's dictionary or JSON-string envelopes;
launch and stdin-submit intents remain bound until observed process exit. A
handle can own several pending calls without replacing the original launch.
Passing verification validates the resulting merged check/gap state, not only
fields in a submitted delta. Structured `checks` failures defeat an outer
successful exit. Privacy filtering discovers sensitive sibling values across
arguments and results before serializing either field. The same bounded JSON
fragment decoder recognizes pretty-printed containers inside mixed logs, so
failed verdicts and sensitive keys do not disappear merely because plain-text
headers precede them. A later authoritative negative Verify invalidates prior
verification/fit, and the close transaction requires the latest Verify to be a
current unambiguous pass rather than counting any earlier phase receipt.

Public observation checkpoints derive check, failure, candidate-validation and
bookkeeping facts from complete returned output before privacy compaction;
caller verdict booleans do not grant evidence authority. Known phase helpers
and task-status operations cannot complete workflow pages, independent of the
transport tool name. Their narrow no-mutation exemption remains for closure.
Git observations are conservatively potentially mutating: repository-local
external diff, textconv and fsmonitor helpers can execute even when diff
conversion flags are disabled. Git remains available, but fresh artifact checks
must follow it; a static argv classifier cannot certify the repository config.

Observed verdict traversal visits all structured container/string values, not a
whitelist of field names. Privacy discovery is a separate complete bounded scan
before display list/depth truncation; if it cannot finish, persistence is refused
instead of retaining unidentified secret echoes. Exact bundled task inspection
is classified as page bookkeeping without extending phase/close mutation
exemptions to status, foreign IDs, shell chains or unknown flags.

Reusable candidate privacy is refusal-only, never a redaction that changes
hash-bound bytes. Validate every new title/guide/passive or executable source
and every reused body before proposal persistence and again before staging or
activation. Scoped known secrets and complete runtime discovery enrich the
shared source scanner; checks do not rely on the candidate title alone.
Credential patterns, sensitive structured values and private/runtime identifiers
are refused. Unknown private prose and deliberately split tokens are not
semantically detectable: this deterministic filter is not a secrecy guarantee.

Notification intake optionally reads the official `ctx.turn_origin()` accessor.
Only actual `process_notification` and `delegation_result` metadata suppress new-task
admission; ordinary content prefixes and hook kwargs never grant an exemption.
Missing, failed or malformed accessors report unknown provenance and leave all core
hooks/tools operational. An accessor returning a valid unknown string uses normal
admission. The accessor is re-read before tools because Hermes clears producer origin
after accepted human steering.

Workflow choice packets use one pure sanitized fingerprint shared by the
helper and service. Before selecting, reload authoritative task state and
refuse an identical previously rejected packet using its mission journal;
no caller-preferred label or lower confidence bypass is introduced. Changed
intake/menu/features permit a fresh packet. Sequential retries are suppressed;
already in-flight concurrent requests are not made single-flight by this guard.
Recognized complete, unquoted safety-only sentences are excluded from positive
intent features; mixed/unknown constraints and quoted source remain conservative.
The optional origin capability is newer than the numeric manifest floor; older
stable/canary builds use the documented unknown-provenance fallback. Verify the actual
build and both capability-present and capability-absent cases; no source monkeypatch
or private database lookup is used.

Activation holds a SQLite writer transaction while the catalog validates and
writes source under one canonical-bundle-keyed process lock. The empty,
transient lock is a sibling outside the source tree and is shared regardless
of profile or caller lock directory. Growth checks are repeated under it;
validation also rejects learned/prepared overflow without counting built-ins.
Repeated activation still checks actual bytes but does not append another
activation event. The first proposal freezes candidate state; ordinary
same-ID proposal writes cannot replace it or erase committed activation.
Only the source-activation commit API may transition that frozen candidate.
This serializes concurrent task authority updates; it is
**not crash-atomic across SQLite and filesystem commits**. An interrupted
commit can leave source files without the corresponding task checkpoint or
an orphaned lock. Inspect exact source, journal and live writers before
recovering a stale lock or retrying; elapsed time alone is not permission to
remove another writer's lock. A checkpoint cannot roll back an external
operation.

Privacy/permissions stay above learned workflows. Credentials use public Hermes
secret scope; no credential store is opened by plugin code. Routing sends fixed
labels, flags and counts, not private goals, names or paths. There is no telemetry.

Progressive reads bound context size but do not prove lower total cost. Measure
main-model turns/tokens, retries, latency and incorrect handoffs too. These are
starting workflows, not universal domain expertise, guaranteed optimal routing
or a promise that every task autonomously improves the system.

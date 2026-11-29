# CTT — Complete The Tasks

![CTT: from a request to a checked result](https://raw.githubusercontent.com/kalice-vi/ctt/3894f21cdea51c15591519eb79739d2042ab9f57/ctt-hero.png)

**Help Hermes finish what it starts.**

CTT gives Hermes a clear path from your request to a checked result. It breaks
bigger jobs into manageable steps, saves progress, and checks the actual output
before calling a task done. When a useful lesson emerges, it can propose a
reusable improvement—with checks and review before it is added.

- **Keep work on track:** follow clear steps instead of juggling the whole job at once.
- **Pick up where work stopped:** save progress and keep unfinished actions visible.
- **Check the result:** use real files and test results, not just the agent's word.
- **Build on useful lessons:** review and test reusable improvements without rewriting the core.

The source tree declares **3.1.1** (pending publication). It keeps everyday
chat lightweight and loads detailed guidance only when needed. The bundled
workflow guidance is **5.1.0**:
research challenges assumptions and reuses suitable work, execution produces a
first usable result before polish, and completion requires fresh checks against
the real user outcome.

[Get started](#setup) · [AI-agent installation guide](docs/agent-installation.md) · [See the detailed decision tree](#follow-the-decisions) · [Technical design](#architecture--the-pyramid)

## What it looks like in practice

> **You:** “Turn this CSV into a report and check the totals.”
>
> **With CTT:** Hermes identifies the result you need, follows the relevant
> steps, saves progress, opens the output and checks the totals. If a check
> fails, it fixes and checks again. If permission or evidence is missing,
> the unfinished work stays visible instead of becoming a premature “done”.

This is an example of the intended workflow, not a guarantee of a perfect
report. Domain rules, good source data and user approval still matter.

## A task, one clear step at a time

![Five understandable steps, with fix/recheck and review safeguards](https://raw.githubusercontent.com/kalice-vi/ctt/3894f21cdea51c15591519eb79739d2042ab9f57/ctt-flow.png)

1. **Understand** the request and what counts as done.
2. **Choose a path** that fits the work: simple stays light, risky gets more care.
3. **Work in steps** — read the next guide, act and save progress.
4. **Check the result** using the actual files and relevant tests.
5. **Review and finish** with evidence, or explain what still needs help.

Useful lessons can become local improvements, but only after checks and a
separate review. Learning is not automatic approval or guaranteed reuse.

## 100 tasks in fast-forward

![Illustrative animation: 100 sequential requests, 90 checked done and 10 waiting for review](https://raw.githubusercontent.com/kalice-vi/ctt/3894f21cdea51c15591519eb79739d2042ab9f57/ctt-100-tasks.gif)

**Illustrative simulation — not a benchmark.** Watch exactly 100 synthetic
task IDs arrive one after another. Some checks lead to fix → recheck; ten
tasks remain visibly waiting for review. The final illustrative count is
**90 checked done + 10 waiting = 100 accounted for** — not 100 guaranteed successes.

Timings, overlapping dots and outcomes are invented to explain the flow.
They do not measure throughput, execution concurrency, cost, token savings
or real runs of 100 tasks. No live models or private data are used.

[Download the interactive HTML](https://raw.githubusercontent.com/kalice-vi/ctt/3894f21cdea51c15591519eb79739d2042ab9f57/index.html)
and open it locally for Play/Pause, Replay, speed and timeline controls.
The file is self-contained and works offline. See [the visual-demo guide](docs/visual-demo.md)
for editable Kanvas artwork and the synthetic timeline source.

## Follow the decisions

![Illustrative fast-forward: 100 task IDs branch through Gate, tier routing, workflow selection, checks and review](https://raw.githubusercontent.com/kalice-vi/ctt/0721b14d81f42698a28ad8363046b6438ac08145/ctt-decision-tree.gif)

[Open the interactive decision tree](https://raw.githubusercontent.com/kalice-vi/ctt/0721b14d81f42698a28ad8363046b6438ac08145/ctt-decision-tree.html) locally to trace any task ID. Pan, zoom or choose Overview;
Auto-follow tracks the active branch. The map shows the actual ten work families
and their workflow choices, while a live-style event log and counters show how
these **synthetic** requests move through the diagram.

- **Gate:** start new, resume, or wait when the result is uncertain.
- **Route:** code selects Lite, Standard or Controlled; this is not an extra model call.
- **Choose work:** navigate the relevant family and workflow; Lite may use a
  deterministic shortcut rather than another model decision.
- **Check and close:** failed checks can send work back to fix → recheck;
  Standard/Controlled retain Verify/Close decisions. Missing evidence or
  approval stays waiting. A reusable improvement needs separate review.

The GIF is a **45-second illustration (360 browser-rendered frames), not a
benchmark**. Connectors and gold particles follow the same geometry: lines
stay muted throughout, while a node glows only when a bright task dot touches
it and goes dark when the dot leaves. Task arrivals continue across multiple
paths into the later half. The ten workflow families use compact selection
slots and a join before the next page; click an ID for its exact named
workflow. The complete catalog is displayed for orientation; real CTT loads
only the eligible menu and next page, not all branches at once. The 100
choices, timings, overlapping dots, outcomes and decision-visit counts are
invented, not measured task execution, concurrency or model-call counts.
See the [visual-demo guide](docs/visual-demo.md) for the detailed explanation
and tests.

## The Tea Ride — HTML-first session benchmark (two frozen comparators)

[The Tea Ride](https://github.com/ChetasLua/the-tea-ride) is an **81.6-second
single-file HTML/Three.js/WebGL film**. Its deliverable is the live offline
`index.html` plus any changed `src/` files and truthful `NOTES.md`; it is not an
MP4. The score, synth and picture are generated by code in the browser. An MP4
may be produced later by an independent QA harness as secondary evidence, but
it is never the session artifact or a substitute for exercising the HTML.

The first three-arm attempt used the correct upstream source and brief
(`84912273179ebe54d8a4746a3e83845cfaf4e4d8`, brief SHA-256
`bd1cfc3ef9de519fae1447b8d435572ad975058bf9f1ffd9b5f1a9614a5fc3c3`), but it
is **not a valid completed HTML comparison**:

- Hermes-only produced a modified `index.html`/`src/` checkout and notes.
- The **first** Superpowers and CTT launches hit provider `401 Invalid API key`
  before valid edits. A separately recorded Superpowers infrastructure recovery
  produced a modified HTML/source checkout and notes; CTT still has no valid
  edited HTML. The interrupted attempts remain part of the record.
- The two published MP4s remain in the visual asset branch only as
  **historical secondary QA renders** of the Hermes-only and Superpowers
  recovery HTML builds—not as film-session deliverables or standalone quality
  scores. The primary HTML/source artifacts are linked below.
- No CTT win/loss conclusion is drawn from that attempt. The CTT plugin must
  pass its own full-suite and independent-review gates before an HTML-first CTT
  run. The corrected comparator redo kept earlier receipts and artifacts intact.

- [Hermes-only offline HTML](https://raw.githubusercontent.com/kalice-vi/ctt/41eb10c22dbb2984f79a8f6c2c85c2ec243ff376/benchmark-film/html/hermes-only/index.html) · [source](https://github.com/kalice-vi/ctt/blob/41eb10c22dbb2984f79a8f6c2c85c2ec243ff376/benchmark-film/html/hermes-only/88_film.js) · [notes](https://github.com/kalice-vi/ctt/blob/41eb10c22dbb2984f79a8f6c2c85c2ec243ff376/benchmark-film/html/hermes-only/NOTES.md)
- [Superpowers recovery offline HTML](https://raw.githubusercontent.com/kalice-vi/ctt/41eb10c22dbb2984f79a8f6c2c85c2ec243ff376/benchmark-film/html/superpowers-recovery-1/index.html) · [source](https://github.com/kalice-vi/ctt/blob/41eb10c22dbb2984f79a8f6c2c85c2ec243ff376/benchmark-film/html/superpowers-recovery-1/88_film.js) · [notes](https://github.com/kalice-vi/ctt/blob/41eb10c22dbb2984f79a8f6c2c85c2ec243ff376/benchmark-film/html/superpowers-recovery-1/NOTES.md)

The **corrected HTML-first comparator redo** used two fresh isolated sessions,
Hermes-only and Hermes + Superpowers, from upstream source commit
`84912273179ebe54d8a4746a3e83845cfaf4e4d8` and a byte-identical
[brief](https://github.com/kalice-vi/ctt/blob/4f7c980cb52fe11cbad42c2cde1aea8cac0659d6/benchmark-film/html/html-redo-brief.md)
(SHA-256 `6d7c66558d2c28fa61d868e0033034dc5f1f15782a59ed5b5e439826e0f1ab31`).
Both sessions exited 0 and delivered modified offline HTML/source and notes;
filmed MP4 files were **not** their deliverables. Source, score, synth and player
invariants and HTML-versus-build byte equality were checked. Both local
`file:///` pages (whose bytes match the published Git blobs) loaded a canvas
and changing scene text in a real browser. Their own Chrome QA records
supply timeline/audio/controls and looping checks. These are agent-reported
checks, **not** an independent full-duration playback certification. The
Superpowers run reported headless fullscreen denied. A sampled 54.6-second
frame has an ambiguous rider/wing overlap; still images cannot establish a
persistent glitch or rank the motion. No blinded creative verdict is claimed.

- [Hermes-only redo: offline HTML](https://raw.githubusercontent.com/kalice-vi/ctt/4f7c980cb52fe11cbad42c2cde1aea8cac0659d6/benchmark-film/html/hermes-only-redo/index.html) · [film source](https://github.com/kalice-vi/ctt/blob/4f7c980cb52fe11cbad42c2cde1aea8cac0659d6/benchmark-film/html/hermes-only-redo/88_film.js) · [air/flock source](https://github.com/kalice-vi/ctt/blob/4f7c980cb52fe11cbad42c2cde1aea8cac0659d6/benchmark-film/html/hermes-only-redo/66_air.js) · [notes](https://github.com/kalice-vi/ctt/blob/4f7c980cb52fe11cbad42c2cde1aea8cac0659d6/benchmark-film/html/hermes-only-redo/NOTES.md)
- [Superpowers redo: offline HTML](https://raw.githubusercontent.com/kalice-vi/ctt/4f7c980cb52fe11cbad42c2cde1aea8cac0659d6/benchmark-film/html/superpowers-redo/index.html) · [film source](https://github.com/kalice-vi/ctt/blob/4f7c980cb52fe11cbad42c2cde1aea8cac0659d6/benchmark-film/html/superpowers-redo/88_film.js) · [notes](https://github.com/kalice-vi/ctt/blob/4f7c980cb52fe11cbad42c2cde1aea8cac0659d6/benchmark-film/html/superpowers-redo/NOTES.md)

Download each HTML file and open it offline; GitHub's raw-file endpoint may
serve it as a download rather than execute a browser film inline. The two
**original** HTML links above remain historical artifacts of the invalid first
comparison, not the frozen corrected-redo comparators.

CTT still has no approved film result. Its domain-neutral classifier work is
held on the development branch: the latest independent adversarial review
rejected it, so the full-suite and installation/CTT-only creative rerun gates
remain closed. [Read the HTML-first CTT-only protocol](https://github.com/kalice-vi/ctt/blob/work/ctt-intent-frames/docs/benchmark-ctt-only-protocol.md)
for the fixed evaluation boundary and five-cycle maximum.

## Nine matched SVG sessions: fantasy village, city district and Tea Ride

The same `qwen3.8-flash` model and budget ran in nine isolated sessions,
launched in two concurrent batches: Hermes-only, Hermes + Superpowers, and
Hermes + CTT for each of three byte-identical-per-subject briefs. These are the
actual, unmodified SVG files, not synthetic animation frames. Click a preview
for its full vector artifact; read the [briefs, hashes and limitations](https://github.com/kalice-vi/ctt/blob/dd9fee40511489b063a87cf3dae17288d521d746/benchmark-311/README.md).

### Fantasy starter village

| Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---:|:---:|:---:|
| [![Briarhollow, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/village-none.svg)](https://github.com/kalice-vi/ctt/blob/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/village-none.svg) | [![Bramblewick, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/village-superpowers.svg)](https://github.com/kalice-vi/ctt/blob/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/village-superpowers.svg) | [![Mossford, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/village-ctt.svg)](https://github.com/kalice-vi/ctt/blob/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/village-ctt.svg) |

### Contemporary city district

| Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---:|:---:|:---:|
| [![Lumen Quarter, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/city-none.svg)](https://github.com/kalice-vi/ctt/blob/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/city-none.svg) | [![Lantern Quay, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/city-superpowers.svg)](https://github.com/kalice-vi/ctt/blob/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/city-superpowers.svg) | [![Lantern Quarter, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/city-ctt.svg)](https://github.com/kalice-vi/ctt/blob/48f94352e30206feae3d3721a0a618f4f57d2788/benchmark-311/city-ctt.svg) |

### The Tea Ride — original key art

The third brief draws on [The Tea Ride](https://github.com/ChetasLua/the-tea-ride)
as a subject, not as a publication destination. The three arm outputs are
independent original SVG illustrations; the film repository was not modified.

| Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---:|:---:|:---:|
| [![Tea Ride key art, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/dd9fee40511489b063a87cf3dae17288d521d746/benchmark-311/tea-ride-none.svg)](https://github.com/kalice-vi/ctt/blob/dd9fee40511489b063a87cf3dae17288d521d746/benchmark-311/tea-ride-none.svg) | [![Tea Ride key art, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/dd9fee40511489b063a87cf3dae17288d521d746/benchmark-311/tea-ride-superpowers.svg)](https://github.com/kalice-vi/ctt/blob/dd9fee40511489b063a87cf3dae17288d521d746/benchmark-311/tea-ride-superpowers.svg) | [![Tea Ride key art, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/dd9fee40511489b063a87cf3dae17288d521d746/benchmark-311/tea-ride-ctt.svg)](https://github.com/kalice-vi/ctt/blob/dd9fee40511489b063a87cf3dae17288d521d746/benchmark-311/tea-ride-ctt.svg) |
| 545 s | 515 s | 745 s |

All nine SVGs parsed and rendered offline and have corresponding original receipts.
**The CTT SVGs passed artifact checks, but all three CTT workflow missions
remained partial because hierarchical workflow selection was unresolved
(`needs_review` below the confidence threshold). They are not CTT workflow
passes.** The Tea Ride CTT arm was slower than both comparators; this does not
prove visual quality or a general performance effect. There is one creative
sample per setup, with no blinded quality score or proof of a general winner.

> **Catalog status.** This is the source distribution for CTT 3.1.1.
> Catalog installation by name is available only after a Hermes maintainer
> reviews and merges the pinned entry. A submission is not approval.

## Compatibility snapshot

<details>
<summary>For integrators: versions, tools, hooks and host compatibility</summary>

| Field | Value |
|---|---|
| Plugin version | `3.1.1` |
| Bundled skill version | `5.1.0` |
| `requires_hermes` | `>=0.23.2` — a SemVer floor, not a CalVer date |
| Author / maintainer | `kalice-vi` |
| Tools | `ctt_task`, `ctt_context`, `ctt_workflow` |
| Hooks | `pre_llm_call`, `subagent_start`, `pre_tool_call`, `post_tool_call`, `transform_tool_result` |
| Python dependencies | none — standard library only |
| Platforms | Linux, macOS, Windows |
| License | MIT; see `THIRD_PARTY_NOTICES.md` |

**Optional host capability:** public `PluginContext.turn_origin()`. When available,
CTT uses host-owned metadata to distinguish process/delegation notices from ordinary
intake. Text prefixes and hook kwargs never authenticate notices. Missing, failing or
malformed accessors mean unknown provenance, not a plugin compatibility failure:
intake, tools, observations and subagents remain operational on supported older hosts.
No Hermes update or local host patch is required for this feature.

</details>

## Principles

- **Evidence over labels.** Geometry, tests and observed tool results decide a claim;
  a checkpoint, status read, model self-report or successful write does not.
- **Narrow loading.** One gate, one tier, one menu page, one workflow page and one
  node at a time. Guides are progressive and loaded on demand; the full workflow is
  never flattened into a prompt.
- **Main-owned discovery.** After artifact verification the main model reviews the
  actual instructions, work and possible reuse. Native fit is an optional, explicitly
  attributed metadata compare, never a silent relabel.
- **Bounded learning.** At most one candidate per task, hash-idempotent, privacy-
  refusing and validated by observed checks before activation. Shipped core is
  immutable; changes are proposals for independent review.
- **Honest metrics.** Byte/step/page figures are completion metrics, not measured
  savings or automatic optimality. Absent credentials or provenance are reported,
  never fabricated.

## Architecture — the pyramid

<details>
<summary>How it works under the hood: routing, progressive pages, verification and learning</summary>

CTT narrows the work at each layer instead of presenting the whole decision
space to the model at once.

```mermaid
flowchart TD
    A[Turn arrives] --> B{Ordinary chat or self-contained answer?}
    B -- yes --> C[Answer directly - no CTT task]
    B -- no --> D[Admitted task: use supplied handle]
    D --> E[Real Gate - typed Decision receipt]
    E --> F{Usable NEW or CONTINUE?}
    F -- no --> X[Report unavailable or uncertain - do not route]
    F -- yes --> G[Deterministic Router - upward only]
    G --> H[Lite]
    G --> I[Standard]
    G --> J[Controlled]
    H --> K[Workflow Gate - root family to children to niche]
    I --> K
    J --> K
    K --> L[Progressive pages]
```

The tier router can escalate on research, ambiguity, verification failure or risk;
it never relabels work to finish cheaply.

### 1. Admission

Ordinary conversation, thanks, and self-contained questions that need no
research, live state, artifact or action are answered directly. Mixed
greeting-plus-task requests, attachments, contextual requests, unknown input
and anything with risk stay admitted. A runtime-supplied task handle is used as
given; a second ad-hoc state is never created.

### 2. Intake Gate

An admitted task runs a real Gate through the Decision adapter: typed closed
options, a durable receipt, and zero generated rationale. Failed,
uncertain or low-confidence Gate results **do not** authorize routing and are
never presented as a successful selection. Private goal text is not uploaded
to classify the task; only a small sanitized feature contract is sent by
default.

### 3. Tier Router

Routing is deterministic and code-owned. It selects **Lite**, **Standard** or
**Controlled** and can only escalate. New research, ambiguity, verification
failure or risk moves a task upward; it never relabels work to finish cheaply.
Lite uses observed checks and deterministic close; Standard and Controlled
retain real Verify and Close decisions. Controlled adds authority checkpoints
— it is **not** a grant of permission and not a universal tool firewall.

### 4. Hierarchical Workflow Gate

After the tier is fixed, a semantic **Workflow Gate** chooses one of up to ten
root families (app development, marketing, research, data processing,
accounting, documents, operations, education, creative, general). The chosen
family exposes its own children, and niche gates are used only where useful.
Every family also ships its own generic workflow as the stop/fallback path.
A singleton eligible choice is deterministic and records no inference receipt.
The full tree is never flattened into one prompt. A workflow choice is accepted
only when backed by a valid receipt bound to the exact menu and goal/tier
revision.

### 5. One page, one node

All workflow source lives in the plugin tree:

- `nodes/` — one shared material pool. A node directory holds `node.json`,
  `guide.md` and optional reviewable scripts, tools or skill source. Node IDs
  are stable and deduplicated. Bundled nodes cover contract, research, design,
  build, debugging, API mapping, marketing, source analysis, data
  transform/reconciliation, test, review, reflection and delivery.
- `workflows/` — a compact `registry.json`, gates as small JSON sibling menus,
  and one directory per workflow containing `workflow.json` plus **one page
  JSON per step**. A page carries `node_id` and `next`; instructions live in
  the node and are never repeated across pages.

The engine loads only the current siblings, current page and current node.

```mermaid
flowchart TD
    M[menu: current gate only] --> S[select: exact menu receipt]
    S --> P[page: one node and content hash]
    P --> W[Do page work with real tools]
    W --> N[next: observed post-page source ID]
    N --> P
    N --> V[Final page: fresh delivery observation]
```
Depth and branching are bounded; cycles, unreachable pages, dangling IDs and
path traversal / symlinks are rejected, and every path has a finite stop.
Deterministic `next` cannot skip pages; current content hashes and observed
completion-source IDs are checked before advancing. Completion observations
must be successful, newer than the current page read and unique across pages.

### 6. Verify

A checkpoint is neither proof nor rollback. Verification requires actual
checks whose verdicts reference observed tool results. An untested requirement
is a blocking gap. A later edit to a tested artifact invalidates the earlier
verdict and the checks must be run again on the exact final file. A successful
read, write or status query is not a validation check: execute assertions or
return a structured behavior-validation verdict. Successful execution alone
does not prove semantic coverage.

### 7. Fit and learning

```mermaid
flowchart TD
    AV[Artifact work] --> V[Verify - source-linked checks and current pass]
    V --> R[Main review - typed keep / improve / create_child / core_proposal]
    R --> Q[Targeted research when useful - license, version, deps, tests]
    Q --> PR[propose - hash-bound candidate]
    PR --> CV[Validation - two observed checks plus independent candidate test]
    CV --> AC[activate or retain the proposal]
    R -. optional explicit metadata compare .-> NF[native fit - completion metrics only]
```

Artifact checks and process learning stay separate: a review never replaces a
check, and a completion metric is not a measured saving.

After current artifact verification, the main model reviews the actual guides,
execution and reuse opportunities. It records `keep`, `improve`, `create_child`
or `core_proposal` with a bounded rationale and observed findings. Native
`reflect` remains an optional, separately attributed metadata assessment; an
uncertain native result is never silently relabeled. Review is not an inference
receipt. At most one candidate per task is frozen; reused node bytes are bound
to the same candidate hash. Unrelated catalog growth does not invalidate the
selected material.

- **Discover before comparing.** Inspect clarity, omitted cases and repeated work.
  Research existing skills or external source only for a concrete opportunity;
  inspect license, pinned version, dependencies and behavior before reuse.
- **Small changes count.** A passive prompt refinement is a valid candidate.
  Candidate metrics compare actual old/new material. Completed-page totals are
  completion metrics, not savings or a quality benchmark.
- **Validate exact bytes.** Promotion needs two distinct observed checks plus a
  candidate-bound independent test. A quality-gain path may accept a larger guide
  when matching integer coverage observations improve and regressions remain zero.
  Any observed behavioral regression blocks activation even for shorter text.
- **Keep core immutable.** Learned material uses local `nodes/learned-*` and
  `workflows/learned-*`; it is excluded from public packages. Core changes produce
  a reviewable proposal, never an in-place update. Executable source is prepared,
  not automatically executed or activated.
- **Keep authority bounded.** An identical review is idempotent. After candidate
  checks invalidate artifact verification, rerun artifact checks and explicitly
  rebind the unchanged review to fresh Verify. A reviewer label is recorded
  provenance, not proof of actual independence; use a separate substantive reviewer.

See the on-demand [learning reference](skills/ctt/references/learning.md).

### 8. Close

Runtime records `done`, `partial` or `blocked` from current verification and the
selected tier's decision requirements. Done requires completed pages, a current
review/fit, no unresolved operations and any selected improvement's validated
activation or core proposal. A latest partial/blocked/uncertain verdict is never
overridden. A retained, unvalidated improvement remains partial, not done.

</details>

## Privacy, credentials and disclosures

- **Zero-key installation.** The plugin loads without credentials. Live typed
  Decisions require `GEMINI_API_KEY` or `GOOGLE_API_KEY` through Hermes's managed
  profile secret scope; unavailable entitlement/quota is reported, not fabricated.
- **Network.** Native Decisions call Google's API with sanitized fixed-label
  features by default. Private/unknown context selection remains local. An
  explicitly configured host fallback is separately attributed and requires review.
  Main-owned review and deterministic singleton routing add no Decision inference.
- **Reads.** Hooks receive task/tool context, read bundled nodes and workflows,
  and may discover skill descriptions through the host. Plugin runtime does not
  open credential files, browser profiles, keychains or other token stores.
- **Writes.** Journals and receipts use the active profile's `plugin-data/ctt`.
  Validated passive learning writes bounded local learned node/workflow source.
  It does not replace reviewed shipped core or fetch a self-update.
- **Execution.** Guides use ordinary host-approved tools. No daemon, cron job,
  telemetry, auto-approval, runtime core override or autonomous candidate execution
  is installed. Host/user permissions remain authoritative.
- **Distribution.** Only allowlisted reviewable source, static manifests, licenses
  and English documentation are public. Runtime metadata, private learned source,
  receipts, personal/business data, caches and secrets are excluded and scanned.
- **Origin fallback.** Without optional `turn_origin()`, admitted turns preserve
  the active task. For genuinely separate work use
  `ctt_task(action="begin", force_new=true, goal="...")`. Unknown notification
  text does not authenticate an exemption. A callable accessor returning `None`
  means no tagged machinery origin, not authenticated human input.

## Setup

For AI agents: [installation and operation README](docs/agent-installation.md).

### Development / local install (available now)

1. Clone the source repository:

   ```bash
   git clone https://github.com/kalice-vi/ctt.git
   cd ctt
   ```

2. Validate with a Hermes that satisfies the numeric floor. The public
   `PluginContext.turn_origin()` accessor is optional; check it with the installed
   bundle's native status rather than patching the host:

   ```bash
   hermes plugins doctor .
   hermes plugins install .
   ```

3. Optional: configure a provider key in the active Hermes profile using
   Hermes's own secret settings. Do not place it in repository files.

### Catalog install (planned, not yet available)

A single catalog entry `plugin-catalog/ctt.yaml` will be proposed to
`NousResearch/hermes-agent` with a full 40-character commit SHA. Installation
is by name (`hermes plugins install ctt`) only after a maintainer reviews and
merges that PR. Branches, tags and short SHAs are not valid pins. See
`docs/catalog-submission.md`.

### Verify locally

```bash
python -m unittest discover -s tests -v
python scripts/validate_catalog.py --strict
python scripts/privacy_scan.py --include-tests
python scripts/package_source.py --check
python scripts/package_source.py --out dist/ctt-source.zip
```

The CI workflow runs the stdlib unit tests and these lightweight checks on
Linux and Windows. It deliberately does **not** run the full Hermes core suite.

## Limits — what CTT does not claim

- No claim of automatic optimality. The tier router and workflow gate are
  heuristics and typed decisions, not a proof that the chosen path is best.
- No claim of guaranteed token savings. The architecture bounds what is loaded
  per step; measured page/node/instruction-byte metrics are used only as local
  fit evidence, not a universal efficiency promise.
- No domain expertise is asserted for any workflow family. Families are
  starting menus with a generic fallback.
- Local candidates are not automatically promoted. Activation is gated by
  observed evidence and can be refused.
- Live model-gate behaviour, integration quality and end-to-end autonomy
  require their own fresh tests; unit fixtures and memoized decisions do not
  count as successful inference.

## Repository hygiene

The repository is public-source only. It contains no private goals, cached
task data, session IDs, user paths, logs, evaluation reports or generated
metadata. `scripts/privacy_scan.py` rejects credential patterns and forbidden
file names; `scripts/package_source.py` builds a deterministic source-only ZIP
from an explicit allowlist. Local `learned-*` materials are never packaged.
Third-party design attributions are preserved in `THIRD_PARTY_NOTICES.md`.

## License

MIT — see `LICENSE`. Third-party notices are in `THIRD_PARTY_NOTICES.md`.

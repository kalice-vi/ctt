# CTT — Complete The Tasks

**Help Hermes finish what it starts.**

CTT gives Hermes a clear path from your request to a checked result. It breaks
bigger jobs into manageable steps, saves progress, and checks the actual output
before calling a task done. When a useful lesson emerges, it can propose a
reusable improvement—with checks and review before it is added.

- **Keep work on track:** follow clear steps instead of juggling the whole job at once.
- **Pick up where work stopped:** save progress and keep unfinished actions visible.
- **Check the result:** use real files and test results, not just the agent's word.
- **Build on useful lessons:** review and test reusable improvements without rewriting the core.

The source tree declares **4.0.0**. It keeps everyday
chat lightweight and loads detailed guidance only when needed. Workflow choice
is ranked, not automatic: the decision model scores only the current sibling
workflows, and the main model reads short previews, stops at the first fitting
one, recurses into its children, or composes a task-local workflow. The bundled
catalog is **markdown-first**:
research challenges assumptions and reuses suitable work, execution produces a
first usable result before polish, and completion requires fresh checks against
the real user outcome.

[Get started](#setup) · [AI-agent installation guide](docs/agent-installation.md) · [See the detailed decision tree](#follow-the-decisions) · [Technical design](#architecture--the-pyramid)

## What changed in 4.0.0

Everything that decided, gated, checkpointed or nudged is gone. `plugin.yaml` now declares
`provides_tools: []` and `provides_hooks: []`, and `register()` is a real function that
registers nothing — the host needs the surface, the plugin needs no capability. What ships
is `md-catalog/`: a gate table, workflow files and node guides, read one at a time.

Three consequences a reader of the older entries below will otherwise trip over. A tool
call is no longer a step in a run, so `ctt_task`, `ctt_context` and `ctt_workflow` do not
exist and nothing should call them. There is no loader, no behaviour-module hot reload and
no three-tier immutability to reason about, because there are no modules. And the
receipts a run writes come from the mission file it keeps beside its artifact, not from
the plugin.

**All entries below this one describe the 3.x machinery and are kept as history.** They
are accurate for the versions they name and describe code that is no longer in the tree.

## What changed in 3.4.0

The markdown catalog is wired in behind `CTT_CATALOG`. Setting it to `markdown` reads the plan
from `md-catalog/workflows/*.md` and the node tree under `md-catalog/nodes/required/<id>/` and
`md-catalog/nodes/optional/<id>/`; anything else keeps the JSON tree. Rolling back is a variable,
not a revert.

Wiring it up found three real bugs, none of them in the markdown:

1. The runtime loads its own catalog copy, separately from the service. Switching only the
   service left the runtime fingerprinting menus with the JSON module, so a valid selection
   was rejected as *not bound to the current menu*.
2. `MarkdownCatalog._revision()` returned 16 hex characters; the runtime requires a full
   64-character digest before it accepts a main-owned choice.
3. `NEXT_GATE_WITH_OPTIONS` takes three arguments and the gate-descent branch passed two. The
   `TypeError` was swallowed by a bare `except Exception`, which fell back to the bare
   "call select again" hint — the exact advice the branch existed to replace. **This one was
   not markdown-specific: it broke the JSON catalog identically, and it is why round 7 read
   zero pages.**

Both catalogs then walked the same three tiers identically:

    [markdown] gate descent: kind=gate options=2 ['creative-asset','creative-generic']
    [markdown]   leaf: kind=workflow page=authority   node=authority guide=2744ch
    [json]     gate descent: kind=gate options=2 ['creative-asset','creative-generic']
    [json]       leaf: kind=workflow page=01-contract node=contract  guide=2852ch

Suite on these bytes: **5 failed, 813 passed, 2 skipped, 625 subtests** — the same five
classified in `markdown-catalog/CODE-FROZEN.md`, unchanged.

### Benchmark: round 9, and what it actually measured

Three CTT arms ran on the markdown catalog. All three produced their artifact, none timed out.
The artifacts did **not** beat the comparators, and the cause is worth more than the result:
**the arms never read the catalog.** They called `ctt_workflow(action="select")` zero times;
they loaded the plugin skill and followed `references/NN-*.md` instead. `SKILL.md` mentions
`references/` nineteen times and `workflows/`/`nodes/` zero times.

So round 9 measured the old references tree, not the optimized nodes. Coverage judged by eye
is fine — the village artifact draws all seven required elements, labelled differently from the
checker's word list — but the projection clash the design and review nodes exist to prevent is
still present in all three. Full evidence, receipts and reasoning in
[`docs/benchmark/round9/RESULT.md`](docs/benchmark/round9/RESULT.md).

Next: route `SKILL.md` through the workflow API so the model reads the nodes, then re-run
round 9 unchanged.

## What changed in 3.3.6

Workflow selection and page advance stop being dead ends. A recorded benchmark arm
selected a workflow correctly, read page one, then spent the rest of its budget
guessing because three separate refusals gave it nothing to act on.

**A missing route no longer blocks selection.** `rank`, `inspect` and `select` used to
refuse outright with *"Usable routed tier required before workflow selection"* until
`ctt_task(action="route")` had recorded a tier. An unrun routing step is not a statement
about the work, so the tier is now derived from the mission's own intake features with
the same policy the router uses. A recorded route still wins, and a route can never
lower the derived value.

**A rationale in a documented container is found.** `compose` read only a top-level
`rationale`, but the schema exposes `payload` and `evidence` containers, so a caller
holding a reason puts it there. It now reads all three and still refuses a call that
carries none.

**Advance refusals say what to do.** *"Workflow completion evidence must occur after the
current page read"* now names the page, the read event and the offending source, and
says to do the page work and then take a fresh id from `ctt_task(action="status")`.
The unknown-source refusal lists the most recent observed ids. The page hint itself now
states the rule up front: an id from before the read is stale, and an id used by an
earlier page is a replay — so a session does not learn it by failing.

## What changed in 3.3.5

Editing a behaviour module now takes effect on the next tool call, without restarting
the host. One restart is needed to install this, and none afterwards.

**Three tiers, and only three.** The core — `ctt_host`, tool registration and therefore
the tool schema — stays immutable: changing what a tool *accepts* still needs a restart.
Behaviour modules (`ctt_workflow_service`, `ctt_workflows`, `ctt_policy`,
`ctt_retrieval`, `ctt_context`, `ctt_intent_frames`) are re-executed when their source
bytes change. Workflows and guides were already data, read from disk per call.

**What the loader does, and why each part exists.** It reads the file until two
consecutive reads agree, hashes those exact bytes, compiles those exact bytes (never
through `__pycache__`), registers the module before executing it — `@dataclass` resolves
`sys.modules[cls.__module__]` while the class is being created — and restores the
previous module if execution fails. A cache hit also reclaims the `sys.modules` slot if
something installed a foreign module under the same name.

**Measured, not asserted.** A marker inserted into the service module did not appear on
the next call in a running process. The same probe now returns `a -> b`, a failing
reload keeps the previous module, and `ctt_task status` reports `code` (the digest the
process would execute) next to `code_disk` (the bytes on disk), so a receipt can no
longer claim code the process never imported.

**Two independent reviews, both failing first.** Round one returned five findings: policy
still cached, a half-executed module published on failure, digest and body from two
reads, dependencies not re-linked, and a stamp that described the disk rather than the
loaded module. Round two confirmed those five repaired and returned four new ones: a
syntactically valid prefix published mid-write, a self-reload deadlock, an empty file
served as stale code, and `ctt_runtime` pinning `ctt_policy` at import. All are fixed
and pinned by tests. The suite itself caught a fifth regression (a cached module leaving
a hijacked `sys.modules` slot in place) before any release.

**Limits, stated.** A circular reload (A loads B which loads A) is not supported. A
writer that pauses longer than ~120 ms mid-file can still be read as a valid prefix;
an atomic write (temp file + rename) is the only complete answer and belongs to the
editor. The loader cache is bounded at 64 modules.

**Suite on the released tree:** 783 passed, 2 skipped, 620 subtests, exit 0.


## What changed in 3.3.4

Every shipped workflow now reviews the finished artifact before delivery. Twelve of
the twenty-five did not, and the workflow the router picked for the pelican task —
`build-app` — was one of them. Its pages were contract, design, build, test,
delivery: five pages, no review. So the 5,175-byte review guide, written to catch
physical defects in an artifact, could not be reached at all, and the run shipped a
bicycle whose rear triangle did not close and whose rider's feet never met the
pedals.

- `review` is inserted immediately before `delivery` in: `app-development-generic`,
  `build-app`, `data-transform`, `design-2d-game`, `document-draft`,
  `education-generic`, `fix-app`, `general-json-check`, `json-data-task`,
  `marketing-generic`, `reconcile-data`, `website-api`. The other thirteen already
  had one.
- New page ids follow the predecessor's number with an `a` suffix (`04a-review`),
  so nothing existing is renumbered and no reference moves.
- Workflows a session composes for one task are not covered: that choice stays with
  the session, because a task-local procedure may legitimately have no separate
  review step.

`tests/test_every_workflow_reviews.py` pins the rule for the shipped catalog: exactly
one review page, reachable from the start page, ordered before delivery, with a
single successor that exists.


## What changed in 3.3.3

The protocol worked and was still not used. In the first clean run on a restarted
host, selection succeeded — ranking, gate, workflow, page — and the contract guide
reached the model verbatim. The session then read **one page of five**, built the
whole artifact, and tried to close. The close was correctly refused ("Selected
workflow pages are not complete"), and only after that refusal did the session read
the reference that explains `next`. By then the artifact was final, so the review and
reflection guidance — the part written to catch exactly the defects the artifact
still had — was never delivered.

The obligation now travels inside the payload the session already has:

- every page read returns a `next` instruction that names the successor page, the
  exact call to make, and states that a close before every page is complete is
  refused;
- the final page says so instead, so the same field never reads as "keep going".

Stated in a document, the rule is optional until the session opens the document.
Stated in the page it just received, it is not.


## What changed in 3.3.2

No behaviour changed. Two inaccuracies were fixed:

- **Loaded modules report their real names.** The host registered submodules under a
  synthetic alias (`ctt_v4_policy`), so a traceback or a `sys.modules` dump named a
  version that never existed. They register as `ctt_policy`, `ctt_runtime` and so
  on. No module in the tree does a plain `import ctt_*`, so nothing can resolve to
  the wrong copy.
- **The README now says where the three-tier framework lives.** It is in `contract`
  — the first page of all 25 workflows — plus `design`, `review` and `reflection`.
  The execution nodes stay one short paragraph each, deliberately: repeating the
  framework on a page read once buys no new decision, and it would charge roughly
  3 KB of near-identical text to every task that opens one. The previous wording
  read as if all sixteen nodes carried the tiers.


## What changed in 3.3.1

3.3.0 shipped a blocker: **no session could select a workflow at all.**

A recorded arm asked for the workflow menu four times, received the same menu each
time, and had every `select` rejected as `Workflow catalogue menu/revision does not
match checkpoint`. With no selection there is no page, and the page is what carries
the node guidance - so the arm ran the whole task having read zero bytes of it.

The menu hands out choices with optional provenance (`summary_source`,
`summary_hash`) and a fingerprint computed over that full list. A caller can be
given the same choices with those two keys trimmed, in which case the value it can
echo is the fingerprint of the trimmed form. Both are the same menu at two levels
of detail, and the validator compared against exactly one of them with `==`. Neither
value was wrong; the equality test was.

- `select` now accepts either fingerprint the server can derive from the live
  catalogue. This does not weaken the binding: the caller still has to produce a
  value that only the current catalogue yields, and an unrelated value is refused.
- The catalogue module is reloaded when its source signature changes. A long-lived
  process otherwise keeps the first version it imported for its whole life, so an
  upgraded bundle was served from the previous version's code - which is how a
  process that reported the new version still emitted the old menu.

This release also corrects how 3.3.0 was cut. 3.3.0 was published on a targeted
test run while the full suite had not yet been executed on that commit; the full
suite afterwards reported failures. The versions here are published only after a
full run of the suite on the exact commit, with the exit status read directly
rather than through a pipe.

## What changed in 3.3.0

This release tightens what "checked" is allowed to mean. It came out of a failure:
in a recorded single-prompt benchmark, a CTT session closed by reporting a finished,
verified artifact whose pelican had its wing and both legs torn off the body, and
whose road reset visibly every cycle. Every mechanical check it ran passed. The
checks were real; they were simply not asking whether the thing was right.

- **Criteria are written in three tiers.** Mandatory (the user's own words),
  quality (what the craft requires), and proposed extension (what would make the
  artifact genuinely usable — standards, law, practice — that the user did not ask
  for). Every Tier 3 item carries an estimated cost and is proposed for the user to
  accept or reject; it is never assumed. An unbudgeted extension turns a bounded
  task into an open project.
   These tiers live in the nodes that write and grade criteria: `contract` — the
   first page of all 25 workflows — plus `design`, `review` and `reflection`. The
   execution nodes (`build`, `json-data`, `debugging`, `data-transform`, `marketing`
   and the rest) stay one short paragraph each. Repeating the framework into a page
   read once buys no new decision, and it would charge roughly 3 KB of near-identical
   text to every task that opens one.
- **An input reviewer checks the plan before anything is built.** It sees the brief
  and the plan, nothing else, and hunts for criteria that cannot be measured
  ("recognizable", with no pass condition) and steps that cannot produce the
  outcome they claim. This is the cheapest place to fix a weak bar, because the
  artifact does not exist yet.
- **An output reviewer checks the finished artifact.** Brief, approved plan, and
  the artifact with rendered evidence — never the notes or any earlier review. It
  may add criteria, never weaken one, and its additions are split: criteria
  derivable from the brief grade this artifact, while criteria invented while
  looking at it carry forward to the next run. Without that split, "add criteria"
  becomes "fail forever".
- **The retro must read evidence, not memory.** Both reviewers' findings and the
  tool ledger, including how much of the budget the protocol itself consumed. The
  run above spent 54 of 110 tool calls on bookkeeping and 22 of them failed.
- **Pruning is evidenced.** A quality criterion may be retired only after three
  graded runs that never passed; a mandatory criterion may never be retired by the
  session, only by the user.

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

![Five understandable steps, with fix/recheck and review safeguards](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/ctt-flow.png)

1. **Understand** the request and what counts as done.
2. **Choose a path** that fits the work: simple stays light, risky gets more care.
3. **Work in steps** — read the next guide, act and save progress. Ten of them for
   a creative asset, from planning the criteria to auditing the run.
4. **Check the result** using the actual files and relevant tests — and, for
   anything visual, by looking at the rendered picture rather than the source.
5. **Review and finish** with evidence, or explain what still needs help. A row
   that could not be completed keeps its `gap:` and the walk continues past it.

Useful lessons can become local improvements, but only after checks and a
separate review. Learning is not automatic approval or guaranteed reuse.

## 100 tasks in fast-forward

![Illustrative animation: 100 sequential requests, 90 checked done and 10 waiting for review](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/ctt-100-tasks.gif)

**Illustrative simulation — not a benchmark.** Watch exactly 100 synthetic
task IDs arrive one after another and move through the five stages the diagram
collapses from the ten-node ladder: plan → research → build → review → delivery. Fourteen fail a
measured check once and go fix → recheck. Ten end up visibly waiting because
approval or evidence is missing, and five of those never reached a reviewer at
all — they are counted as unreviewed rather than reported as reviewed. The final
illustrative count is **90 checked done + 10 waiting = 100 accounted for**, not
100 guaranteed successes.

Timings, overlapping dots and outcomes are invented to explain the flow.
They do not measure throughput, execution concurrency, cost, token savings
or real runs of 100 tasks. No live models or private data are used.

[Download the interactive HTML](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/index.html)
and open it locally for Play/Pause, Replay, speed and timeline controls.
The file is self-contained and works offline. See [the visual-demo guide](docs/visual-demo.md)
for the generator sources and the synthetic timeline code.

## Follow the decisions

![Illustrative fast-forward: 100 task IDs branch through Gate, tier routing, workflow selection, the contract page, progressive steps, artifact checks and artifact review, then delivery before close](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/ctt-decision-tree.gif)

[Open the interactive decision tree](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/ctt-decision-tree.html) locally to trace any task ID. Pan, zoom or choose Overview;
Auto-follow tracks the active branch. The map shows the actual ten work families
and their workflow choices, then the contract page every workflow opens with, the
progressive pages, the measured artifact checks, the separate artifact review and
the delivery step before close, while a live-style event log and counters show how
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

## Creative comparison — three subjects, three sessions

Two comparator sessions and one CTT session received the identical brief for each
subject, on the same model and provider, with the same 9,000 s ceiling and the
same 320-turn cap. Round 534. Click a tile to open the delivered SVG:

| Subject | Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---|:---:|:---:|:---:|
| Fantasy village | [![Village, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/village-none.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/village-none.svg) | [![Village, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/village-superpowers.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/village-superpowers.svg) | [![Village, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/village-three-tier.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/village-three-tier.svg) |
| Harbour town | [![Harbour, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/harbour-none.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/harbour-none.svg) | [![Harbour, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/harbour-superpowers.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/harbour-superpowers.svg) | [![Harbour, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/harbour-three-tier.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/harbour-three-tier.svg) |
| Pelican on a bicycle (animated) | [![Pelican, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/pelican-none.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/pelican-none.svg) | [![Pelican, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/pelican-superpowers.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/pelican-superpowers.svg) | [![Pelican, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/pelican-three-tier.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/4a00e9a1993ce1a6981ef728eef6e4631b5474d8/current-showcase/pelican-three-tier.svg) |

Each SVG is byte-for-byte what the arm wrote, and each arm's own `NOTES.md`
sits beside it in [`current-showcase/`](current-showcase/) — unedited, so the
claim can be held against the file.

### What the files measure

| Subject | Arm | Wall time | Artifact | Primitives | Animation |
|:---|:---|---:|---:|---:|:---|
| Village | Hermes only | 716 s | 26,581 B | 202 | — |
| Village | + Superpowers | 467 s | 22,426 B | 163 | — |
| Village | + CTT | 5,598 s | 24,694 B | 171 | — |
| Harbour | Hermes only | 1,271 s | 24,010 B | 194 | 12 SMIL |
| Harbour | + Superpowers | 1,446 s | 24,843 B | 193 | 5 SMIL |
| Harbour | + CTT | 4,099 s | 31,139 B | 225 | 4 CSS keyframes |
| Pelican | Hermes only | 627 s | 12,260 B | 63 | 8 SMIL |
| Pelican | + Superpowers | 648 s | 9,990 B | 81 | 5 SMIL |
| Pelican | + CTT | 7,342 s | 12,535 B | 84 | 12 SMIL |

All nine pass the same mechanical checks: the file parses as XML, has one `<svg>`
root and a real `viewBox`, contains no `<image>` and no `data:` URI, references
nothing external, draws real primitives, and — for the animated brief — carries
SMIL or CSS animation across more than one element with no `<animate>` pointing
at an id the document does not contain. A dangling animation target is the
failure this check exists for: the file still renders, still looks right in a
still frame, and does not move.

**Wall time is the one number that separates the arms with no ambiguity.** The
CTT arm is 8× the Hermes-only arm on village, 3× on harbour and 12× on pelican.
That is the cost of reading ten node guides and spawning independent reviewers,
and it is not hidden: it is the same ladder that produces the review record.

### What the ten-node ladder actually did

| Subject | Rows ticked | Declared | Sub-agent spawns | Ladder complete |
|:---|:---:|:---:|:---:|:---:|
| Village | 10 | 10 | 12 | **yes** |
| Harbour | 5 | 10 | 5 | no — stopped at row 6, `review-visual` |
| Pelican | 5 | 10 | 14 | no — stopped at row 6, `review-visual` |

One of three CTT runs walked the whole ladder. The other two stopped at the row
that needs a picture looked at, because the vision service returned HTTP 429 for
the length of that window — and neither reached the output review, the delivery
or the audit behind it. Both wrote unticked rows rather than fake ones, so the
record is honest; what it is not is complete. That failure is why the catalog
now carries a rule that a blocked row is recorded with a `gap:` and the ladder
keeps walking, and why `run_arm.py` records the row count in every receipt. A
receipt that looks identical whether the review half ran or not is a receipt
that cannot be audited.

**Those two denominators were wrong when this table was first published, and the
error is instructive.** They read 7 and 6 because the receipt computed
`declared = len(ticked) + len(unticked)` — it counted the run's own claims and had
no independent idea how many rows the mission contained. A run that stops at row
six and writes no unticked line therefore declares six and reports complete. The
missions themselves listed ten rows each; the real figures are five of ten, and
both receipts said `complete: true` while four rows were unrun. The receipt now
reads the mission's own Node table, and the same fix applied to round 536 exposed
harbour and pelican stopping at six of ten there too. A check that can only agree
with the thing it is checking is not a check.

### Round 535 — ten isolated subagents, condition 1 still not met

Ten real Hermes children, one per reviewer, each handed neutral lettered packages — the SVG, three
full-size frames and the verbatim brief, with no arm names, notes or mapping. All ten answered, all
scores in range. The pre-registered rule was unchanged: on a topic the CTT arm needs 7 of 10 first
places, a +1.0 lead on `requirements`, and no rival above 4 firsts.

| Topic | Arm | firsts | requirements | craft | inspection | mean |
|:---|:---|:---:|:---:|:---:|:---:|:---:|
| village | Hermes only | **9** | **4.80** | **4.70** | 4.00 | **4.50** |
| village | + CTT | 1 | 4.30 | 4.20 | 4.00 | 4.17 |
| village | + Superpowers | 0 | 3.70 | 3.80 | 3.00 | 3.50 |
| harbour | + Superpowers | 1 | **3.40** | **4.20** | **3.40** | **3.67** |
| harbour | Hermes only | **7** | 3.10 | 4.10 | 3.20 | 3.47 |
| harbour | + CTT | 2 | 3.20 | 3.80 | 3.30 | 3.43 |
| pelican | + CTT | **7** | **3.50** | **4.50** | **3.60** | **3.87** |
| pelican | Hermes only | 3 | 3.40 | 3.90 | 3.20 | 3.50 |
| pelican | + Superpowers | 0 | 3.00 | 3.40 | 2.70 | 3.03 |

Village fails on all three clauses. Harbour fails on all three, with Hermes-only taking 7 firsts.
Pelican clears the 7-of-10 ranking clause and misses the margin by 0.90 — +0.10 against a required +1.0.

Nine of ten reviewers independently volunteered the same limitation: three sampled stills are not
continuous playback, so loop closure and whole-cycle attachment are unverified for every arm. The one
topic where CTT wins the plurality therefore rests on still-visible craft, not on verified motion.

Comparators are round 534 while the CTT candidate is round 535, so this is candidate selection against
saved artifacts, not nine synchronized runs; it is not causal evidence for either guide edit. Full
method, pairwise judgments and limits in
[`docs/bench-notes/round535-ten-subagent-review.md`](docs/bench-notes/round535-ten-subagent-review.md).

### Historical ninety-response panel — acceptance withdrawn

Historical aggregate of ninety API responses: three subjects, three arms, ten
responses each. There were no recorded transport failures, but two responses
contain zero scores outside the requested 1–5 range. These are not ninety valid
independent subagent reviews. The table is retained for traceability, not final
acceptance. Each API call saw one still, insufficient to judge required motion.

| Subject | Arm | requirements | craft | inspection | mean |
|:---|:---|:---:|:---:|:---:|:---:|
| village | Hermes only | **4.50** | 3.90 | 3.10 | **3.83** |
| village | + Superpowers | 3.70 | 3.80 | 2.90 | 3.47 |
| village | + CTT | 4.40 | 3.90 | 3.10 | 3.80 |
| harbour | Hermes only | **2.10** | 3.90 | 3.10 | **3.03** |
| harbour | + Superpowers | 1.90 | 3.60 | 2.80 | 2.77 |
| harbour | + CTT | **2.10** | 3.60 | 2.90 | 2.87 |
| pelican | Hermes only | 2.10 | 2.90 | 2.30 | 2.43 |
| pelican | + Superpowers | 2.00 | **3.80** | **2.90** | **2.90** |
| pelican | + CTT | **2.40** | 3.30 | 2.50 | 2.73 |

On this unvalidated aggregate, CTT leads requirements on pelican, ties harbour,
and loses village. It leads the three-dimension mean on none.

**Condition 1 was not established.** The previous explanations that the +1.0
threshold was impossible and that matching score distributions proved a broken
reviewer are withdrawn. A required 4.83/5 is below the ceiling; equal coarse
ratings can occur for different work. The published “paired 95%” intervals and
264-ballot sample-size claim were not justified by the design and are also
withdrawn. See the [corrected method note](docs/bench-notes/round534-nine-panel-matrix.md).

The complaint text identifies possible defects, but each observation still needs
checking against the full image and motion evidence. Historical counts below
are not a validated defect ranking. The retained table describes which
respondents named which defect on village:

| Arm | naming a seam/join defect | naming a clipped or overlapping label |
|:---|:---:|:---:|
| Hermes only | 4 of 10 | 1 of 10 |
| + Superpowers | 3 of 10 | **9 of 10** |
| + CTT | 5 of 10 | 4 of 10 |

The historical responses include label-collision complaints for Superpowers and
join complaints for CTT and Hermes-only; the frequency of one named worst flaw
is not an exhaustive defect count or a ranking of overall join quality. CTT's
reviewers described the plaza join that the coordinate test had already
passed — the analysis in
[`docs/bench-notes/painted-over-the-join.md`](docs/bench-notes/painted-over-the-join.md)
explains why: every road stroke is drawn before the plaza group, the plaza has an
opaque fill, so the last 30–60 units of each road is painted out. Geometrically
inside, visually absent.

An earlier version of this section reported 4.10 / 3.90 for the CTT arm from a
ballot file that was later lost. Re-running the same image with the same model and
seed produced 3.90 / 3.10. Those earlier numbers are withdrawn; the table above is
the reproducible measurement.

### No winner is established

The required marked superiority is not established. Do not lower the threshold
to fit these results or call a null result proof of exact equality. The observed
CTT process record includes criteria and reviewer spawns, but process evidence
does not substitute for a better picture. Measured wall time is reported
separately from artwork quality.

The earlier version of this section claimed a 0.8/10 last place for the CTT arm.
That number came from one reviewer on one artifact, and the artifact it graded is
not the one this branch ships.

> **Catalog status.** This is the source distribution for CTT 4.0.0.
> Catalog installation by name is available only after a Hermes maintainer
> reviews and merges the pinned entry. A submission is not approval.

### Round 535 candidates — reviewed and not superior

[Three new CTT SVGs and their original notes](current-showcase/round535-candidates/README.md)
are published byte-for-byte as delivered. All three runs returned 0 and recorded nodes 1–10; the queue
returned 1 because village's repository HEAD moved during execution, and the diff contains documentation
only. Village's final Tier 2 `aim` also remains unscored after a vision 404. Those limits stand.

The ten-subagent review is complete and the result is above: condition 1 not met on any topic. The
candidates are not offered as better work, only as what the workflow produced.
[Status and limits](docs/bench-notes/round535-candidate-status.md).

## Compatibility snapshot

<details>
<summary>For integrators: versions, tools, hooks and host compatibility</summary>

| Field | Value |
|---|---|
| Plugin version | `4.0.0` |
| Bundled skill | `ctt-3tier` (text only, no runtime) |
| `requires_hermes` | `>=0.23.2` — a SemVer floor, not a CalVer date |
| Author / maintainer | `kalice-vi` |
| Tools | none — `provides_tools: []` (markdown guidance only) |
| Hooks | none — `provides_hooks: []` |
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

The ladder a creative task climbs, in order. Each row is a node with its own guide; the run opens one,
does its work, writes one record, and moves to the next:

| # | node | what it exists to do |
|---|------|----------------------|
| 1 | `design-plan` | write the criteria before the artifact exists, from the user's own words |
| 2 | `research-calibration` | learn the subject with the plan out of sight, then hold the plan against it and correct it |
| 3 | `review-input` | an independent reviewer reads the criteria before anything is built |
| 4 | `build-write` | build a skeleton on its own judgement first, then check it against the criteria |
| 5 | `build-verify` | measure the artifact against what the criteria claim, counting rather than glancing |
| 6 | `review-visual` | look at the rendered artifact, at its real size |
| 7 | `review-output` | an independent reviewer grades every criterion; loop until every Tier 1 is done |
| 8 | `delivery-emit` | hand over the result with the checks behind it |
| 9 | `level-up` | find what the criteria missed and why it slipped through |
| 10 | `workflow-audit` | write down the friction, contradictions and blockers the run met |

Two properties of this ladder matter more than its length.

**A blocked row does not stop it.** When a row cannot be completed — the tool is down, the service is
rate-limited, the material never arrived — the row is recorded with an honest `gap:` and the walk
continues. Measured in round 534: two of three runs stopped at the row that needs a picture looked at,
because the vision service was rate-limited, and neither reached the output review, the delivery or the
audit behind it — rows that need no picture at all. A run that stops at the blocked row converts one
unavailable tool into six unrun rows.

**A row that was not really done is unticked.** Progress lives in one place: the `- [x] <n> <name>` line
that opens each record. An unticked row is a true statement about the run. A ticked row with
`gap: not verified` under it is a false one, and the delivery says so in its first line instead.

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
    W --> C{Row completed?}
    C -- yes --> N[next: observed post-page source ID]
    C -- no, tool or service unavailable --> G[record the row with an honest gap]
    G --> N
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

See `md-catalog/nodes/required/workflow-audit/guide.md` for where a run records what it learned, and
`md-catalog/nodes/optional/level-up/guide.md` for how a missed criterion becomes a workflow fix.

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
  the active task. Genuinely separate work is a separate ask — the catalog is
  read as guidance and holds no task state to reset. Unknown notification
  text does not authenticate an exemption. A callable accessor returning `None`
  means no tagged machinery origin, not authenticated human input.

## Setup

For AI agents: [installation and operation README](docs/agent-installation.md).

### Before the first task — reviewer capability

CTT reviews finished work with an independent reviewer subagent instead of trusting the builder's own notes. Check this **before** you install and run tasks, and warn the user if it is not available:

- the host session can start a subagent (delegation tool present);
- the reviewer model can see artifacts (vision for stills, running the page/player for interactive work);
- the reviewer can reach the artifact path you hand it.

If one of these is missing, tell the user up front and choose a stated fallback (measured self-review labelled as such). Probe, options and wording: [agent-installation §1a](docs/agent-installation.md#1a-reviewer-capability--check-before-the-first-task).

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
- **No established superiority.** The historical panel had two out-of-range
  responses and insufficient motion evidence. It does not establish that CTT
  meets the markedly-better goal. Matching coarse ratings do not prove the
  reviewer is broken, and the published inferential statistics are withdrawn.
  Workflow records and artifact quality remain separate acceptance questions.
- **The ladder completes inconsistently, and one round is not a trend.** Round 534 walked all ten rows
  on one of three subjects; round 535 walked all ten on all three, which looked like the blocked-row
  rule working; round 536 went back to ten of ten on village and six of ten on the other two, with no
  timeout, no exhausted budget and no `gap:` recorded for the rows it skipped. So the rule helps a run
  record a row it cannot do, and it does not make a run finish its ladder. What determines the second
  thing is not established here, and this repository does not claim it knows. And "ten rows ticked" is
  process coverage, not artwork quality — round 535 completed every row and still lost its head-to-head,
  round 536 completed every row on village only and drew the densest map of the three rounds.

## Repository hygiene

The repository is public-source only. It contains no private goals, cached
task data, session IDs, user paths, logs, evaluation reports or generated
metadata. `scripts/privacy_scan.py` rejects credential patterns and forbidden
file names; `scripts/package_source.py` builds a deterministic source-only ZIP
from an explicit allowlist. Local `learned-*` materials are never packaged.
Third-party design attributions are preserved in `THIRD_PARTY_NOTICES.md`.

## License

MIT — see `LICENSE`. Third-party notices are in `THIRD_PARTY_NOTICES.md`.

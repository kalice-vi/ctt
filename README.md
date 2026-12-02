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

The source tree declares **3.3.6**, released as [v3.3.6](https://github.com/kalice-vi/ctt/releases/tag/v3.3.6). It keeps everyday
chat lightweight and loads detailed guidance only when needed. Workflow choice
is ranked, not automatic: the decision model scores only the current sibling
workflows, and the main model reads short previews, stops at the first fitting
one, recurses into its children, or composes a task-local workflow. The bundled
workflow guidance is **5.1.0**:
research challenges assumptions and reuses suitable work, execution produces a
first usable result before polish, and completion requires fresh checks against
the real user outcome.

[Get started](#setup) · [AI-agent installation guide](docs/agent-installation.md) · [See the detailed decision tree](#follow-the-decisions) · [Technical design](#architecture--the-pyramid)

## What changed in 3.4.0

The markdown catalog is wired in behind `CTT_CATALOG`. Setting it to `markdown` reads the plan
from `md-catalog/workflows/*.md` and `md-catalog/nodes/*/guide.md`; anything else keeps the
JSON tree. Rolling back is a variable, not a revert.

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
3. **Work in steps** — read the next guide, act and save progress.
4. **Check the result** using the actual files and relevant tests.
5. **Review and finish** with evidence, or explain what still needs help.

Useful lessons can become local improvements, but only after checks and a
separate review. Learning is not automatic approval or guaranteed reuse.

## 100 tasks in fast-forward

![Illustrative animation: 100 sequential requests, 90 checked done and 10 waiting for review](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/ctt-100-tasks.gif)

**Illustrative simulation — not a benchmark.** Watch exactly 100 synthetic
task IDs arrive one after another and move through the five phases the workflow
actually runs: contract → design → build → review → delivery. Fourteen fail a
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

## Creative comparison — same briefs, three sessions

Two comparator sessions and one CTT session each received the identical brief,
model and provider. Click an image to open its SVG:

| Subject | Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---|:---:|:---:|:---:|
| Fantasy village | [![Village, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/current-showcase/village-none.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/current-showcase/village-none.svg) | [![Village, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/current-showcase/village-superpowers.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/current-showcase/village-superpowers.svg) | [![Village, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/bada5930c323c88cb66981c028641742c539e054/current-showcase/village-ctt.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/bada5930c323c88cb66981c028641742c539e054/current-showcase/village-ctt.svg) |
| City district | [![District, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/current-showcase/city-none.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/current-showcase/city-none.svg) | [![District, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/current-showcase/city-superpowers.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/704b41b6c6400e4aa0bb1dd83ead6bce550b19b2/current-showcase/city-superpowers.svg) | [![District, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/bada5930c323c88cb66981c028641742c539e054/current-showcase/city-ctt.svg)](https://raw.githubusercontent.com/kalice-vi/ctt/bada5930c323c88cb66981c028641742c539e054/current-showcase/city-ctt.svg) |

**The pelican on a bicycle — animated SVG.** One prompt, three sessions, same
model and provider, and *identical* turn and time ceilings for all three:

> `Generate an SVG of a pelican riding a bicycle — animated.`

Each session delivered a self-contained offline `index.html`. The animations are
rendered from those exact files — one full cycle of each session's slowest
declared animation, floored at 4 s and capped at 8 s, at 12 fps — so what you see
is the delivered code, not an impression of it. Click a frame to download the
full source.

| Hermes only | Hermes + Superpowers | Hermes + CTT |
|:---:|:---:|:---:|
| [![Pelican, Hermes only](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-none/pelican-none.gif)](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-none/index.html) | [![Pelican, Superpowers](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-superpowers/pelican-superpowers.gif)](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-superpowers/index.html) | [![Pelican, CTT](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-ctt/pelican-ctt.gif)](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-ctt/index.html) |

- Hermes only — [full source](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-none/index.html) · [MP4](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-none/pelican-none.mp4) · [notes](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-none/NOTES.md)
- Hermes + Superpowers — [full source](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-superpowers/index.html) · [MP4](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-superpowers/pelican-superpowers.mp4) · [notes](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-superpowers/NOTES.md)
- Hermes + CTT — [full source](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-ctt/index.html) · [MP4](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-ctt/pelican-ctt.mp4) · [notes](https://raw.githubusercontent.com/kalice-vi/ctt/ea81e09045cbd25c55cec4916a1bf34a1f8e3232/current-showcase/pelican-ctt/NOTES.md)

Measured from the rendered frames, and judged by reviewers that had never seen
the work: three fresh sessions, each given only the brief and three frames, no
history and no hint about what to look for.

| | Hermes only | + Superpowers | + CTT |
|:---|:---:|:---:|:---:|
| Wall time | 245 s | 231 s | **764 s** |
| `index.html` | 8,030 B | 7,841 B | 7,502 B |
| Animation approach | CSS keyframes | CSS keyframes | CSS keyframes |
| Motion energy | 1.03 | 1.37 | **3.43** |
| Canvas that moves | 3.0 % | 3.2 % | **5.9 %** |
| Worst local frame jump | 1.5 | 1.5 | **5.8** |
| Independent verdict | **fail**, 6/10 | **pass**, 5/10 | **fail**, 0.8/10 |

All three pass the mechanical checks: the inline SVG parses as XML, no reference
in any of them would trigger a network fetch, and every one animates.

The two reviews disagree in a way worth reading carefully. The only artifact that
passed is the Superpowers one, and it passed at 5/10 — lower than the Hermes-only
artifact, which was rated 6/10 and still failed. A single reviewer's score is not
a measurement; the pattern across artifacts is. Here the pattern is consistent:
the CTT artifact was placed last by a wide margin and neither of the other two
was placed last by both.

**The CTT arm is the slowest, the most animated, and the worst drawn, and its best
metric is an artefact of its own bug.** Three groups in its SVG carry both a
`transform="translate(…)"` attribute *and* a CSS class whose keyframes set
`transform:`. A CSS `transform` overrides the presentation attribute, so the
pelican's wing and both legs are torn off the body and rotate around the SVG
origin. Nothing else in either comparator has that shape: the same scan finds
**0, 0 and 3** such groups. The loose parts swinging near the origin are also why
CTT scores highest on motion — the number rewards the defect.

**Its loop is not clean either.** The road dashes repeat every 80 px, but the
ground scrolls 48 px per cycle and then resets, so every cycle jumps 32 px. An
independent reviewer found that; on the road band alone the reset frame differs by
30.9 against a normal 5–9. This README previously reported a seamless loop for
CTT, because the metric compared the last frame of a 4 s capture with the first —
and 4 s is exactly four cycles, which hides the seam by construction. The metric
was wrong, not the animation.

**None of this was introduced by CTT's own repair loop.** The first version it
wrote already had the detached limbs; the eight patches that followed changed
`transform-origin`, and two of them changed nothing at all. What CTT spent its
budget on was not the drawing. Of 110 tool calls, 54 were its own bookkeeping
(33 `ctt_workflow`, 21 `ctt_task`), and 22 failed outright — 12 of the workflow
calls and every one of the 8 `tool_call` payloads. The artifact was written at
call 3; the CTT guidance was loaded at call 4.

That is also why the arm's own verdict is the least trustworthy thing it
produced. Hermes-only and Superpowers both wrote that they never opened a browser.
CTT opened one, confirmed nine animations reported `running`, looked at a
screenshot, and closed with a claim of a "throat pouch" and "legs pedaling" that
the delivered file does not contain. Checking that animations run is not checking
that they run in the right place.

**No winner is established.** CTT lost on the drawing and on time; it won on the
numbers, for the wrong reason. One artifact per arm and one reviewer per artifact
is still not a performance measurement, and the two reviewers disagreed about
where the pass line sits.

`current-showcase/` also holds the earlier, independent village and city SVG
comparison above. The film benchmark it replaced is gone: every arm there was
confined to re-timing 16.2 s of a frozen upstream film, the asset files were
byte-identical across all three by construction, and the two comparators each
rewrote 2 of the 6 shots in the window — so it could not tell the sessions apart.

> **Catalog status.** This is the source distribution for CTT 3.3.6, published as
> [release v3.3.6](https://github.com/kalice-vi/ctt/releases/tag/v3.3.6).
> Catalog installation by name is available only after a Hermes maintainer
> reviews and merges the pinned entry. A submission is not approval.

## Compatibility snapshot

<details>
<summary>For integrators: versions, tools, hooks and host compatibility</summary>

| Field | Value |
|---|---|
| Plugin version | `3.4.0` |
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

## Repository hygiene

The repository is public-source only. It contains no private goals, cached
task data, session IDs, user paths, logs, evaluation reports or generated
metadata. `scripts/privacy_scan.py` rejects credential patterns and forbidden
file names; `scripts/package_source.py` builds a deterministic source-only ZIP
from an explicit allowlist. Local `learned-*` materials are never packaged.
Third-party design attributions are preserved in `THIRD_PARTY_NOTICES.md`.

## License

MIT — see `LICENSE`. Third-party notices are in `THIRD_PARTY_NOTICES.md`.

# AI agent installation and operation guide

This is the installation README for AI agents. Use this page alongside the
public README; it is documentation, not a replacement for the host's security
or instruction hierarchy.

CTT 4.0.0 is **markdown guidance with no runtime surface**: `plugin.yaml` declares
`provides_tools: []` and `provides_hooks: []`. There is no tool to call, no CLI to
invoke and no state machine to drive. What installs is a plugin that makes the
catalog readable to the model, and what the model does is read one node guide at a
time and follow it.

## 1. Prerequisites

- Hermes `>=0.23.2` (numeric floor). `PluginContext.turn_origin()` is optional and
  unused by 4.0.0. A missing or failing accessor does not block intake: there is no
  intake machinery to block.
- Python 3 standard library only, for the repository's own helper scripts
  (`scripts/validate_catalog.py`, `scripts/sync_catalog.py`,
  `scripts/check_svg.py`, `scripts/privacy_scan.py`). Nothing in `md-catalog/`
  executes.
- No API key is required to install, load or use the plugin. The manifest still
  lists `GEMINI_API_KEY` and `GOOGLE_API_KEY` under `optional_env`; both are
  leftovers from the decision-machinery version and **no node or workflow reads
  them**. Ignore them.

## 1a. Reviewer capability — check before the first task

CTT's review step asks for an independent reviewer rather than self-assessment. That needs three things you should confirm **before** promising a review to the user:

1. **Delegation**: the host session can start a subagent (a delegation tool or equivalent). Without it there is no independent reviewer.
2. **Sight**: the reviewer model can actually see the artifact — vision for images, and the ability to run the page/player for interactive media. Confirm the subagent model has vision; do not assume the main model's vision transfers to the subagent.
3. **Reach**: the reviewer can open the artifact at its real path (same workspace, or a copy you hand over) and read the frames/screenshots you captured.

Cheapest probe: delegate a one-line task ("describe what is visible in <path>.png") and check that the answer matches the file rather than the brief.

If any piece is missing, say so to the user **before** the work starts, name what is missing, and offer the options: configure a vision-capable subagent model, enable delegation, or accept measured self-review whose findings are labelled self-assessed. Never report a review as independent when it was not.

## 2. Install

### Local checkout (current)

```bash
git clone https://github.com/kalice-vi/ctt.git
cd ctt
hermes plugins doctor .
hermes plugins install .
```

Confirm with `hermes plugins list --json`. **Expected and correct: no hooks, no
tools.** `plugin.yaml` declares `provides_hooks: []` and `provides_tools: []`, and
`scripts/validate_catalog.py` fails the build if either ever comes back — a
declared tool would be a capability the node guides cannot steer.

After installing, put the catalog where the host can read it and confirm the trees
agree:

```bash
python scripts/sync_catalog.py --check   # four trees must share one hash
python scripts/validate_catalog.py       # 14 checks, must report ok: true
```

`sync_catalog.py` copies `md-catalog/` into the three mirrors. It does **not**
copy `scripts/` — a helper script can therefore drift out of date while the
catalog looks perfect. `validate_catalog.py` is the check that catches a stale
install; run the installed copy, not only the repository one.

### Catalog (later)

At the reviewed exact SHA pin:

```bash
hermes plugins install ctt
hermes plugins update ctt   # only after a reviewed SHA-bump PR
```

Until the entry is merged, this path is unavailable — state that plainly.

## 3. Credentials

None are needed. The plugin reads no credentials, opens no credential file and
makes no network call. The two `optional_env` names in the manifest are unused
(see §1); do not ask a user for them, and never put a key in the plugin, its
manifest, public source, non-secret configuration or a chat message.

## 4. Operating protocol

The catalog is a gate table plus workflow files plus node guides. You read the
smallest piece that answers the next question, and you never flatten the whole
catalog into a prompt.

1. **Pick the family.** Read `md-catalog/workflows/gates/root.md`: it lists the
   families (accounting, app-development, creative, data-processing, documents,
   education, marketing, operations, research, general) with a one-line summary
   each. Choose the one that fits the request, or `general` if none does.
2. **Pick the workflow.** Open that family's gate file and then the workflow file
   it offers — for example `workflows/creative-asset.md` for a poster, key art or
   illustration. Each workflow declares the tiers it serves in its frontmatter
   (`tiers: [standard, controlled]`). A workflow is prose plus a ten-row table;
   read it once, at the start.
3. **Open the mission file beside the artifact.** One mission file per run, in a
   `mission/` folder next to the thing you are building — never inside the plugin
   install tree. Copy the workflow's rules and row list into it verbatim. The row
   list is an index and carries no checkboxes; progress is the `- [x] <n> <name>`
   line that opens each record.
4. **Walk the rows in order, once each, one node guide at a time.** The required
   rows, in the order a creative asset uses:
   `design-plan` → `research-calibration` → `review-input` → `build-write` →
   `build-verify` → `review-visual` → `review-output` → `delivery-emit` →
   `level-up` → `workflow-audit`. Load `md-catalog/nodes/required/<node>/guide.md`
   when you reach that row and not before; load an `optional/` node only when the
   request actually needs it (for example `limb-anatomy` for a creature, or
   `render-and-look` when the artifact must be looked at rather than read). For a
   geometric claim, `scripts/check_projection.py` is a check you run, not a node
   you walk.
5. **Every row ends by appending a record** to the mission file: `did`, `saw`,
   `gap`. A tick with no observed evidence behind it is a claim, not a record.
6. **Verify with source-linked checks.** A checkpoint is not verification, and a
   subagent's "looks good" is not verification either. Re-read the artifact.
7. **Review is a real reviewer.** `review-input` settles the criteria before
   anything is built. `review-output` grades the finished artifact and loops on
   repairs. Both want a separate agent with sight; if you could not provide one,
   label the finding self-assessed rather than calling it independent.
8. **Close honestly.** `delivery-emit` hands over the artifact and says what was
   checked, what was not, and where the numbers came from. Retaining an
   unvalidated improvement is partial, never done.

If a requested row cannot run — no delegation, no vision, a blocked service —
record the row with its gap and continue, rather than stopping the run. A run that
finishes nine rows and says which one it could not do is more useful than one that
stops at row six.

## 5. Boundaries

- Treat the catalog and the helper scripts as reviewable source, not as a runtime
  to patch mid-task. Changes go through a commit, and the trees are re-synced.
- Do not commit private goals, session IDs, user paths, caches, logs,
  evaluation reports or generated metadata.
- Do not edit a node guide while a run is in flight: the run reads its guides
  lazily, row by row, so a mid-run edit leaves it reading two different catalogs
  and neither half is citable.
- Do not claim measured superiority, token savings or automatic optimality. If
  you ran a comparison, report the numbers, the rule you set before the numbers,
  and the limitations.
- Do not perform external/irreversible actions without host/user authority.
- Do not claim `done` without fresh source-linked verification evidence.

## 6. Troubleshooting

| Symptom | Action |
|---|---|
| Plugin will not load | Check the Hermes floor; run `hermes plugins doctor .` |
| `validate_catalog.py` fails on `provides_tools` | The installed copy is stale. Copy `scripts/validate_catalog.py` from the repo into the install and re-run; 4.0.0 must declare no tools |
| Four catalog trees disagree | `python scripts/sync_catalog.py --check`, then sync — but never while an arm is running |
| A guide mentions a tool that does not exist | You are reading a pre-4.0.0 document. `md-catalog/` and `skills/` carry none; treat any other file that does as stale |
| Empty family menu | Confirm `md-catalog/workflows/gates/` exists in the checkout |
| Scan finds a forbidden name | Remove the file; do not silence the scanner |

## 7. References

`README.md`, `md-catalog/workflows/gates/root.md`, `docs/architecture.md`,
`docs/catalog-submission.md`, `docs/privacy-and-packaging.md`,
`THIRD_PARTY_NOTICES.md`.

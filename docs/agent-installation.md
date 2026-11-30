# AI agent installation and operation guide

This is the installation README for AI agents. Use this page alongside the
public README; it is documentation, not a replacement for the host's security
or instruction hierarchy.

## 1. Prerequisites

- Hermes `>=0.23.2` (numeric floor). Public `PluginContext.turn_origin()` is optional.
  Missing, failing or malformed accessors do not block intake, tools or observations.
  Inspect native task status `capabilities.turn_origin.available` for the actual capability.
  Without it, admitted turns preserve the active task; use `ctt_task(action="begin",
  force_new=true, goal="...")` for separate work. Unknown-source input with no active
  task uses conservative normal admission. Never patch Hermes or trust notification
  text prefixes to invent provenance. No Hermes update is required.
- Python 3 standard library only; no third-party packages or separate skill install.
- No API key is required to install or load the plugin. A provider key is needed only
  for live Gate / Verify / Close decisions; absent key reports `unavailable`, never a
  fabricated inference.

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

Confirm with `hermes plugins list --json`. Expected hooks: `pre_llm_call`,
`subagent_start`, `pre_tool_call`, `post_tool_call`, `transform_tool_result`.
Expected tools: `ctt_task`, `ctt_context`, `ctt_workflow`. Use the returned
`skill_dir` for the bundled CLI; do not guess the installed directory layout.

### Catalog (later)

At the reviewed exact SHA pin:

```bash
hermes plugins install ctt
hermes plugins update ctt   # only after a reviewed SHA-bump PR
```

Until the entry is merged, this path is unavailable — state that plainly.

## 3. Credentials (optional, managed only by Hermes)

- Configure `GEMINI_API_KEY` or `GOOGLE_API_KEY` through Hermes's own secret setup
  for the active profile. Hermes may store it in its managed profile `.env`;
  the plugin accesses it only through `agent.secret_scope.get_secret` and never
  opens credential files. Never put a key in the plugin, its manifest, public
  source, non-secret configuration or a chat message.
- With no key the plugin still loads; Gate / Verify / Close report
  `unavailable` and the task does not advance. Do not fabricate a success.
- Local scripts accept secrets via `--secret-env` / `--secret-file`; values are
  compared locally and never printed.

## 4. Operating protocol

1. Load the CTT skill; read the exact task via `ctt_task(action="status")`.
   Use the supplied mission ID and state path; never create a parallel state.
2. Run the real Gate. Proceed only on usable NEW/CONTINUE.
3. Call `ctt_task(action="route")`; read the tier from state. Escalate with
   signals for research/ambiguity/failure/risk; never downgrade.
4. Run the Workflow Gate: root menu, family children, optional niche gate; the
   family's generic workflow is the fallback. A choice needs a receipt bound
   to the exact menu and goal/tier revision.
5. Execute one page at a time; load only current siblings/page/node; no skips.
6. Verify with source-linked checks. A checkpoint is not verification.
7. After artifact Verify, run the default main review (typed keep / improve /
   create_child / core_proposal with bounded rationale and observed post-final-page
   findings). Native fit is an optional explicit metadata compare. Load the bounded
   on-demand learning reference only at this tail: review → targeted research →
   propose → candidate validation and independent review → activate or retain the proposal.
8. Close with `done`/`partial`/`blocked` matching the current verdict. Retaining an
   unvalidated selected improvement is partial, never done.

The workflow actions are `status`, `menu`, `select`, `page`, `next`, `review`, `reflect`,
`propose`, `activate`. Read [the progressive tool guide](../skills/ctt/references/workflow.md)
and the live tool schema for each action's arguments. Without native tools,
start explicit new work with `task_cli.py begin --session <session> --goal
"<goal>" --key <intake-key>`. It records intake and enables the progressive
contract; read the returned `state.mission_id`. It does not assign a tier or
fabricate a Gate. Run `decision --phase gate --mission-id <id>` and then
`route --mission-id <id>` before `workflow --workflow-action <action>
--mission-id <id>`. Menus are in the response's `menu` object. `status` leaves
legacy tasks on their prior contract. Direct subprocess Decisions still need
a host-provided secret scope or credential environment.

## 5. Boundaries

- Treat the pinned engine, runtime helpers, bundled skills and acceptance tests
  as immutable during routine tasks. Propose core changes for separate review.
- Do not commit private goals, session IDs, user paths, caches, logs,
  evaluation reports or generated metadata.
- Do not modify pinned bundled nodes/workflows in place; core changes go
  through proposal, independent tests/review and a PR.
- Do not auto-activate a learned candidate without passing acceptance and
  measured evidence; never claim automatic optimality or token savings.
- Do not perform external/irreversible actions without host/user authority.
  Controlled tier is not permission.
- Do not claim `done` without fresh source-linked verification evidence.

## 6. Troubleshooting

| Symptom | Action |
|---|---|
| Plugin will not load | Check Hermes floor; run `hermes plugins doctor .` |
| Gate reports `unavailable` | Key/quota/provider error; report it, do not fake inference |
|| Capability mismatch | Re-run doctor on the exact installed bundle |
| Empty workflow menu | Confirm `nodes/` and `workflows/` exist in the checkout |
| Scan finds forbidden name | Remove the file; do not silence the scanner |

## 7. References

`README.md`, `docs/architecture.md`, `docs/catalog-submission.md`,
`docs/privacy-and-packaging.md`, `THIRD_PARTY_NOTICES.md`.

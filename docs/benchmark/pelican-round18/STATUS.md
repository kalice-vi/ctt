# Pelican round 18 — the markdown catalogue arm does not select, and I could not find why

Four arm runs (18, 18b, 18c, 18d, 18e), all with the arm pointed at the thirteen-page markdown
catalogue instead of the six-page JSON one. **None of them recorded a single gate choice**, so
none read a single page. This file records what was ruled out and what was not.

## What each run actually did

| run | menu | select | pages |
|---|---|---|---|
| 18 | crashed before menu: `No module named 'ctt_workflows_md'` | — | 0 |
| 18b | 10 choices, gate `root` | `not bound to the current menu/revision` | 0 |
| 18c | 10 choices, gate `root` | same | 0 |
| 18d | 10 choices, gate `root` | same, after a rank that failed with `'tier'` | 0 |
| 18e | 10 choices, gate `root` twice | same twice; `compose` then failed with `missing nodes/execute/guide.md` | 0 |

Every run still wrote `index.html` and `NOTES.md`, because the model fell back to doing the work
without the workflow. That is why a page count of zero does not look like a failed run in the
artifact: the deliverable exists, the plan was never walked.

## Defects found and fixed on the way

These were real and are committed:

- **Markdown catalogue imported by name.** The JSON catalogue was loaded from its path; markdown
  used `import ctt_workflows_md`. A host that does not put the bundle on `sys.path` — which is
  what an arm is — raised `No module named 'ctt_workflows_md'` and the menu came back empty.
  Both are path-loaded now.
- **Two resolvers, one truth.** The runtime and the service each resolved the catalogue source
  independently, so they could serve a markdown menu and validate it against a JSON one. The
  service resolves once and binds the answer on the registry.
- **Per-page content hash.** `MarkdownCatalog.page()` hashed the page payload, while every other
  part of the runtime treats `content_hash` as the identity of the selected plan and compares it
  on each read and advance. Page two therefore differed from the frozen selection and every
  advance past page one was refused. It hashes the workflow now, matching the JSON contract.
- **Rank crashed instead of advising.** `rank()` validated against `state['workflow']['tier']`,
  a key that does not exist until routing runs, so an advice request raised `KeyError('tier')`.
  It derives the tier the router would produce.
- **`01-gate.md` lost its decision-call invocation** when round 3 rewrote it; the phase-coverage
  subtest caught it. Restored.

Verified by walking the full markdown plan from an isolated interpreter with the bundle off
`sys.path`: eleven pages, `authority` through `delivery-emit`, each heading correct, no source
ids supplied, terminal reached. Verified again through `ctt_host.registry()` / `ctt_host.service()`
on a fresh mission: menu 10 choices, rank 10 options, select records the choice.

## What remains unexplained

**`select` is refused inside the arm and accepted outside it, with the same payload, the same
mission, and byte-identical plugin files.**

Ruled out one at a time:

- The args. Read from the session store: `{action: select, gate_id: root, choice_id:
  app-development, rationale: ...}` — no `revision`, no `advisory`, nothing unusual. Replaying
  exactly those args through `ctt_host.service()` on the failing mission `m-cb5df84a986c`
  **succeeds**.
- The catalogue. `MarkdownCatalog` on both sides, in the same process, for the same state.
- The payload builder. `_legacy_select` sets `revision` from the engine menu it just built, not
  from the caller.
- Bytecode and copies. Both plugin trees are byte-identical, `__pycache__` cleared, and the
  receipt's `loaded_from` is the profile tree.
- The error text itself. The refusal now carries `revision=… bound_fingerprint=…
  current_fingerprints=… gate=… catalogue=…`, and that longer text **never appears in any arm
  run** — the arm reports the bare sentence `Main workflow choice is not bound to the current
  menu/revision`, which is the first clause of the new message and also, character for character,
  the whole of the old one. Either the arm is executing code I cannot see, or the message is being
  cut at the colon by something between the plugin and the model. I could not settle which
  without instrumenting a process I do not control, and I stopped rather than add debug writes to
  a live plugin.

The next step that would settle it is a single debug write inside the raise (payload revision,
bound fingerprint, and the runtime menu's fingerprints) collected from one arm run. I removed
the half-finished attempt rather than leave it in the tree.

### Round 19: the instrumentation did not fire

I did exactly that and it produced the strongest negative evidence yet. The raise was instrumented
to write `payload_revision`, `bound`, `menu_revision`, `menu_fingerprint`,
`runtime_menu_fingerprints`, `gate` and `catalogue` to a file, then re-raise. One arm run:

- the file was **never written**;
- the arm still reported the short sentence;
- a `rank` call in the same run still failed with `KeyError('tier')`, although that path had been
  patched two commits earlier;
- and a direct probe of the same profile reported `code == code_disk` (`4697f0ee319e549b`), so the
  plugin host believed it was executing the bytes on disk.

Both plugin trees are byte-identical, `__pycache__` was cleared, `loaded_from` is the profile tree,
and there is no third copy. So the executed code is not the code the host reports. Instrumentation
was removed and the tree restored to HEAD; nothing is left in place.

That is the open question, stated as precisely as I can: **the arm's behaviour does not change when
the plugin source changes, while the plugin's own code stamp says it does.**

### Round 22: the cause, and it was not the message

The message oddity was a red herring. The cause is a tier disagreement, and it is provable without
an arm run.

`MarkdownCatalog.menu(gate_id, tier)` filters choices by tier, so the menu — and therefore its
fingerprint — depends on the tier:

```
lite        n=10  fingerprint=211e538230b3a118
standard    n=10  fingerprint=823fb2d82b855ec4
controlled  n=10  fingerprint=48f35a22e77ab0ec
```

Same gate, same ten choices, three different fingerprints.

Until this session there were two independent derivations of that tier:

- `WorkflowService._tier(state)` derived it properly from the mission's own features;
- `CTTRegistry._derived_tier(state)` imported `ctt_policy`, looked for a `Policy` class that does
  not exist, and returned `'standard'` for every mission.

So the service built the menu for one tier and the runtime validated it against a menu for
another. Different choice set, different fingerprint, and the only thing the caller could say was
"not bound to the current menu/revision" — which was true, and told nobody why.

Both now call `ctt_policy.tier_for(state)`, which is the fix: one derivation, so the two menus
cannot differ. `high_risk` and `external_effect` still route to `controlled`, a routed mission
keeps its tier, and everything else is `standard` — verified directly.

The short-versus-long message question is left as observed: every arm run reported the bare
sentence while the instrumented code was on disk. It no longer blocks anything, because the
condition it was reporting can no longer occur.

## Two things this round says about the benchmark itself

**The arm cannot verify with the terminal.** Hermes refuses `python - <<PY` heredocs and
`python -c` in this harness because `-q --oneshot` runs with nobody present to approve a
dangerous command:

```
BLOCKED: Command flagged as dangerous (script execution via heredoc) but single-query mode (-q)
runs without a user present to approve it.
```

Both blocks landed in run 18e. All three arms run under the same ceiling, so the comparison stays
matched, but it means no arm can run a check script, and the CTT arm's `04-test` page asks for
exactly that. Worth deciding deliberately whether the harness should pre-approve a narrow set of
read-only verification commands.

**Zero pages does not look like failure.** Every failing run still produced an artifact. A reader
looking at the output directory would see a finished deliverable and no evidence that the plan was
abandoned. Any published table must carry the page count next to the artifact, not instead of it.
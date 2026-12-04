# CTT — code map and the case for splitting it

Measured, not remembered: `ast` over every `.py` in the bundle, import edges resolved from
`import` / `ImportFrom` / `load_hot('…')` / `_load_catalog(…, 'x.py')`, and every defined name
grepped across the bundle plus the test tree.

## What is actually there

| module | lines | KB | classes | functions | methods |
|---|---:|---:|---:|---:|---:|
| `ctt_runtime.py` | 2330 | 129.1 | 2 | 22 | 42 |
| `ctt_workflows.py` (JSON catalogue) | 1549 | 80.0 | 1 | 5 | 49 |
| `ctt_workflow_service.py` | 1519 | 83.5 | 1 | 17 | 39 |
| `ctt_host.py` | 519 | 38.7 | 0 | 21 | 0 |
| `ctt_workflows_md.py` | 422 | 19.1 | 1 | 3 | 24 |
| `ctt_context.py` | 672 | 29.4 | 5 | 7 | 24 |
| `ctt_intent_frames.py` | 632 | 34.3 | 4 | 20 | 0 |
| `ctt_policy.py` | 177 | 12.1 | 0 | 13 | 0 |
| `ctt_retrieval.py` | 23 | 1.4 | 0 | 1 | 0 |
| `skills/ctt/decisions/decision_call.py` | 1141 | 58.2 | 2 | 38 | 1 |
| **runtime total** | **8984** | | | | |
| `tests/` | 14000 | | | | 131 files |

Nothing is dead by name: across all seven core modules, exactly **3** defined names are never
referenced anywhere (`_gate_path`, `alignment_version`, `relevance_version`). So the bundle is not
carrying junk — it is carrying **the same thing more than once**.

## Dependency graph

```
                       ┌──────────────┐
                       │  ctt_host.py │  519   the shim: load, root(), registry(), service()
                       └──────┬───────┘
        ┌─────────────┬───────┼───────────┬──────────────┐
        v             v       v           v              v
 ctt_context   ctt_retrieval  ctt_policy  ctt_runtime  ctt_workflow_service
     672            23           177        2330             1519
                                              │                │
                                    ┌─────────┴────────┐       │
                                    v                  v       v
                            ctt_workflows.py   ctt_workflows_md.py   ctt_intent_frames.py
                               1549 (JSON)         422 (markdown)          632
```

Two modules import the catalogue (`ctt_runtime`, `ctt_workflow_service`). Both import **both**
catalogues, and each resolves which one to use on its own — that is the seam that produced a
markdown menu validated against a JSON fingerprint.

## The real finding: the JSON catalogue is two things glued together

The two catalogues share a 17-method interface — the whole public catalogue contract:

```
menu choose preview page node fit_options choice_options propose reflect
materialize task_plan task_page task_node _revision _path source_privacy_reasons __init__
```

But the JSON catalogue carries **32 more methods**, and they are not catalogue work:

| group | methods | what it really is |
|---|---|---|
| frozen assets | `_frozen_files _verify_frozen _bytes _resource_key _node_digest _source_files` | content-addressed asset freezing |
| activation | `activate _activation_lock _lock_path _activation_reasons _check_candidate _check_gate_graph _check_page_graph _reachable` | candidate lifecycle and graph checks |
| learning | `_learned_choices _learned_node_files _reused_node_drift _node_texts _discard _prepare_refusal` | reuse of previously learned nodes |
| parsing | `_read_json _read_text _load _normalise_new_node _workflow_hash _choices _eligible _preview_source` | format-specific reading |

`MarkdownCatalog` implements the 17 and none of the 32. So switching the source of truth to
markdown did not swap a backend — it **silently removed freezing, activation and learned-node
reuse** while the rest of the runtime kept calling `prepare`, `activate` and `_verify_frozen` on
whatever catalogue it happened to hold. That is not a bug in one function; it is one file doing
three jobs, and a second file implementing only the first.

This also explains the failure signature I could not reproduce outside the arm: the *same* call
succeeds when both sides hold markdown and fails when one side holds JSON, because the two
catalogues produce different menus, different fingerprints and different page sets, and nothing in
the code forces them to agree.

## Second duplication: tier derivation exists three times

| place | code |
|---|---|
| `ctt_runtime.py:1865` | `policy.select_tier(features)['tier']` |
| `ctt_workflow_service.py:337` | `policy.select_tier(features)['tier']` |
| `ctt_runtime._derived_tier` | third copy, added to make selection validate against the service |

Three copies of "what tier is this mission" is why an unrouted mission could raise `KeyError('tier')`
from one copy while another returned `'standard'`.

## Classification

| keep as is | split | merge | retire |
|---|---|---|---|
| `ctt_policy.py` (177) | `ctt_runtime.py` | the 3 tier derivations → 1 | `ctt_workflows.py`'s catalogue half, once markdown is the only reader |
| `ctt_retrieval.py` (23) | `ctt_workflow_service.py` | both catalogue menus → 1 interface | |
| `ctt_host.py` (519, already a thin shim) | `ctt_workflows.py` | | |

## Target layout

```
ctt_host.py            shim only: root(), load, registry(), service()          ~300
catalog/
  base.py              the 17-method contract, documented once                  ~120
  md.py                markdown backend (current ctt_workflows_md.py)           ~420
  json.py              JSON backend, compatibility only                          ~600
assets.py              freezing, digests, resource keys, verify_frozen          ~350
activate.py            candidate lifecycle, graph checks, locks                  ~300
learn.py               learned-node reuse, drift, discard                        ~250
state.py               Registry, events, checkpoint                              ~600
validate.py            pyramid validation, bindings, fingerprints                ~450
service/
  menu.py              menu, rank, inspect, select                               ~350
  page.py              page, next, advance, delivery                              ~350
  review.py            review, reflect, close                                    ~250
policy.py              one tier derivation                                      177
```

Every file under ~600 lines, one responsibility each, and the catalogue contract stated in one
place so a backend cannot silently implement half of it.

## Order of work, cheapest risk first

1. **One tier derivation.** Replace all three with `policy.tier_for(state)`. No behaviour change
   intended; the `'tier'` KeyError disappears by construction. *Verify:* focused suite + a probe
   that an unrouted mission ranks without raising.
2. **State the catalogue contract.** Add `catalog/base.py` with the 17 methods as abstract; both
   backends inherit. A backend missing a method then fails at import, not at 2am inside a gate.
   *Verify:* import both backends; assert `set(dir())` covers the contract.
3. **Move the 32 non-catalogue methods out of the JSON catalogue** into `assets.py`, `activate.py`,
   `learn.py`, with the JSON catalogue holding a reference to them. *Verify:* the catalogue tests
   must pass unchanged.
4. **Split the service** along menu/page/review. *Verify:* service and integration tests unchanged.
5. **Split the runtime** along state/validate. *Verify:* runtime tests unchanged.
6. **Retire the JSON catalogue as a reader** once markdown is the only source, keeping it only as
   an importer. *Verify:* the arm reads every page.

Steps 1–2 are safe and remove a whole class of failure. Steps 3–5 are mechanical moves guarded by
an existing 14k-line test tree. Step 6 is the one that changes behaviour, so it goes last.

Nothing here lowers a criterion or deletes a test. Tests are the contract; the plan is to make the
code small enough that the contract is visible.
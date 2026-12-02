"""The contract every catalogue backend must satisfy.

Two backends implement it - `ctt_workflows.py` reading the JSON tree and `ctt_workflows_md.py`
reading `workflows/*.md`. They share exactly the names below. The JSON backend carries 32 more
methods, and those are not catalogue work: content-addressed asset freezing, candidate
activation, learned-node reuse.

That asymmetry is why swapping the backend was not a swap. Markdown implemented the 17 and none
of the 32, so freezing, activation and learned-node reuse disappeared while every caller kept
invoking them - and the failure surfaced far away, as a menu that would not bind, never as
"method not found".

So the contract is stated once, here, and checked when a backend is built. A backend that
implements half of it fails at construction with the missing names, not at 2am inside a gate.

This module is loaded by path like the backends themselves; it must not import either of them.
"""

METHODS = (
    '__init__',
    '_path',
    '_revision',
    'choice_options',
    'choose',
    'fit_options',
    'materialize',
    'menu',
    'node',
    'page',
    'preview',
    'propose',
    'reflect',
    'source_privacy_reasons',
    'task_node',
    'task_page',
    'task_plan',
)

# What a backend may do *beyond* the contract. Listing it here rather than discovering it at a
# call site is the point: a capability that only one backend has is not part of the swap.
EXTRA = {
    'json': (
        'activate', 'prepare',
        '_frozen_files', '_verify_frozen', '_bytes', '_resource_key', '_node_digest',
        '_activation_lock', '_lock_path', '_activation_reasons', '_check_candidate',
        '_check_gate_graph', '_check_page_graph', '_reachable', '_learned_choices',
        '_learned_node_files', '_reused_node_drift', '_node_texts', '_discard',
        '_prepare_refusal', '_evidence_reasons', '_source_files', '_frozen_files',
    ),
    'markdown': (),
}


def missing(backend):
    """Contract names the backend does not provide as callables."""
    return tuple(name for name in METHODS if not callable(getattr(backend, name, None)))


def check(backend, label='catalogue'):
    """Raise unless the backend satisfies the contract, naming what is absent."""
    gaps = missing(backend)
    if gaps:
        raise ValueError(
            '%s does not implement the catalogue contract: missing %s. '
            'A backend that implements part of the contract cannot be swapped for one that '
            'implements all of it - the callers keep invoking the rest.' % (label, ', '.join(gaps)))
    return backend


def capabilities(backend):
    """Contract-plus-extras this backend actually provides, for diagnostics."""
    names = METHODS + EXTRA.get('markdown', ())
    return tuple(sorted(name for name in set(names) if callable(getattr(backend, name, None))))
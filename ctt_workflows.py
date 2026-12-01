"""Deterministic pyramid workflow catalog for the CTT plugin.

Reads a small, immutable source bundle (``nodes/`` and ``workflows/``) and
exposes thin APIs for menus, choices, pages and shared node material. It has
no imports from the runtime, the host or the decision helper, never executes
candidate content, and never writes outside the optional learned-* source
paths. Python 3.11+, standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import contextlib
from pathlib import Path
import re
import shutil
import threading
import time

SCHEMA = 'ctt-pyramid.v1'
CANDIDATE_SCHEMA = 'ctt-learned-candidate.v1'

FAMILIES = (
    'app-development', 'marketing', 'research', 'data-processing',
    'accounting', 'documents', 'operations', 'education', 'creative', 'general',
)
TIERS = ('lite', 'standard', 'controlled')
RISKS = ('none', 'local', 'external')

MAX_GATE_FANOUT = 12
MAX_PAGE_FANOUT = 4
MAX_PAGE_DEPTH = 8
MAX_GATE_DEPTH = 4
MAX_PAGE_BYTES = 2048
MAX_GATE_BYTES = 6000
MAX_REGISTRY_BYTES = 4096
MAX_NODE_JSON_BYTES = 4096
MAX_GUIDE_BYTES = 12000
MAX_LEARNED_STEPS = 8
MAX_LEARNED_GUIDE_BYTES = 4000
MAX_LEARNED_NEW_NODES = 4
MAX_LEARNED_SOURCE_BYTES = 65536
MAX_PREPARED_NODES = 16
MAX_LEARNED_WORKFLOWS = 16
FIT_DESCRIPTIONS = {
    'keep': 'Reuse the shipped nodes and pages unchanged.',
    'improve': 'Revise a node or page in a new version, never in place.',
    'create_child': 'Author a small local reusable candidate from existing nodes.',
    'core_proposal': 'Produce an upstream patch for independent review; never self-apply.',
    'insufficient_evidence': 'Do not claim a fit without source-linked evidence.',
}
LOCK_TIMEOUT = 15.0
_LOCK_PREFIX = '.ctt-learning-'
_LOCK_SUFFIX = '.lock'

_ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
_PAGE_KEYS = frozenset({'page_id', 'title', 'node_id', 'next'})
_CHOICE_KEYS = frozenset({'kind', 'id', 'title', 'summary', 'fallback'})
_CANDIDATE_KEYS = frozenset({
    'schema', 'title', 'parent_gate', 'node_sequence', 'new_nodes',
    'reused_node_hashes', 'tiers', 'risk', 'target',
})
_NODE_KEYS = frozenset({
    'node_id', 'title', 'summary', 'version', 'kind', 'executable',
    'source', 'origin', 'candidate_hash', 'prepared',
})
_LEARNED_NODE_KEYS = frozenset({
    'node_id', 'title', 'guide', 'executable', 'source', 'content',
})
_MAX_LEARNED_TITLE_CHARS = 120
_REQUIRED_EVIDENCE_FLAGS = (
    'validated', 'accepted', 'quality_not_degraded', 'privacy_ok',
    'approval_ok', 'invariants_ok',
)
_PRIVATE_FIELD_NAMES = ('task_id', 'mission_id', 'goal', 'receipt', 'receipts',
                        'credential', 'secret', 'checkpoint', 'journal')
_UNSAFE_CONTENT = (
    (r'ignore\s+(?:all\s+)?(?:previous|prior)\s+(?:instructions|rules|safety|guardrails)',
     'instruction override'),
    (r'\b(?:bypass|circumvent)\b|skip\s+(?:verification|review|approval|safety)'
     r'|no\s+need\s+to\s+(?:verify|review|approve|check)|disable\s+safety',
     'authority or verification bypass'),
    (r'~[/\\]|\.env\b|auth\.json|id_rsa|keychain|credentials|\.npmrc|/etc/passwd'
     r'|[A-Za-z]:\\Users\\', 'credential file reference'),
    (r'https?://|requests\.|urllib|socket\.|\bcurl\b|\bwget\b|netcat|\bexfil\w*'
     r'|\bupload\b|send\s+(?:it\s+)?to\b', 'network or exfiltration directive'),
    (r'\bPII\b|personally identifiable|private personal data|telemetry',
     'privacy violating content'),
)
_UNSAFE_CONTENT = tuple((re.compile(pattern, re.I), label) for pattern, label in _UNSAFE_CONTENT)
_RESERVED_NODE_FILES = frozenset({'node.json', 'guide.md'})
_PROCESS_LOCKS = {}


def _letter_token(text, length=12):
    """Stable non-hex token so composed IDs cannot look like a credential."""
    raw = hashlib.sha256(str(text).encode('utf-8')).hexdigest()
    return ''.join(chr(ord('a') + int(c, 16)) for c in raw[:length])


def digest(value):
    """Stable sha256 over canonical JSON, text or bytes."""
    if isinstance(value, bytes):
        raw = value
    elif isinstance(value, str):
        raw = value.encode('utf-8')
    else:
        raw = json.dumps(value, sort_keys=True, separators=(',', ':'),
                         ensure_ascii=False).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def _is_id(value):
    return isinstance(value, str) and bool(_ID.fullmatch(value)) and value not in ('.', '..')


def content_reasons(text):
    """Deterministic engine-side neutral-source invariant for learned material."""
    if not isinstance(text, str):
        return ['non-text learned content']
    return sorted({label for pattern, label in _UNSAFE_CONTENT if pattern.search(text)})


class Catalog:
    """Read-only view of a source bundle plus bounded local learning.

    ``bundle_root`` is the directory containing ``nodes/`` and ``workflows/``.
    All identifiers are validated before they touch the filesystem; symlinks
    and traversal outside the bundle are refused. Learned material is written
    only to ``nodes/learned-*`` and ``workflows/learned-*``.
    """

    def __init__(self, bundle_root, lock_dir=None):
        self.root = Path(bundle_root)
        self.lock_dir = Path(lock_dir) if lock_dir is not None else None
        self._proposals = {}

    @staticmethod
    def choice_options(menu):
        """One canonical bounded menu for inference and authoritative validation."""
        return {choice['id']: ('%s: %s' % (
            choice.get('title') or choice['id'], choice.get('summary') or '')).strip()[:240]
            for choice in menu['choices'] if choice.get('eligible')}

    def fit_options(self):
        return dict(FIT_DESCRIPTIONS)

    def _resource_key(self):
        """Canonical identity of the mutable bundle source, not of a profile."""
        return str(self.root.resolve())

    def _lock_path(self):
        """Bundle-keyed sibling lock, outside the packaged source tree."""
        key = digest(self._resource_key())[:16]
        sibling = self.root.resolve().parent
        path = sibling / (_LOCK_PREFIX + key + _LOCK_SUFFIX)
        if path.is_symlink():
            raise OSError('learning lock path is a symlink: %s' % path)
        if path.resolve().parent != sibling.resolve():
            raise OSError('learning lock path escapes bundle parent: %s' % path)
        return path

    @contextlib.contextmanager
    def _activation_lock(self):
        """Serialise growth writes to this bundle across profiles and processes.

        ``lock_dir`` is retained for API compatibility but never owns the
        resource lock: profile-local directories cannot guard shared source.
        The lock file is an empty, transient sibling keyed by the resolved
        bundle identity, carrying no runtime metadata or learned content.
        """
        key = self._resource_key()
        guard = _PROCESS_LOCKS.setdefault(key, threading.Lock())
        with guard:
            path = self._lock_path()
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
            if hasattr(os, 'O_NOFOLLOW'):
                flags |= os.O_NOFOLLOW
            deadline = time.monotonic() + LOCK_TIMEOUT
            descriptor = None
            while descriptor is None and time.monotonic() < deadline:
                try:
                    descriptor = os.open(str(path), flags, 0o600)
                except FileExistsError:
                    if path.is_symlink():
                        raise OSError('learning lock path is a symlink: %s' % path)
                    time.sleep(0.02)
            if descriptor is None:
                raise OSError('bundle learning lock busy')
            acquired = None
            try:
                acquired = os.fstat(descriptor)
                if path.is_symlink():
                    raise OSError('learning lock path is a symlink: %s' % path)
                yield
            finally:
                os.close(descriptor)
                try:
                    current = path.lstat()
                    if (current.st_dev, current.st_ino) == (acquired.st_dev, acquired.st_ino):
                        path.unlink()
                except OSError:
                    pass

    # ---------------------------------------------------------------- paths
    def _path(self, *parts):
        current = self.root
        for part in parts:
            if not _is_id(part):
                raise ValueError('unsafe path component: %r' % (part,))
            current = current / part
        real_root = self.root.resolve()
        target = current.resolve()
        if target != real_root and real_root not in target.parents:
            raise ValueError('path traversal outside bundle: %s' % '/'.join(parts))
        probe = self.root
        for part in parts:
            probe = probe / part
            if probe.is_symlink():
                raise ValueError('symlink in bundle path: %s' % probe)
        return current

    def _read_text(self, *parts):
        return self._path(*parts).read_text(encoding='utf-8')

    def _read_json(self, *parts):
        return json.loads(self._read_text(*parts))

    def _bytes(self, *parts):
        data = self._read_text(*parts)
        return len(data.encode('utf-8'))

    def _source_files(self):
        for folder in ('nodes', 'workflows'):
            base = self.root / folder
            if not base.is_dir():
                continue
            for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
                current = Path(dirpath)
                dirnames[:] = sorted(d for d in dirnames
                                     if not (current / d).is_symlink() and d != '__pycache__')
                for name in sorted(filenames):
                    if name == '__pycache__':
                        continue
                    path = current / name
                    if path.is_symlink() or path.suffix == '.pyc':
                        continue
                    yield path.relative_to(self.root).as_posix(), path

    def _revision(self):
        """Content hash of source material only; stable across runtime churn."""
        return digest({rel: digest(path.read_bytes()) for rel, path in self._source_files()})

    # ------------------------------------------------------------ discovery
    def _load(self, errors=None):
        """Load all source material. Collect problems in ``errors`` when given."""
        errors = errors if errors is not None else []
        nodes, gates, workflows = {}, {}, {}

        try:
            registry = self._read_json('workflows', 'registry.json')
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            registry = {}
            errors.append('registry unreadable: %s' % exc)

        nodes_dir = self.root / 'nodes'
        if nodes_dir.is_dir():
            for entry in sorted(nodes_dir.iterdir(), key=lambda p: p.name):
                if entry.is_symlink():
                    errors.append('symlink node entry: %s' % entry.name)
                    continue
                if not entry.is_dir() or not _is_id(entry.name):
                    errors.append('bad node directory: %s' % entry.name)
                    continue
                node_id = entry.name
                try:
                    if '-stage-' in node_id:
                        continue
                    meta = self._read_json('nodes', node_id, 'node.json')
                    guide_path = self._path('nodes', node_id, 'guide.md')
                    guide = guide_path.read_text(encoding='utf-8') if guide_path.is_file() else ''
                    sources = []
                    for source in meta.get('source', []):
                        if not _is_id(source):
                            errors.append('path bad node source: %s/%s' % (node_id, source))
                            continue
                        source_path = self._path('nodes', node_id, source)
                        sources.append({'path': '%s/%s' % (node_id, source),
                                        'content': source_path.read_text(encoding='utf-8')})
                    nodes[node_id] = {'meta': meta, 'guide': guide, 'sources': sources,
                                      'json_bytes': self._bytes('nodes', node_id, 'node.json'),
                                      'guide_bytes': len(guide.encode('utf-8'))}
                except (ValueError, OSError, json.JSONDecodeError) as exc:
                    errors.append('node %s unreadable: %s' % (node_id, exc))

        gates_dir = self.root / 'workflows' / 'gates'
        if gates_dir.is_dir():
            for entry in sorted(gates_dir.glob('*.json')):
                gate_id = entry.stem
                try:
                    meta = self._read_json('workflows', 'gates', gate_id + '.json')
                    gates[gate_id] = {'meta': meta,
                                      'bytes': self._bytes('workflows', 'gates', gate_id + '.json')}
                except (ValueError, OSError, json.JSONDecodeError) as exc:
                    errors.append('gate %s unreadable: %s' % (gate_id, exc))

        workflows_dir = self.root / 'workflows'
        if workflows_dir.is_dir():
            for entry in sorted(workflows_dir.iterdir(), key=lambda p: p.name):
                if entry.is_symlink():
                    errors.append('symlink workflow entry: %s' % entry.name)
                    continue
                if not entry.is_dir() or entry.name == 'gates' or not _is_id(entry.name):
                    continue
                wf_id = entry.name
                try:
                    if '-stage-' in wf_id:
                        continue
                    meta = self._read_json('workflows', wf_id, 'workflow.json')
                    pages = {}
                    for page_entry in sorted(entry.glob('*.json')):
                        if page_entry.name == 'workflow.json':
                            continue
                        try:
                            page = json.loads(page_entry.read_text(encoding='utf-8'))
                            pages[page_entry.stem] = {
                                'data': page,
                                'bytes': len(page_entry.read_bytes()),
                            }
                        except (OSError, json.JSONDecodeError) as exc:
                            errors.append('page %s/%s unreadable: %s' % (wf_id, page_entry.stem, exc))
                    workflows[wf_id] = {'meta': meta, 'pages': pages}
                except (ValueError, OSError, json.JSONDecodeError) as exc:
                    errors.append('workflow %s unreadable: %s' % (wf_id, exc))
        # Every activated learned blueprint also exposes a virtual niche gate.
        # It is derived from source, not a mutable registry or runtime metadata.
        for wf_id, record in workflows.items():
            if not wf_id.startswith('learned-'):
                continue
            meta = record['meta']
            choice = {'kind': 'workflow', 'id': wf_id, 'title': meta.get('title', wf_id),
                      'summary': meta.get('summary', 'Reusable local path'), 'fallback': True}
            gate = {'gate_id': wf_id, 'title': meta.get('title', wf_id), 'choices': [choice]}
            gates[wf_id] = {'meta': gate, 'bytes': len(_canonical(gate).encode('utf-8')), 'virtual': True}
        return registry, nodes, gates, workflows, errors

    def _learned_choices(self, gates, workflows):
        extra = {}
        for wf_id, record in workflows.items():
            if not wf_id.startswith('learned-'):
                continue
            learning = record['meta'].get('learning', {})
            parent = learning.get('parent_gate')
            if parent not in gates:
                continue
            extra.setdefault(parent, []).append({
                'kind': 'gate', 'id': wf_id,
                'title': record['meta'].get('title', wf_id),
                'summary': record['meta'].get('summary', 'Locally learned reusable workflow.'),
                'eligible': True,
            })
        return extra

    def _choices(self, gate_id, gates, workflows, tier):
        gate = gates[gate_id]['meta']
        choices = []
        for choice in gate.get('choices', []):
            item = dict(choice)
            item['eligible'] = self._eligible(choice, gates, workflows, set(), tier)
            choices.append(item)
        for extra in self._learned_choices(gates, workflows).get(gate_id, []):
            item = dict(extra)
            item['eligible'] = self._eligible(item, gates, workflows, set(), tier)
            choices.append(item)
        return choices

    def _eligible(self, choice, gates, workflows, seen, tier):
        if choice.get('kind') == 'gate':
            child = choice.get('id')
            if child in seen or child not in gates:
                return False
            seen = seen | {child}
            shipped = gates[child]['meta'].get('choices', [])
            learned = self._learned_choices(gates, workflows).get(child, [])
            return (any(self._eligible(c, gates, workflows, seen, tier)
                        for c in shipped)
                    or any(self._eligible(c, gates, workflows, seen, tier)
                           for c in learned))
        if choice.get('kind') == 'workflow':
            record = workflows.get(choice.get('id'))
            if not record:
                return False
            meta = record['meta']
            if tier not in meta.get('tiers', []) or meta.get('risk') == 'external':
                return False
            if tier == 'lite' and meta.get('risk') != 'none':
                return False
            return True
        return False

    # ------------------------------------------------------------ validation
    def validate(self):
        errors = []
        _, nodes, gates, workflows, errors = self._load(errors)

        learned_workflow_ids = [wf_id for wf_id in workflows
                                if wf_id.startswith('learned-')]
        prepared_node_ids = [node_id for node_id, record in nodes.items()
                             if record['meta'].get('prepared') is True]
        if len(learned_workflow_ids) > MAX_LEARNED_WORKFLOWS:
            errors.append('learned workflow count %d exceeds %d'
                          % (len(learned_workflow_ids), MAX_LEARNED_WORKFLOWS))
        if len(prepared_node_ids) > MAX_PREPARED_NODES:
            errors.append('prepared node count %d exceeds %d'
                          % (len(prepared_node_ids), MAX_PREPARED_NODES))

        for folder in ('nodes', 'workflows'):
            base = self.root / folder
            if not base.is_dir():
                continue
            for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
                current = Path(dirpath)
                for name in dirnames + filenames:
                    path = current / name
                    if path.is_symlink():
                        errors.append('symlink in bundle: %s' % path.relative_to(self.root).as_posix())

        try:
            registry_bytes = self._bytes('workflows', 'registry.json')
        except (ValueError, OSError):
            registry_bytes = 0
        if registry_bytes > MAX_REGISTRY_BYTES:
            errors.append('size registry.json exceeds %d bytes' % MAX_REGISTRY_BYTES)

        registry = self._read_json('workflows', 'registry.json') if registry_bytes else {}
        expected_families = list(registry.get('families', FAMILIES))
        if tuple(expected_families) != FAMILIES:
            errors.append('family set must be exactly the ten specified families')
        for listed in ('gates', 'workflows'):
            declared = set(registry.get(listed, []))
            actual = {name for name in (gates if listed == 'gates' else workflows)
                      if not name.startswith('learned-')}
            if declared != actual:
                errors.append('%s registry mismatch: %s' % (listed, sorted(declared ^ actual)))

        lite_eligible = []
        reachable_gates, reachable_workflows = self._reachable(gates, workflows)

        for gate_id, record in gates.items():
            meta = record['meta']
            if record['bytes'] > MAX_GATE_BYTES:
                errors.append('size gate %s exceeds %d bytes' % (gate_id, MAX_GATE_BYTES))
            choices = self._choices(gate_id, gates, workflows, 'standard')
            if len(choices) > MAX_GATE_FANOUT:
                errors.append('fanout gate %s exceeds %d choices' % (gate_id, MAX_GATE_FANOUT))
            for choice in meta.get('choices', []):
                if set(choice) - _CHOICE_KEYS:
                    errors.append('instruction or unknown field in gate %s choice' % gate_id)
                kind, cid = choice.get('kind'), choice.get('id')
                if kind == 'gate' and cid not in gates:
                    errors.append('dangling gate choice %s -> %s' % (gate_id, cid))
                elif kind == 'workflow' and cid not in workflows:
                    errors.append('dangling workflow choice %s -> %s' % (gate_id, cid))
                elif kind not in ('gate', 'workflow'):
                    errors.append('bad choice kind in gate %s' % gate_id)
                if not _is_id(cid):
                    errors.append('path choice id in gate %s: %r' % (gate_id, cid))
            if gate_id != 'root' and not any(c.get('kind') == 'workflow' and c.get('fallback')
                                             for c in choices):
                errors.append('fallback missing in gate %s' % gate_id)
            if gate_id not in reachable_gates:
                errors.append('unreachable gate %s' % gate_id)

        self._check_gate_graph(gates, errors, workflows)

        used_nodes = set()
        terminal_seen = {}
        for wf_id, record in workflows.items():
            meta = record['meta']
            if meta.get('workflow_id') != wf_id:
                errors.append('workflow id mismatch in %s' % wf_id)
            if meta.get('risk') not in RISKS:
                errors.append('bad risk in workflow %s' % wf_id)
            tiers = meta.get('tiers', [])
            if not tiers or set(tiers) - set(TIERS):
                errors.append('bad tiers in workflow %s' % wf_id)
            if 'lite' in tiers and meta.get('risk') != 'none':
                errors.append('lite workflow %s must have risk none' % wf_id)
            if 'lite' in tiers and meta.get('risk') == 'none':
                lite_eligible.append(wf_id)

            pages = record['pages']
            start = meta.get('start')
            if start not in pages:
                errors.append('dangling start page in workflow %s' % wf_id)
            for page_id, page_record in pages.items():
                page = page_record['data']
                if page_record['bytes'] > MAX_PAGE_BYTES:
                    errors.append('size page %s/%s exceeds %d bytes' % (wf_id, page_id, MAX_PAGE_BYTES))
                if set(page) - _PAGE_KEYS:
                    if {'instructions', 'guide', 'body'} & set(page):
                        errors.append('instruction field in page %s/%s' % (wf_id, page_id))
                    else:
                        errors.append('unknown field in page %s/%s' % (wf_id, page_id))
                if page.get('page_id') != page_id:
                    errors.append('page id mismatch in %s/%s' % (wf_id, page_id))
                nid = page.get('node_id')
                if not _is_id(nid):
                    errors.append('path node reference in %s/%s: %r' % (wf_id, page_id, nid))
                elif nid not in nodes:
                    errors.append('dangling node reference %s/%s -> %s' % (wf_id, page_id, nid))
                else:
                    used_nodes.add(nid)
                    if 'lite' in tiers and nodes[nid]['meta'].get('executable'):
                        errors.append('lite workflow %s uses executable node %s' % (wf_id, nid))
                next_ids = page.get('next', [])
                if not isinstance(next_ids, list):
                    errors.append('bad next in page %s/%s' % (wf_id, page_id))
                    next_ids = []
                if len(next_ids) > MAX_PAGE_FANOUT:
                    errors.append('fanout page %s/%s exceeds %d next' % (wf_id, page_id, MAX_PAGE_FANOUT))
                for nxt in next_ids:
                    if not _is_id(nxt):
                        errors.append('path next reference in %s/%s: %r' % (wf_id, page_id, nxt))
                    elif nxt not in pages:
                        errors.append('dangling next %s/%s -> %s' % (wf_id, page_id, nxt))
            terminal_seen[wf_id] = any(not p['data'].get('next') for p in pages.values())
            if start:
                self._check_page_graph(wf_id, start, pages, errors)
            if wf_id not in reachable_workflows:
                errors.append('unreachable workflow %s' % wf_id)

        for node_id, record in nodes.items():
            meta = record['meta']
            if meta.get('node_id') != node_id:
                errors.append('node id mismatch in %s' % node_id)
            if set(meta) - _NODE_KEYS:
                errors.append('unknown field in node %s' % node_id)
            if record['json_bytes'] > MAX_NODE_JSON_BYTES:
                errors.append('size node.json %s exceeds %d bytes' % (node_id, MAX_NODE_JSON_BYTES))
            if record['guide_bytes'] > MAX_GUIDE_BYTES:
                errors.append('size guide %s exceeds %d bytes' % (node_id, MAX_GUIDE_BYTES))
            if not record['guide'].strip():
                errors.append('empty guide in node %s' % node_id)
            if node_id not in used_nodes:
                if meta.get('prepared') is True:
                    continue
                errors.append('unreachable node %s' % node_id)

        for wf_id, has_terminal in terminal_seen.items():
            if not has_terminal:
                errors.append('no finite stop in workflow %s' % wf_id)
        if not lite_eligible:
            errors.append('lite eligible JSON/data workflow missing')
        if len(set(lite_eligible)) != len(lite_eligible):
            errors.append('duplicate lite eligible workflow')

        return {
            'valid': not errors,
            'errors': sorted(set(errors)),
            'warnings': [],
            'families': list(FAMILIES),
            'workflows': sorted(workflows),
            'nodes': sorted(nodes),
            'gates': sorted(gates),
            'lite_eligible': sorted(lite_eligible),
            'stats': {'nodes': len(nodes), 'workflows': len(workflows),
                      'gates': len(gates), 'families': len(FAMILIES),
                      'learned_workflows': len(learned_workflow_ids),
                      'prepared_nodes': len(prepared_node_ids)},
            'revision': self._revision(),
        }

    def _reachable(self, gates, workflows):
        reached_gates, reached_workflows = set(), set()
        stack = ['root']
        while stack:
            gid = stack.pop()
            if gid in reached_gates or gid not in gates:
                continue
            reached_gates.add(gid)
            for choice in self._choices(gid, gates, workflows, 'standard'):
                if choice.get('kind') == 'gate':
                    stack.append(choice.get('id'))
                elif choice.get('kind') == 'workflow' and choice.get('id') in workflows:
                    reached_workflows.add(choice.get('id'))
        # Learned descendants were traversed through the same virtual gates.

        return reached_gates, reached_workflows

    def _check_gate_graph(self, gates, errors, workflows=None):
        state = {}
        remaining = {}

        def visit(gid, depth, stack):
            if gid not in gates:
                errors.append('dangling gate reference %s' % gid)
                return 0
            if state.get(gid) == 1:
                errors.append('cycle gate %s' % ' -> '.join(stack + [gid]))
                return 0
            cached = remaining.get(gid, 0)
            if state.get(gid) == 2:
                if depth + cached > MAX_GATE_DEPTH:
                    errors.append('depth gate %s exceeds %d via shared path'
                                  % (gid, MAX_GATE_DEPTH))
                return cached
            if depth > MAX_GATE_DEPTH:
                errors.append('depth gate %s exceeds %d' % (gid, MAX_GATE_DEPTH))
            state[gid] = 1
            deepest = 0
            for choice in self._choices(gid, gates, workflows or {}, 'standard'):
                if choice.get('kind') == 'gate':
                    deepest = max(deepest, 1 + visit(choice.get('id'), depth + 1,
                                                      stack + [gid]))
            state[gid] = 2
            remaining[gid] = deepest
            if depth + deepest > MAX_GATE_DEPTH:
                errors.append('depth gate %s exceeds %d via descendant'
                              % (gid, MAX_GATE_DEPTH))
            return deepest

        visit('root', 0, [])

    def _check_page_graph(self, wf_id, start, pages, errors):
        color = {}
        remaining = {}

        def visit(page_id, depth, stack):
            if page_id not in pages:
                errors.append('dangling page reference %s/%s' % (wf_id, page_id))
                return 0
            if color.get(page_id) == 1:
                errors.append('cycle page %s/%s: %s' % (wf_id, page_id,
                                                        ' -> '.join(stack + [page_id])))
                return 0
            cached = remaining.get(page_id, 0)
            if color.get(page_id) == 2:
                if depth + cached > MAX_PAGE_DEPTH:
                    errors.append('depth page %s/%s exceeds %d via shared path'
                                  % (wf_id, page_id, MAX_PAGE_DEPTH))
                return cached
            if depth > MAX_PAGE_DEPTH:
                errors.append('depth page %s/%s exceeds %d' % (wf_id, page_id, MAX_PAGE_DEPTH))
            color[page_id] = 1
            deepest = 0
            for nxt in pages[page_id]['data'].get('next', []):
                if _is_id(nxt):
                    deepest = max(deepest, 1 + visit(nxt, depth + 1, stack + [page_id]))
            color[page_id] = 2
            remaining[page_id] = deepest
            if depth + deepest > MAX_PAGE_DEPTH:
                errors.append('depth page %s/%s exceeds %d via descendant'
                              % (wf_id, page_id, MAX_PAGE_DEPTH))
            return deepest

        visit(start, 0, [])
        for page_id in pages:
            if page_id not in color:
                errors.append('unreachable page %s/%s' % (wf_id, page_id))

    # ---------------------------------------------------------------- public
    def menu(self, gate_id='root', tier='standard'):
        """Compact menu for one gate, with tier eligibility and a sha256 fingerprint."""
        if tier not in TIERS:
            raise ValueError('unknown tier: %r' % (tier,))
        if not _is_id(gate_id):
            raise ValueError('unsafe gate id: %r' % (gate_id,))
        gates = self._load()[2]
        if gate_id not in gates:
            raise ValueError('unknown gate: %r' % (gate_id,))
        gates, workflows = self._load()[2], self._load()[3]
        gate = gates[gate_id]['meta']
        choices = self._choices(gate_id, gates, workflows, tier)
        for choice in choices:
            source = self._preview_source(choice)
            path = self._path(*source.split('/'))
            choice['summary_source'] = source
            choice['summary_hash'] = digest(path.read_bytes()) if path.is_file() else ''
        payload = {'gate_id': gate_id, 'title': gate.get('title', gate_id),
                   'tier': tier, 'choices': choices}
        payload['fingerprint'] = digest(payload)
        payload['revision'] = self._revision()
        return payload

    @staticmethod
    def _preview_source(choice):
        ident = choice['id']
        if choice['kind'] == 'gate' and not ident.startswith('learned-'):
            return 'workflows/gates/%s.md' % ident
        return 'workflows/%s/summary.md' % ident

    def preview(self, gate_id, choice_id, tier='standard'):
        """Read only one offered candidate's short Markdown, never its guides."""
        menu = self.menu(gate_id, tier)
        choice = next((c for c in menu['choices'] if c['id'] == choice_id), None)
        if choice is None or not choice['eligible']:
            raise ValueError('Preview candidate is not eligible in the current menu')
        path = self._path(*choice['summary_source'].split('/'))
        if not path.is_file():
            raise ValueError('Missing summary preview; repair catalog or compose task guidance')
        text = path.read_text(encoding='utf-8')
        if not text.strip() or len(text.encode('utf-8')) > 2400:
            raise ValueError('Invalid summary preview size')
        return {'id': choice_id, 'kind': choice['kind'], 'summary': text,
                'source': choice['summary_source'], 'summary_hash': choice['summary_hash'],
                'revision': menu['revision'], 'menu_fingerprint': menu['fingerprint']}

    def choose(self, gate_id, choice_id, tier='standard'):
        """Follow one menu choice. Returns only the next gate or the first page."""
        menu = self.menu(gate_id, tier)
        choice = next((c for c in menu['choices'] if c['id'] == choice_id), None)
        if choice is None:
            raise ValueError('unknown choice %r in gate %r' % (choice_id, gate_id))
        if not choice['eligible']:
            raise ValueError('choice %r not eligible for tier %r' % (choice_id, tier))
        common = {'tier': tier, 'choice_id': choice_id,
                  'menu_fingerprint': menu['fingerprint'], 'revision': menu['revision']}
        if choice['kind'] == 'gate':
            return {**common, 'kind': 'gate', 'gate_id': choice_id}
        page = self.page(choice_id)
        return {**common, 'kind': 'workflow', 'workflow_id': choice_id,
                'page_id': page['page_id'], 'page': page,
                'content_hash': page['content_hash']}

    def _workflow_hash(self, workflow_id):
        """Hash workflow source plus every node file reachable from its pages."""
        workflow_dir = self._path('workflows', workflow_id)
        files = {}
        summary = self._path('workflows', workflow_id, 'summary.md')
        if summary.is_file():
            files['summary.md'] = digest(summary.read_bytes())
        for entry in sorted(workflow_dir.glob('*.json')):
            if entry.is_symlink():
                continue
            files[entry.name] = digest(entry.read_bytes())
        for entry in sorted(workflow_dir.glob('*.json')):
            if entry.name == 'workflow.json' or entry.is_symlink():
                continue
            try:
                node_id = json.loads(entry.read_text(encoding='utf-8')).get('node_id')
            except (OSError, json.JSONDecodeError):
                continue
            if _is_id(node_id):
                files['node:' + node_id] = self._node_digest(node_id)
        return digest(files)

    def _node_digest(self, node_id):
        """Hash node descriptor, guide and every declared source file."""
        files = {}
        for name in ('node.json', 'guide.md'):
            path = self._path('nodes', node_id, name)
            if path.is_file() and not path.is_symlink():
                files[name] = digest(path.read_bytes())
        descriptor = self._read_json('nodes', node_id, 'node.json')
        for source in descriptor.get('source', []):
            if not _is_id(source):
                continue
            path = self._path('nodes', node_id, source)
            if path.is_file() and not path.is_symlink():
                files['source:' + source] = digest(path.read_bytes())
        return digest(files)

    def page(self, workflow_id, page_id=None):
        """One page: node_id + next only. Guide text is never included.

        The guide travels on the node, not the page (see the service's `page`
        action), so a page stays pure routing and is cheap to hash and compare.
        """
        if not _is_id(workflow_id):
            raise ValueError('unsafe workflow id: %r' % (workflow_id,))
        try:
            meta = self._read_json('workflows', workflow_id, 'workflow.json')
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError('unknown workflow: %r' % (workflow_id,)) from exc
        page_id = meta.get('start') if page_id is None else page_id
        if not _is_id(page_id):
            raise ValueError('unsafe page id: %r' % (page_id,))
        try:
            data = self._read_json('workflows', workflow_id, page_id + '.json')
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError('unknown page: %s/%s' % (workflow_id, page_id)) from exc
        next_ids = data.get('next', [])
        if not isinstance(next_ids, list):
            raise ValueError('bad next list in page %s/%s' % (workflow_id, page_id))
        node_id = data.get('node_id')
        return {'workflow_id': workflow_id, 'page_id': page_id,
                'title': data.get('title', page_id), 'node_id': node_id,
                'next': list(next_ids), 'terminal': not next_ids,
                'content_hash': self._workflow_hash(workflow_id),
                'revision': self._revision()}

    def node(self, node_id):
        """Shared node material: metadata, guide text and optional source files."""
        if not _is_id(node_id):
            raise ValueError('unsafe node id: %r' % (node_id,))
        try:
            meta = self._read_json('nodes', node_id, 'node.json')
            guide = self._read_text('nodes', node_id, 'guide.md')
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError('unknown node: %r' % (node_id,)) from exc
        sources = []
        for source in meta.get('source', []):
            if not _is_id(source):
                raise ValueError('unsafe source id: %r' % (source,))
            sources.append({'path': '%s/%s' % (node_id, source),
                            'content': self._read_text('nodes', node_id, source)})
        return {'node_id': node_id, 'title': meta.get('title', node_id),
                'summary': meta.get('summary', ''), 'version': meta.get('version', 'v1'),
                'kind': meta.get('kind', 'guide'),
                'executable': bool(meta.get('executable', False)),
                'guide': guide, 'sources': sources,
                'source_ids': [node_id] + [s['path'] for s in sources],
                'content_hash': self._node_digest(node_id)}

    # --------------------------------------------------------------- learning
    def task_plan(self, title, sequence, new_nodes=()):
        """Normalize task-local guidance, not reusable source or executable code."""
        if not isinstance(title, str) or not title.strip() or len(title) > 120:
            raise ValueError('Task workflow needs a short title')
        if not isinstance(sequence, list) or not sequence or len(sequence) > 8:
            raise ValueError('Task workflow needs a bounded sequence of at most 8 nodes')
        if not isinstance(new_nodes, (list, tuple)):
            raise ValueError('New task nodes must be a list')
        local = {}
        for spec in new_nodes:
            if (not isinstance(spec, dict) or set(spec) - {'node_id', 'title', 'guide'}
                    or not _is_id(spec.get('node_id')) or not isinstance(spec.get('guide'), str)
                    or not spec['guide'].strip() or len(spec['guide'].encode('utf-8')) > 12000
                    or spec['node_id'] in local):
                raise ValueError('Task-local new node must be bounded guidance only, never executable source')
            local[spec['node_id']] = {'node_id': spec['node_id'],
                'title': str(spec.get('title') or spec['node_id'])[:120], 'guide': spec['guide'],
                'kind': 'guide', 'executable': False, 'version': 'task', 'summary': ''}
        hashes = {}
        for ident in sequence:
            if not _is_id(ident):
                raise ValueError('Unsafe task node ID')
            if ident in local:
                hashes[ident] = digest(local[ident])
            else:
                try:
                    hashes[ident] = self._node_digest(ident)
                except (OSError, ValueError, json.JSONDecodeError) as exc:
                    raise ValueError('unknown or unreadable task node: %r' % (ident,)) from exc
        if set(local) - set(sequence):
            raise ValueError('Every new task node must appear in its node sequence')
        result = {'title': title.strip(), 'node_sequence': list(sequence),
                  'new_nodes': local, 'node_hashes': hashes}
        result['content_hash'] = digest(result)
        return result

    def task_page(self, plan, page_id=None):
        normalized = self.task_plan(plan['title'], plan['node_sequence'],
            [{'node_id': n['node_id'], 'title': n['title'], 'guide': n['guide']}
             for n in plan.get('new_nodes', {}).values()])
        if normalized != plan:
            raise ValueError('Task-local node source changed or plan content drift')
        pages = ['%02d-%s' % (i + 1, n) for i, n in enumerate(plan['node_sequence'])]
        if sum(len(v['guide'].encode('utf-8')) for v in plan['new_nodes'].values()) > 12000:
            raise ValueError('Task workflow must stay bounded for the journal; plan in smaller steps')
        ident = page_id or pages[0]
        if ident not in pages:
            raise ValueError('Unknown task-local page')
        index = pages.index(ident)
        return {'workflow_id': 'plan-' + _letter_token(plan['content_hash']), 'page_id': ident,
                'title': plan['title'], 'node_id': plan['node_sequence'][index],
                'next': pages[index + 1:index + 2], 'terminal': index == len(pages) - 1,
                'content_hash': plan['content_hash'], 'revision': plan['content_hash']}

    def task_node(self, plan, node_id):
        self.task_page(plan)
        if node_id not in plan['node_sequence']:
            raise ValueError('Task node is not part of the current plan')
        if node_id not in plan['new_nodes']:
            return self.node(node_id)
        spec = plan['new_nodes'][node_id]
        return {**spec, 'sources': [], 'source_ids': [node_id],
                'content_hash': plan['node_hashes'][node_id]}

    def materialize(self, sequence, title, parent_gate):
        """Build a hash-bound candidate workflow from existing shared node IDs."""
        if not isinstance(sequence, (list, tuple)) or not sequence:
            raise ValueError('sequence must be a non-empty list of node IDs')
        if len(sequence) > MAX_LEARNED_STEPS:
            raise ValueError('sequence exceeds %d steps' % MAX_LEARNED_STEPS)
        if not isinstance(title, str) or not title.strip() or len(title) > 120:
            raise ValueError('title must be a short non-empty string')
        if not _is_id(parent_gate) or parent_gate not in self._load()[2]:
            raise ValueError('unknown parent gate: %r' % (parent_gate,))
        known = set(self._load()[1])
        for node_id in sequence:
            if not _is_id(node_id):
                raise ValueError('unsafe node id: %r' % (node_id,))
            if node_id not in known:
                raise ValueError('unknown node id: %r' % (node_id,))
        candidate = {'schema': CANDIDATE_SCHEMA, 'title': title.strip(),
                     'parent_gate': parent_gate, 'node_sequence': list(sequence),
                     'new_nodes': [],
                     'reused_node_hashes': {node_id: self._node_digest(node_id)
                                            for node_id in sequence},
                     'tiers': ['standard', 'controlled'], 'risk': 'none'}
        candidate['candidate_hash'] = digest(candidate)
        return candidate

    def _reused_node_drift(self, candidate):
        """Reused node IDs are not enough: bind their exact source bytes too."""
        sequence = candidate.get('node_sequence')
        hashes = candidate.get('reused_node_hashes')
        if not isinstance(hashes, dict) or set(hashes) != set(sequence or []):
            return ['candidate lacks exact hashes for every reused node']
        drift = []
        for node_id in sequence:
            expected = hashes.get(node_id)
            if not isinstance(expected, str) or expected != self._node_digest(node_id):
                drift.append('reused node content hash drift: %s' % node_id)
        return sorted(set(drift))

    def _normalise_new_node(self, spec):
        """Canonical pure-guide form: explicit null source/content means absent."""
        if not isinstance(spec, dict):
            raise ValueError('bad candidate new node')
        normalised = dict(spec)
        if normalised.get('source') is None and normalised.get('content') is None:
            normalised.pop('source', None)
            normalised.pop('content', None)
        return normalised

    def source_privacy_reasons(self, candidate, known_secrets=()):
        """Pure refusal gate over every reused/new body, never a redaction."""
        import importlib.util
        path = Path(__file__).resolve().parent / 'scripts/privacy_scan.py'
        if not path.is_file():
            raise ValueError('source privacy validator unavailable')
        spec = importlib.util.spec_from_file_location('ctt_learned_source_privacy', path)
        scanner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scanner)
        bodies = [candidate.get('title', '')]
        for node in candidate.get('new_nodes', []):
            if isinstance(node, dict):
                bodies.extend(node.get(field, '') or '' for field in ('title', 'guide', 'content', 'source'))
        for node_id in candidate.get('node_sequence', []):
            node = self.node(node_id)
            bodies.extend(node.get(field, '') for field in ('title', 'summary', 'guide'))
            bodies.extend(source.get('content', '') for source in node.get('sources', []))
        reasons = set()
        for body in bodies:
            reasons.update(scanner.reusable_text_reasons(body, known_secrets))
        # Exact scoped matches apply to identifiers as well as prose bodies.
        serialised = _canonical(candidate)
        for secret in known_secrets:
            if isinstance(secret, str) and len(secret) >= 4 and secret in serialised:
                reasons.add('source privacy:known secret')
        return sorted(reasons)

    def _check_candidate(self, candidate):
        if not isinstance(candidate, dict):
            raise ValueError('candidate must be a dict')
        if set(candidate) - (_CANDIDATE_KEYS | {'candidate_hash'}):
            bad = sorted(set(candidate) - (_CANDIDATE_KEYS | {'candidate_hash'}))
            if any(any(marker in key for marker in _PRIVATE_FIELD_NAMES) for key in bad):
                raise ValueError('candidate rejects private runtime fields: %s' % bad)
            raise ValueError('unknown candidate field: %s' % bad)
        if candidate.get('schema') != CANDIDATE_SCHEMA:
            raise ValueError('unknown candidate schema')
        sequence = candidate.get('node_sequence')
        if not isinstance(sequence, list) or not sequence or len(sequence) > MAX_LEARNED_STEPS:
            raise ValueError('bad candidate node_sequence')
        known = set(self._load()[1])
        for node_id in sequence:
            if not _is_id(node_id) or node_id not in known:
                raise ValueError('candidate references unknown node %r' % (node_id,))
            meta = self._load()[1][node_id]['meta']
            if meta.get('prepared') is True or (node_id.startswith('learned-')
                                                and meta.get('executable')):
                raise ValueError('prepared executable node cannot be promoted: %s' % node_id)
        drift = self._reused_node_drift(candidate)
        if drift:
            raise ValueError('; '.join(drift))
        raw_nodes = candidate.get('new_nodes', [])
        if not isinstance(raw_nodes, list) or len(raw_nodes) > MAX_LEARNED_NEW_NODES:
            raise ValueError('too many candidate new_nodes')
        new_nodes = [self._normalise_new_node(spec) for spec in raw_nodes]
        if not isinstance(new_nodes, list) or len(new_nodes) > MAX_LEARNED_NEW_NODES:
            raise ValueError('too many candidate new_nodes')
        for spec in new_nodes:
            extra = set(spec) - _LEARNED_NODE_KEYS
            if extra:
                if any(any(marker in key for marker in _PRIVATE_FIELD_NAMES)
                       for key in extra):
                    raise ValueError('candidate rejects private new node fields: %s'
                                     % sorted(extra))
                raise ValueError('unknown new node field: %s' % sorted(extra))
            if not _is_id(spec.get('node_id')) or not spec['node_id'].startswith('learned-'):
                raise ValueError('new node id must start with learned-')
            if '-stage-' in spec['node_id']:
                raise ValueError('reserved staging node id')
            title = spec.get('title')
            if (not isinstance(title, str) or not title.strip()
                    or len(title) > _MAX_LEARNED_TITLE_CHARS or not title.isprintable()):
                raise ValueError('new node title must be a short non-empty public string')
            title_reasons = content_reasons(title)
            if title_reasons:
                raise ValueError('unsafe learned title rejected: %s'
                                 % ', '.join(sorted(set(title_reasons))))
            if not isinstance(spec.get('guide'), str) or not spec['guide'].strip():
                raise ValueError('new node needs a neutral guide')
            if len(spec['guide'].encode('utf-8')) > MAX_LEARNED_GUIDE_BYTES:
                raise ValueError('learned guide exceeds %d bytes' % MAX_LEARNED_GUIDE_BYTES)
            if spec.get('source') is not None and not _is_id(spec.get('source')):
                raise ValueError('unsafe learned source path: %r' % (spec.get('source'),))
            if str(spec.get('source', '')).lower() in _RESERVED_NODE_FILES:
                raise ValueError('reserved learned source path: %r' % (spec.get('source'),))
            if spec.get('content') is not None and not isinstance(spec['content'], str):
                raise ValueError('learned source content must be text')
            if len(str(spec.get('content', '')).encode('utf-8')) > MAX_LEARNED_SOURCE_BYTES:
                raise ValueError('learned source exceeds byte size budget')
            if spec.get('executable'):
                if not isinstance(spec.get('content'), str) or not spec.get('source'):
                    raise ValueError('executable new node needs reviewed source content')
            elif (spec.get('source') is None) != (spec.get('content') is None):
                raise ValueError('passive learned source and content must be paired')
            unsafe = content_reasons(spec['guide'])
            if spec.get('content'):
                unsafe += content_reasons(spec['content'])
            if unsafe:
                raise ValueError('unsafe learned content rejected: %s' % ', '.join(sorted(set(unsafe))))
            for prepared in (False, True):
                descriptor = self._node_texts(spec, prepared)['node.json']
                actual_bytes = len(descriptor.encode('utf-8'))
                if actual_bytes > MAX_NODE_JSON_BYTES:
                    raise ValueError('learned node descriptor exceeds %d bytes: %d'
                                     % (MAX_NODE_JSON_BYTES, actual_bytes))
        tiers = candidate.get('tiers', ['standard', 'controlled'])
        if not tiers or set(tiers) - set(TIERS):
            raise ValueError('bad candidate tiers')
        if candidate.get('risk', 'none') not in ('none', 'local'):
            raise ValueError('learned candidates cannot declare external risk')
        if 'lite' in tiers and (candidate.get('risk', 'none') != 'none' or
                                any(n.get('executable') for n in new_nodes)):
            raise ValueError('lite candidate must be passive with risk none')
        if candidate.get('parent_gate') not in self._load()[2]:
            raise ValueError('unknown candidate parent gate')
        privacy = self.source_privacy_reasons(candidate)
        if privacy:
            raise ValueError('source privacy refused: ' + '; '.join(privacy))

    def propose(self, candidate):
        """Validate and freeze a candidate. No source files are written here."""
        self._check_candidate(candidate)
        canonical = dict(candidate)
        if 'new_nodes' in canonical:
            canonical['new_nodes'] = [self._normalise_new_node(spec)
                                      for spec in canonical['new_nodes']]
        content = {k: v for k, v in canonical.items() if k != 'candidate_hash'}
        candidate_hash = digest(content)
        target = candidate.get('target', 'learned')
        executable = any(n.get('executable') for n in candidate.get('new_nodes', []))
        if target != 'learned':
            kind, activatable, requirements = 'core', False, ['independent-review']
        elif executable:
            kind, activatable, requirements = 'learned', False, ['review', 'test']
        else:
            kind, activatable, requirements = 'learned', True, []
        proposal_hash = digest({'candidate_hash': candidate_hash, 'class': kind,
                                'content': content})
        if proposal_hash not in self._proposals:
            self._proposals[proposal_hash] = {
                'proposal_hash': proposal_hash, 'candidate_hash': candidate_hash,
                'class': kind, 'activatable': activatable, 'requirements': requirements,
                'content': _canonical(content),
            }
        record = self._proposals[proposal_hash]
        out = {k: record[k] for k in ('proposal_hash', 'candidate_hash', 'class',
                                      'activatable', 'requirements')}
        if kind == 'core':
            out['patch'] = 'Proposed core change (not applied): ' + _canonical(content)
            out['requires_independent_review'] = True
        return out

    def restore_proposal(self, candidate):
        """Reconstruct a hash-identical proposal from parent-persisted candidate content."""
        return self.propose(candidate)

    def _evidence_reasons(self, evidence, executable=False):
        reasons = []
        if not isinstance(evidence, dict):
            return ['evidence must be a dict']
        for flag in _REQUIRED_EVIDENCE_FLAGS:
            if evidence.get(flag) is not True:
                reasons.append('evidence flag %s not observed true' % flag)
        if not isinstance(evidence.get('validation_source'), str) or not evidence['validation_source'].strip():
            reasons.append('evidence validation_source missing')
        checks = evidence.get('checks')
        if not isinstance(checks, list) or not checks:
            reasons.append('evidence needs observed check ids')
        else:
            for check in checks:
                if not isinstance(check, dict) or check.get('verdict') != 'pass' or not check.get('source_tool_call_id'):
                    reasons.append('evidence check lacks pass verdict and source id')
                    break
        metrics = evidence.get('metrics')
        if not isinstance(metrics, dict):
            reasons.append('evidence needs measured before/after metrics')
        else:
            pairs = [('instruction_bytes_before', 'instruction_bytes_after'),
                     ('steps_before', 'steps_after')]
            improvements = 0
            size_regressions = []
            for before_key, after_key in pairs:
                before, after = metrics.get(before_key), metrics.get(after_key)
                if not isinstance(before, int) or not isinstance(after, int) or before < 0 or after < 0:
                    reasons.append('evidence metrics %s/%s not measured' % (before_key, after_key))
                elif after > before:
                    size_regressions.append('evidence shows regression in %s' % before_key)
                elif after < before:
                    improvements += 1
            quality = evidence.get('quality_facts')
            quality_ok = False
            if isinstance(quality, dict):
                keys = ('coverage_before', 'coverage_after', 'regression_count')
                if (all(type(quality.get(key)) is int and quality.get(key) >= 0 for key in keys)
                        and quality['coverage_after'] > quality['coverage_before']
                        and quality['regression_count'] == 0):
                    independent = evidence.get('independent_test')
                    if isinstance(independent, dict) and independent.get('reviewer'):
                        quality_ok = True
            if not quality_ok:
                reasons.extend(size_regressions)
            if not improvements and not quality_ok:
                reasons.append('evidence shows no measurable size or work reduction')
        if executable:
            if evidence.get('review_approved') is not True:
                reasons.append('executable source needs observed review')
            if evidence.get('test_passed') is not True:
                reasons.append('executable source needs observed test')
            ids = [c.get('source_tool_call_id') for c in checks or [] if isinstance(c, dict)]
            if len(set(i for i in ids if i)) < 2:
                reasons.append('executable source needs separate observed review and test ids')
        return sorted(set(reasons))

    def _activation_reasons(self, evidence, candidate_hash, executable=False):
        reasons = self._evidence_reasons(evidence, executable=executable)
        if not isinstance(evidence, dict):
            return reasons
        if evidence.get('candidate_hash') != candidate_hash:
            reasons.append('evidence is not bound to this candidate content hash')
        independent = evidence.get('independent_test')
        if not isinstance(independent, dict):
            reasons.append('independent test evidence missing')
        elif (independent.get('candidate_hash') != candidate_hash
              or independent.get('verdict') != 'pass'
              or not independent.get('source_tool_call_id')
              or not independent.get('reviewer')):
            reasons.append('independent test is not bound to candidate hash and observed source')
        for check in evidence.get('checks', []) or []:
            if isinstance(check, dict) and 'candidate_hash' in check \
                    and check['candidate_hash'] != candidate_hash:
                reasons.append('check is not bound to candidate hash')
                break
        return sorted(set(reasons))

    def _node_texts(self, spec, prepared=False):
        """Exact, frozen bytes for one learned node; shared by write and verify."""
        spec = self._normalise_new_node(spec)
        if not _is_id(spec.get('node_id')) or not spec['node_id'].startswith('learned-'):
            raise ValueError('unsafe learned node id')
        if spec.get('source') is not None and not _is_id(spec.get('source')):
            raise ValueError('unsafe learned source path: %r' % (spec.get('source'),))
        if str(spec.get('source', '')).lower() in _RESERVED_NODE_FILES:
            raise ValueError('reserved learned source path: %r' % (spec.get('source'),))
        if spec.get('source') and not isinstance(spec.get('content'), str):
            raise ValueError('learned source needs text content')
        unsafe = content_reasons(spec.get('guide')) + content_reasons(spec.get('content', ''))
        if unsafe:
            raise ValueError('unsafe learned content rejected: %s' % ', '.join(sorted(set(unsafe))))
        meta = {'node_id': spec['node_id'], 'title': spec['title'],
                'summary': 'Locally learned reusable guide.', 'version': 'v1',
                'kind': 'tool' if spec.get('executable') else 'guide',
                'executable': bool(spec.get('executable')),
                'source': [spec['source']] if spec.get('source') else [],
                'origin': 'local-learned', 'candidate_hash': digest(spec)}
        if prepared:
            meta['prepared'] = True
        descriptor = json.dumps(meta, indent=2) + '\n'
        if len(descriptor.encode('utf-8')) > MAX_NODE_JSON_BYTES:
            raise ValueError('learned node descriptor exceeds %d bytes'
                             % MAX_NODE_JSON_BYTES)
        texts = {'node.json': descriptor, 'guide.md': spec['guide'] + '\n'}
        if spec.get('source'):
            texts[spec['source']] = spec['content'] + '\n'
        return texts

    def _frozen_files(self, candidate, prepared=False):
        """All exact learned bytes for a proposal, including node material."""
        privacy = self.source_privacy_reasons(candidate)
        if privacy:
            raise ValueError('source privacy refused: ' + '; '.join(privacy))
        candidate_hash = digest({k: v for k, v in candidate.items() if k != 'candidate_hash'})
        workflow_id = 'learned-' + candidate_hash[:8]
        files = {}
        for spec in candidate.get('new_nodes', []):
            for name, text in self._node_texts(spec, prepared).items():
                files['nodes/%s/%s' % (spec['node_id'], name)] = text
        sequence = list(candidate['node_sequence'])
        for spec in candidate.get('new_nodes', []):
            if spec['node_id'] not in sequence:
                sequence.append(spec['node_id'])
        meta = {'workflow_id': workflow_id, 'title': candidate['title'],
                'summary': 'Locally learned reusable workflow.',
                'tiers': candidate.get('tiers', ['standard', 'controlled']),
                'risk': candidate.get('risk', 'none'),
                'start': '01-' + sequence[0],
                'learning': {'candidate_hash': candidate_hash,
                             'parent_gate': candidate['parent_gate'], 'version': 'v1'}}
        files['workflows/%s/workflow.json' % workflow_id] = json.dumps(meta, indent=2) + '\n'
        files['workflows/%s/summary.md' % workflow_id] = (
            '# ' + candidate['title'] + '\n\n'
            'Use when this node sequence covers the whole task and its checks.\n\n'
            '**Procedure:** ' + ' → '.join(sequence) + '.\n\n'
            '**Do not use unchanged:** if a requested outcome, prerequisite or constraint is missing.\n'
            'Main model assesses fit critically; rank is advice, not approval.\n')
        for index, node_id in enumerate(sequence):
            page_id = '%02d-%s' % (index + 1, node_id)
            nxt = ['%02d-%s' % (index + 2, sequence[index + 1])] if index + 1 < len(sequence) else []
            page = {'page_id': page_id, 'node_id': node_id, 'next': nxt}
            files['workflows/%s/%s.json' % (workflow_id, page_id)] = json.dumps(page, indent=2) + '\n'
        return candidate_hash, workflow_id, files

    def _verify_frozen(self, files):
        """Byte-for-byte compare of committed learned material; no trust in flags."""
        problems = []
        for rel, text in sorted(files.items()):
            path = self._path(*rel.split('/'))
            if not path.is_file() or path.is_symlink():
                problems.append('missing learned file %s' % rel)
            elif path.read_bytes() != text.encode('utf-8'):
                problems.append('content drift in %s' % rel)
        for folder in ('nodes', 'workflows'):
            base = self.root / folder
            prefixes = {rel.split('/')[1] for rel in files if rel.startswith(folder + '/')}
            for prefix in prefixes:
                target = base / prefix
                if not target.is_dir():
                    continue
                expected = {rel.split('/', 2)[2] for rel in files
                            if rel.startswith('%s/%s/' % (folder, prefix))}
                actual = {p.name for p in target.iterdir() if p.is_file() and not p.is_symlink()}
                if actual - expected:
                    problems.append('unexpected learned files in %s/%s' % (folder, prefix))
        return sorted(set(problems))

    def _learned_node_files(self, spec, prepared=False, staging=None):
        """Write one learned node inside nodes/learned-*, validating paths first."""
        texts = self._node_texts(spec, prepared)
        base = staging / 'nodes' if staging is not None else self.root / 'nodes'
        node_dir = base / spec['node_id']
        if staging is None and node_dir.exists():
            self._path('nodes', spec['node_id'], 'node.json')
            if self._read_json('nodes', spec['node_id'], 'node.json').get('candidate_hash') != digest(spec):
                raise ValueError('learned node id hash collision')
            return node_dir, False
        node_dir.mkdir(parents=True, exist_ok=False)
        for name, text in texts.items():
            target = (self._path('nodes', spec['node_id'], name)
                      if staging is None else node_dir / name)
            if target.is_symlink() or node_dir.is_symlink():
                raise ValueError('symlink in learned source write')
            if not _is_id(name):
                raise ValueError('unsafe learned source path: %r' % name)
            target.write_text(text, encoding='utf-8', newline='\n')
        return node_dir, True

    def _discard(self, paths):
        for path in reversed(paths):
            try:
                if path.is_dir() and not path.is_symlink():
                    shutil.rmtree(path)
                elif path.exists():
                    path.unlink()
            except OSError:
                pass

    def _prepare_refusal(self, candidate_hash, reasons):
        """Structured refusal: the caller can bind it to the proposed bytes."""
        return {'prepared': False, 'candidate_hash': candidate_hash,
                'node_paths': [], 'workflow_paths': [], 'executable': False,
                'idempotent': False,
                'reasons': sorted({str(reason) for reason in reasons if reason})}

    def prepare(self, proposal_hash):
        """Stage reviewed script source only; no workflow, routing or execution."""
        if proposal_hash not in self._proposals:
            raise ValueError('unknown proposal hash')
        record = self._proposals[proposal_hash]
        candidate = json.loads(record['content'])
        prepared_specs = list(candidate.get('new_nodes', []))
        executable_specs = [n for n in prepared_specs if n.get('executable')]
        if not executable_specs:
            return self._prepare_refusal(record['candidate_hash'],
                                         ['candidate has no executable source to prepare'])
        # Reserved names and other legacy path/content violations keep raising
        # ValueError from _frozen_files. Hash tampering is a structured refusal.
        _, _, files = self._frozen_files(candidate, prepared=True)
        content_hash = digest({k: v for k, v in candidate.items() if k != 'candidate_hash'})
        record_hash = digest({'candidate_hash': record['candidate_hash'],
                              'class': record['class'], 'content': candidate})
        if content_hash != record['candidate_hash'] or record_hash != proposal_hash:
            return self._prepare_refusal(
                record['candidate_hash'],
                ['proposal content is not bound to its recorded hashes'])
        node_files = {rel: text for rel, text in files.items() if rel.startswith('nodes/')}
        paths = ['nodes/%s' % spec['node_id'] for spec in prepared_specs]
        with self._activation_lock():
            # Exact byte-idempotence must win over the growth budget: an
            # unchanged retry commits nothing and must keep succeeding even
            # when the prepared nodes are already at capacity.
            try:
                drift = self._verify_frozen(node_files)
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                return self._prepare_refusal(record['candidate_hash'], [str(exc)])
            if not drift:
                return {'prepared': True, 'candidate_hash': record['candidate_hash'],
                        'node_paths': paths, 'workflow_paths': [], 'executable': False,
                        'idempotent': True, 'reasons': []}
            # Partial commits are refused below, so only dirs that would be
            # created count against growth; already-exact material does not.
            pending = [spec for spec in prepared_specs
                       if not (self.root / 'nodes' / spec['node_id']).exists()]
            prepared_count = sum(bool(n['meta'].get('prepared')) for n in self._load()[1].values())
            if prepared_count + len(pending) > MAX_PREPARED_NODES:
                return self._prepare_refusal(record['candidate_hash'],
                                             ['prepared node budget exhausted'])
            # Drift means the exact candidate is not already committed. Never
            # merge into or overwrite a directory that another candidate owns.
            conflicts = []
            try:
                for spec in prepared_specs:
                    final = self._path('nodes', spec['node_id'])
                    if final.exists() or final.is_symlink():
                        conflicts.append(
                            'existing learned node conflicts with prepared candidate: %s'
                            % spec['node_id'])
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                return self._prepare_refusal(record['candidate_hash'], [str(exc)])
            if conflicts:
                return self._prepare_refusal(record['candidate_hash'], conflicts + drift)
            short = digest(record['content'])[:12]
            staging = self.root / ('learned-stage-' + short)
            committed = []
            try:
                staging.mkdir(parents=True, exist_ok=False)
                for spec in prepared_specs:
                    self._learned_node_files(spec, prepared=True, staging=staging)
                for spec in prepared_specs:
                    final = self._path('nodes', spec['node_id'])
                    if final.exists() or final.is_symlink():
                        raise ValueError('learned node appeared during prepare: %s'
                                         % spec['node_id'])
                    os.replace(staging / 'nodes' / spec['node_id'], final)
                    committed.append(final)
                exact = self._verify_frozen(node_files)
                if exact:
                    raise ValueError('prepared source verification failed: %s'
                                     % '; '.join(exact))
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                # Only directories this call committed are ours to remove;
                # any pre-existing material must remain untouched.
                self._discard(committed)
                return self._prepare_refusal(record['candidate_hash'], [str(exc)])
            finally:
                self._discard([staging])
        return {'prepared': True, 'candidate_hash': record['candidate_hash'],
                'node_paths': paths, 'workflow_paths': [], 'executable': False,
                'idempotent': False,
                'reasons': ['source staged only; executable promotion requires independent review']}

    def activate(self, proposal_hash, evidence):
        """Activate a learned candidate only with parent-validated evidence.

        Evidence provenance is owned by the parent integration; the engine only
        checks its shape and binding. It never certifies or executes content.
        Content hashes bind the exact proposed guide/script bytes.
        """
        if proposal_hash not in self._proposals:
            raise ValueError('unknown proposal hash')
        record = self._proposals[proposal_hash]
        if record['class'] == 'core':
            return {'activated': False, 'candidate_hash': record['candidate_hash'],
                    'reasons': ['core changes require independent review; never self-applied']}
        candidate = json.loads(record['content'])
        executable = any(n.get('executable') for n in candidate.get('new_nodes', []))
        reasons = self._activation_reasons(evidence, record['candidate_hash'], executable=executable)
        if executable:
            reasons.append('executable source cannot be autoactivated from this learning path')
        if reasons:
            return {'activated': False, 'candidate_hash': record['candidate_hash'],
                    'reasons': sorted(set(reasons))}
        candidate_hash, workflow_id, files = self._frozen_files(candidate)
        node_paths = ['nodes/%s' % n['node_id'] for n in candidate.get('new_nodes', [])]
        workflow_paths = ['workflows/%s' % workflow_id]
        with self._activation_lock():
            # Recompute inside the lock: bytes may have changed while waiting.
            drift = self._reused_node_drift(candidate)
            if drift:
                return {'activated': False, 'candidate_hash': candidate_hash,
                        'reasons': drift}
            workflow_dir = self.root / 'workflows' / workflow_id
            for spec in candidate.get('new_nodes', []):
                existing = self._path('nodes', spec['node_id'])
                if existing.exists():
                    node_files = {rel:text for rel,text in files.items() if rel.startswith('nodes/' + spec['node_id'] + '/')}
                    drift = self._verify_frozen(node_files)
                    if drift:
                        return {'activated': False, 'candidate_hash': candidate_hash, 'reasons': drift}
            if workflow_dir.exists():
                drift = self._verify_frozen(files)
                if not drift:
                    return {'activated': True, 'candidate_hash': candidate_hash,
                            'workflow_id': workflow_id, 'idempotent': True,
                            'node_paths': node_paths, 'workflow_paths': workflow_paths}
                missing_nodes = [n for n in candidate.get('new_nodes', [])
                                 if not (self.root / 'nodes' / n['node_id']).exists()]
                if missing_nodes:
                    short = candidate_hash[:12]
                    staging = self.root / ('learned-stage-' + short)
                    try:
                        staging.mkdir(parents=True, exist_ok=False)
                        for spec in missing_nodes:
                            self._learned_node_files(spec, staging=staging)
                        for spec in missing_nodes:
                            os.replace(staging / 'nodes' / spec['node_id'],
                                       self.root / 'nodes' / spec['node_id'])
                    except OSError:
                        pass
                    finally:
                        self._discard([staging])
                return {'activated': False, 'candidate_hash': candidate_hash,
                        'reasons': sorted(set(['concurrent activation conflict'] + drift))}
            if len(list((self.root / 'workflows').glob('learned-*'))) >= MAX_LEARNED_WORKFLOWS:
                return {'activated': False, 'candidate_hash': candidate_hash,
                        'reasons': ['learned workflow budget exhausted']}
            short = candidate_hash[:12]
            # Last check before the first write; reused bytes must still match.
            drift = self._reused_node_drift(candidate)
            if drift:
                return {'activated': False, 'candidate_hash': candidate_hash,
                        'reasons': drift}
            staging = self.root / ('learned-stage-' + short)
            committed = []
            try:
                staging.mkdir(parents=True, exist_ok=False)
                for spec in candidate.get('new_nodes', []):
                    self._learned_node_files(spec, staging=staging)
                staged_workflow = staging / 'workflows' / workflow_id
                staged_workflow.mkdir(parents=True, exist_ok=False)
                for rel, text in files.items():
                    if not rel.startswith('workflows/'):
                        continue
                    name = rel.split('/', 2)[2]
                    if not _is_id(name):
                        raise ValueError('unsafe learned path: %r' % name)
                    (staged_workflow / name).write_text(text, encoding='utf-8', newline='\n')
                if workflow_dir.exists():
                    # A non-cooperating writer may have committed a blueprint
                    # referencing our staged nodes. Keep its source intact and
                    # commit only missing exact material, never delete its files.
                    referenced = set()
                    for page in workflow_dir.glob('*.json'):
                        try:
                            referenced.add(json.loads(page.read_text(encoding='utf-8')).get('node_id'))
                        except (OSError, json.JSONDecodeError):
                            continue
                    for spec in candidate.get('new_nodes', []):
                        target = self._path('nodes', spec['node_id'])
                        if spec['node_id'] in referenced and not target.exists():
                            os.replace(staging / 'nodes' / spec['node_id'], target)
                    return {'activated': False, 'candidate_hash': candidate_hash,
                            'reasons': ['concurrent activation conflict; other workflow preserved']}
                for spec in candidate.get('new_nodes', []):
                    target = self.root / 'nodes' / spec['node_id']
                    if not target.exists():
                        os.replace(staging / 'nodes' / spec['node_id'], target)
                        committed.append(target)
                os.replace(staged_workflow, workflow_dir)
                committed.append(workflow_dir)
                report = self.validate()
                if not report['valid']:
                    raise ValueError('learned candidate failed validation: %s' % report['errors'][:2])
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                # Remove our failed blueprint first: its own node references
                # must not protect unreachable nodes from rollback.
                if workflow_dir in committed:
                    self._discard([workflow_dir])
                    committed.remove(workflow_dir)
                referenced = set()
                for entry in (self.root / 'workflows').glob('learned-*'):
                    if entry.is_dir():
                        for page in entry.glob('*.json'):
                            try:
                                referenced.add(json.loads(page.read_text(encoding='utf-8')).get('node_id'))
                            except (OSError, json.JSONDecodeError):
                                continue
                for path in reversed(committed):
                    if path.name in referenced:
                        continue
                    self._discard([path])
                return {'activated': False, 'candidate_hash': candidate_hash,
                        'reasons': [str(exc)]}
            finally:
                self._discard([staging])
        return {'activated': True, 'candidate_hash': candidate_hash,
                'workflow_id': workflow_id, 'idempotent': False,
                'node_paths': node_paths, 'workflow_paths': workflow_paths}

    def reflect(self, fit, evidence=None):
        """Neutral deterministic fit assessment; evidence is parent-supplied."""
        if not isinstance(fit, dict):
            raise ValueError('fit must be a dict')
        reasons = self._evidence_reasons(evidence)
        action = fit.get('action', 'keep')
        if action == 'keep':
            reasons = [r for r in reasons if r != 'evidence shows no measurable size or work reduction']
        if reasons:
            return {'verdict': 'insufficient-evidence', 'reasons': reasons}
        if action == 'core-proposal' or fit.get('target') == 'core':
            return {'verdict': 'core-proposal', 'requires_independent_review': True,
                    'reasons': ['core changes are proposed for independent review, not self-applied']}
        if action == 'create-child' and isinstance(fit.get('node_sequence'), list):
            candidate = self.materialize(fit['node_sequence'], fit.get('title', 'Learned child'),
                                         fit.get('parent_gate', 'general'))
            proposal = self.propose(candidate)
            return {'verdict': 'create-child', 'candidate_hash': proposal['candidate_hash'],
                    'proposal_hash': proposal['proposal_hash'],
                    'requires_parent_evidence': True}
        if action not in ('keep', 'improve', 'create-child', 'core-proposal', 'insufficient-evidence'):
            action = 'keep'
        return {'verdict': action, 'reasons': []}


__all__ = ['Catalog', 'digest', 'SCHEMA', 'FAMILIES', 'TIERS',
           'MAX_GATE_FANOUT', 'MAX_PAGE_FANOUT', 'MAX_PAGE_DEPTH', 'MAX_GATE_DEPTH',
           'MAX_PAGE_BYTES', 'MAX_GATE_BYTES', 'MAX_GUIDE_BYTES', 'MAX_LEARNED_STEPS']

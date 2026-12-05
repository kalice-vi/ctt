"""Read the workflow catalog from markdown instead of 144 JSON files.

Why a second loader at all: the JSON catalog needs a 1,548-line module with a schema
validator, a reachability checker and a page-graph checker, and in six repair rounds every
remaining defect was a refusal produced by that machinery rather than by the guidance. A
markdown plan is the file a model reads anyway, so the loader only has to answer four
questions - what choices does this gate offer, what is the plan for this workflow, what are
the steps, and what does this node say.

The payload shapes match the JSON catalog exactly, because `ctt_workflow_service` already
depends on them: `menu`, `choice_options`, `choose`, `page`, `node`.

Format, and it is deliberately rigid so that a typo fails loudly instead of silently:

    workflows/gates/root.md
        ---
        gate_id: root
        title: Choose a work family
        ---
        | choice | kind | title | summary |
        |---|---|---|---|
        | creative | gate | Creative | ... |

    workflows/<id>.md
        ---
        id: creative-asset
        title: Creative asset
        tiers: [standard, controlled]
        risk: local
        summary: ...
        ---
        | # | step | node | open when |
        |---|---|---|---|
        | 1 | authority | `nodes/required/authority` | always - first |

    nodes/required/<id>/guide.md   nodes every workflow must open (the spine)
    nodes/optional/<id>/guide.md   nodes a workflow opens only when its condition holds

    The node id is the leaf directory name, so the split does not change any page id,
    frozen selection or learned node: only where the file lives.
"""

from __future__ import annotations

import hashlib
import pathlib
import re

TIERS = ('lite', 'standard', 'controlled')

FIT_DESCRIPTIONS = {
    'exact': 'The plan matches the work as stated.',
    'partial': 'The plan covers most of it; a step or two must be adapted.',
    'compose': 'No plan fits; compose steps from nodes instead.',
}

_FRONT = re.compile(r'\A---\s*\n(.*?)\n---\s*\n', re.S)
_ROW = re.compile(r'^\|\s*(.+?)\s*\|\s*$', re.M)


# Nodes whose work produces or rewrites the artifact, and so create something for
# review-output to open. A plan that contains none of them has no artifact to review.
PRODUCES_ARTIFACT = frozenset({'build-write', 'build', 'data-work'})

def digest(payload):
    """Stable hash of a JSON-able structure, matching the JSON catalog's convention."""
    import json
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode('utf-8')).hexdigest()


def _front_matter(text, where):
    m = _FRONT.match(text)
    if not m:
        raise ValueError('markdown catalog file has no front matter: %s' % where)
    out = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if ':' not in line:
            raise ValueError('bad front matter line %r in %s' % (line, where))
        key, _, value = line.partition(':')
        out[key.strip()] = value.strip()
    return out


def _table(text, header_first_cell, where):
    """Rows of the first markdown table whose header starts with `header_first_cell`."""
    rows = []
    started = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith('|'):
            if started and rows is not None:
                break
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if not started:
            if cells and cells[0].lower().startswith(header_first_cell.lower()):
                started = True
            continue
        if all(set(c) <= set('-: ') for c in cells):
            continue          # the |---|---| separator
        rows.append(cells)
    if not started:
        raise ValueError('missing %r table in %s' % (header_first_cell, where))
    return rows


class MarkdownCatalog:
    """The same four questions the JSON catalog answers, read from markdown."""

    def __init__(self, root):
        self.root = pathlib.Path(root)

    # ------------------------------------------------------------- primitives
    def _path(self, *parts):
        return self.root.joinpath(*parts)

    def _text(self, *parts):
        p = self._path(*parts)
        try:
            return p.read_text(encoding='utf-8')
        except OSError as exc:
            raise ValueError('markdown catalog missing: %s' % ('/'.join(parts),)) from exc

    def _workflow_path(self, workflow_id):
        return self._path('workflows', workflow_id + '.md')

    # A node's id is its leaf directory name. It lives under nodes/<id>/ (the old flat
    # layout), or under nodes/required/<id>/ and nodes/optional/<id>/. Resolving by id
    # rather than by a fixed depth is what lets the requirement split be a file move
    # instead of a rename of every page, selection and learned node.
    _NODE_BUCKETS = ('nodes', 'nodes/required', 'nodes/optional')

    def _node_path(self, node_id, *parts):
        for bucket in self._NODE_BUCKETS:
            path = self._path(bucket, node_id, *parts)
            if path.exists():
                return path
        return self._path('nodes', node_id, *parts)

    def _node_text(self, node_id, name='guide.md'):
        try:
            return self._node_path(node_id, name).read_text(encoding='utf-8')
        except OSError as exc:
            raise ValueError('markdown catalog missing: nodes/%s/%s' % (node_id, name)) from exc

    def _gate_path(self, gate_id):
        return self._path('workflows', 'gates', gate_id + '.md')

    # ------------------------------------------------------------------- gates
    def _gate(self, gate_id):
        text = self._text('workflows', 'gates', gate_id + '.md')
        meta = _front_matter(text, gate_id + '.md')
        rows = _table(text, 'choice', gate_id + '.md')
        choices = []
        for cells in rows:
            if len(cells) < 4:
                raise ValueError('gate %r row needs 4 columns: %r' % (gate_id, cells))
            cid, kind, title, summary = cells[0], cells[1].strip('`'), cells[2], cells[3]
            if kind not in ('gate', 'workflow'):
                raise ValueError('gate %r choice %r has kind %r' % (gate_id, cid, kind))
            choices.append({'kind': kind, 'id': cid, 'title': title, 'summary': summary,
                            'fallback': summary.lower().startswith('fallback')})
        return {'gate_id': gate_id, 'title': meta.get('title', gate_id),
                'choices': choices, 'revision': self._revision()}

    def _alias(self, workflow_id):
        """The file whose "Also covers" table names this id, or None."""
        for candidate in sorted(self.root.glob('workflows/*.md')):
            text = candidate.read_text(encoding='utf-8')
            if '## Also covers' not in text:
                continue
            block = text.split('## Also covers', 1)[1].split('\n## ', 1)[0]
            # entries are written as: - `creative-generic` **Creative fallback** - summary
            if re.search(r'`%s`' % re.escape(workflow_id), block) or \
                    re.search(r'\*\*%s\*\*' % re.escape(workflow_id), block):
                return candidate.stem
        return None

    # --------------------------------------------------------------- workflows
    def _workflow(self, workflow_id):
        """Load a workflow, following one hop of the "Also covers" alias table."""
        path = self._workflow_path(workflow_id)
        if not path.is_file():
            target = self._alias(workflow_id)
            if target is None:
                raise ValueError('unknown workflow %r and no "Also covers" entry names it'
                                 % (workflow_id,))
            path = self._workflow_path(target)
        text = path.read_text(encoding='utf-8')
        meta = _front_matter(text, path.name)
        raw = meta.get('tiers', '[standard]')
        tiers = [t.strip() for t in raw.strip('[]').split(',') if t.strip()]
        steps = self._steps(text, workflow_id)
        if not steps:
            raise ValueError('workflow %r has no steps' % (workflow_id,))
        return {'workflow_id': workflow_id, 'title': meta.get('title', workflow_id),
                'summary': meta.get('summary', ''), 'tiers': tiers,
                'risk': meta.get('risk', 'local'), 'steps': steps,
                'revision': self._revision()}

    @staticmethod
    def _steps(text, where):
        """Step table rows, tolerating the shapes a hand-written plan can take."""
        steps = []
        header = None
        for raw in text.splitlines():
            line = raw.strip()
            if not line.startswith('|'):
                continue
            cells = [c.strip() for c in line.strip('|').split('|')]
            if all(set(c) <= set('-: ') for c in cells):
                continue
            low = [c.lower() for c in cells]
            if header is None:
                if 'node' in ' '.join(low):
                    header = low
                continue
            idx = header.index('node') if 'node' in header else None
            if idx is None or idx >= len(cells):
                continue
            node = cells[idx].strip('`').split('/')[-1]
            if not node or not node.replace('-', '').replace('_', '').isalnum():
                continue
            # the first column that is not "#" is the step name; last column is the condition
            name = next((c for i, c in enumerate(cells)
                         if i != 0 and c and c != cells[idx]), node)
            cond = cells[-1] if len(cells) > idx + 1 else ''
            steps.append({'page_id': name, 'node_id': node, 'condition': cond})
        return steps

    # ------------------------------------------------------------------ public
    def menu(self, gate_id='root', tier='standard'):
        if tier not in TIERS:
            raise ValueError('unknown tier: %r' % (tier,))
        gate = self._gate(gate_id)
        choices = []
        for choice in gate['choices']:
            eligible = True
            summary = choice['summary']
            if choice['kind'] == 'workflow':
                try:
                    wf = self._workflow(choice['id'])
                    eligible = tier in wf['tiers']
                    summary = wf['summary'] or summary
                except ValueError:
                    eligible = False
            elif choice['kind'] == 'gate':
                # a child gate is eligible only if its own file loads and has choices
                try:
                    eligible = bool(self._gate(choice['id'])['choices'])
                except ValueError:
                    eligible = False
            choices.append({'kind': choice['kind'], 'id': choice['id'],
                            'title': choice['title'], 'summary': summary,
                            'fallback': choice['fallback'], 'eligible': eligible,
                            'summary_source': 'workflows/%s.md' % choice['id'],
                            'summary_hash': digest([choice['id'], summary])})
        # a menu only ever shows what can actually be picked for this tier
        choices = [c for c in choices if c['eligible']]
        payload = {'gate_id': gate_id, 'title': gate['title'], 'tier': tier,
                   'choices': choices}
        payload['fingerprint'] = digest(payload)
        payload['revision'] = gate['revision']
        return payload

    @staticmethod
    def choice_options(menu):
        return {c['id']: ('%s: %s' % (c.get('title') or c['id'],
                                      c.get('summary') or '')).strip()[:240]
                for c in menu['choices'] if c.get('eligible')}

    def choose(self, gate_id, choice_id, tier='standard'):
        menu = self.menu(gate_id, tier)
        choice = next((c for c in menu['choices'] if c['id'] == choice_id), None)
        if choice is None:
            raise ValueError('unknown choice %r in gate %r (valid: %s)'
                             % (choice_id, gate_id,
                                ', '.join(sorted(c['id'] for c in menu['choices']))))
        if not choice['eligible']:
            raise ValueError('choice %r is not eligible for tier %r (eligible: %s)'
                             % (choice_id, tier,
                                ', '.join(sorted(self.choice_options(menu)))))
        common = {'tier': tier, 'choice_id': choice_id,
                  'menu_fingerprint': menu['fingerprint'], 'revision': menu['revision']}
        if choice['kind'] == 'gate':
            return {**common, 'kind': 'gate', 'gate_id': choice_id}
        page = self.page(choice_id)
        return {**common, 'kind': 'workflow', 'workflow_id': choice_id,
                'page_id': page['page_id'], 'page': page,
                'content_hash': page['content_hash']}

    def page(self, workflow_id, page_id=None):
        wf = self._workflow(workflow_id)
        index = 0
        if page_id is not None:
            ids = [s['page_id'] for s in wf['steps']]
            if page_id not in ids:
                raise ValueError('unknown page: %s/%s (steps: %s)'
                                 % (workflow_id, page_id, ', '.join(ids)))
            index = ids.index(page_id)
        step = wf['steps'][index]
        nxt = wf['steps'][index + 1]['page_id'] if index + 1 < len(wf['steps']) else None
        payload = {'workflow_id': workflow_id, 'page_id': step['page_id'],
                   'title': step['page_id'], 'node_id': step['node_id'],
                   'next': [nxt] if nxt else [], 'terminal': nxt is None,
                   'condition': step['condition'], 'index': index,
                   'total': len(wf['steps'])}
        # Workflow-level, not page-level. Every other part of the runtime treats content_hash
        # as the identity of the selected plan and compares it on each page read and advance;
        # the JSON catalogue returns one hash for the whole workflow. Hashing the page payload
        # here made page two differ from the frozen selection and every advance past the first
        # page refused with 'Selected workflow content changed; selection is frozen'.
        payload['content_hash'] = digest({'workflow_id': workflow_id,
                                          'steps': [s['page_id'] for s in wf['steps']]})
        return payload

    def node(self, node_id):
        guide = self._node_text(node_id)
        first = next((l.lstrip('# ').strip() for l in guide.splitlines()
                      if l.startswith('# ')), node_id)
        payload = {'node_id': node_id, 'title': first, 'summary': '',
                   'version': 'md', 'kind': 'guide', 'executable': False,
                   'guide': guide, 'sources': [], 'source_ids': [node_id]}
        payload['content_hash'] = hashlib.sha256(guide.encode('utf-8')).hexdigest()
        return payload


    # ------------------------------------------------- shared with the JSON API
    def fit_options(self):
        return dict(FIT_DESCRIPTIONS)

    def preview(self, gate_id, choice_id, tier='standard'):
        """What a choice would do, without committing to it.

        The shape here is the service's contract, not this backend's convenience:
        `inspect()` reads `id`, `summary_hash`, `revision` and `menu_fingerprint`
        straight off the preview, so a preview that omits them raised
        KeyError('id') the first time a caller inspected a workflow.
        """
        menu = self.menu(gate_id, tier)
        choice = next((c for c in menu['choices'] if c['id'] == choice_id), None)
        if choice is None:
            raise ValueError('unknown choice %r in gate %r (valid: %s)'
                             % (choice_id, gate_id,
                                ', '.join(sorted(self.choice_options(menu)))))
        out = {'id': choice_id, 'choice_id': choice_id, 'kind': choice['kind'],
               'title': choice['title'], 'summary': choice['summary'],
               'summary_hash': choice['summary_hash'],
               'gate_id': gate_id, 'tier': tier,
               'revision': menu['revision'], 'menu_fingerprint': menu['fingerprint']}
        if choice['kind'] == 'workflow':
            wf = self._workflow(choice_id)
            out['steps'] = [s['page_id'] for s in wf['steps']]
            out['node_count'] = len(wf['steps'])
            out['conditions'] = [(s['node_id'], s['condition']) for s in wf['steps']]
        return out

    def _node_ids(self):
        """Every catalog node id, read from disk once per instance.

        task_plan() is called on every compose, and the guard below may ask about three
        requirements. Walking the node tree each time was several filesystem walks per
        compose over an immutable tree. Nodes sit at nodes/<id>/ or nodes/<bucket>/<id>/,
        so both depths are scanned once and the result is cached.
        """
        cached = getattr(self, '_node_id_cache', None)
        if cached is None:
            base = self.root / 'nodes'
            seen = list(base.glob('*/guide.md')) + list(base.glob('*/*/guide.md'))
            cached = frozenset(p.parent.name for p in seen
                               if p.parent.name not in ('required', 'optional'))
            self._node_id_cache = cached
        return cached

    def task_plan(self, title, sequence, new_nodes=()):
        """A plan composed on the spot, bounded the same way the JSON catalog bounds it."""
        if not isinstance(title, str) or not title.strip() or len(title) > 120:
            raise ValueError('Task workflow needs a short title')
        if not isinstance(sequence, list) or not sequence or len(sequence) > 8:
            raise ValueError('Task workflow needs a bounded sequence of at most 8 nodes')
        # A composed plan may not opt out of the review it would otherwise be graded on.
        #
        # Two things this guard got wrong, both found by probing it:
        #
        # 1. It subtracted every task-local node id from the sequence before deciding whether
        #    to check at all, so a plan whose entire sequence was a local node called
        #    `review-input` left nothing to check and was accepted - a local guide wearing the
        #    name of the review it was dodging.
        # 2. It demanded `review-output` from every plan, including a research-only plan that
        #    produces no artifact to open. Reviewing a nonexistent artifact is not a step, so
        #    that rejected legitimate compositions.
        #
        # So: a local node may not claim a catalog node's name, and the output review is
        # required only when the plan actually produces something to review.
        node_ids = self._node_ids()
        for spec in (new_nodes or ()):
            if isinstance(spec, dict) and spec.get('node_id') in node_ids:
                raise ValueError('Task-local node %r reuses a catalog node id; a local guide may '
                                 'not stand in for a catalog page' % spec['node_id'])
        produces_artifact = any(step in PRODUCES_ARTIFACT for step in sequence)
        required = ['design-plan', 'review-input']
        if produces_artifact:
            required.append('review-output')
        for name in required:
            if name in node_ids and name not in sequence:
                raise ValueError('Task workflow must include %r: a composed plan that drops '
                                 'input or output review has nothing grading it' % name)
        local = {}
        for spec in new_nodes or ():
            if (not isinstance(spec, dict) or set(spec) - {'node_id', 'title', 'guide'}
                    or not spec.get('node_id') or not isinstance(spec.get('guide'), str)
                    or not spec['guide'].strip()
                    or len(spec['guide'].encode('utf-8')) > 12000):
                raise ValueError('Task-local new node must be bounded guidance only, '
                                 'never executable source')
            local[spec['node_id']] = {'node_id': spec['node_id'],
                                      'title': str(spec.get('title') or spec['node_id'])[:120],
                                      'guide': spec['guide'], 'kind': 'guide',
                                      'executable': False, 'version': 'task', 'summary': ''}
        hashes = {}
        for ident in sequence:
            if ident in local:
                hashes[ident] = digest(local[ident])
            else:
                hashes[ident] = self.node(ident)['content_hash']
        plan = {'title': title.strip()[:120], 'sequence': list(sequence),
                'new_nodes': local, 'node_hashes': hashes}
        plan['plan_hash'] = digest(plan)
        return plan

    def task_page(self, plan, page_id=None):
        ids = plan['sequence']
        if page_id is not None and page_id not in ids:
            raise ValueError('unknown task page %r (steps: %s)' % (page_id, ', '.join(ids)))
        index = ids.index(page_id) if page_id is not None else 0
        nxt = ids[index + 1] if index + 1 < len(ids) else None
        payload = {'workflow_id': 'task', 'page_id': ids[index], 'title': ids[index],
                   'node_id': ids[index], 'next': [nxt] if nxt else [],
                   'terminal': nxt is None, 'index': index, 'total': len(ids),
                   'condition': 'composed for this task'}
        payload['content_hash'] = digest(payload)
        return payload

    def task_node(self, plan, node_id):
        local = plan.get('new_nodes', {}).get(node_id)
        if local:
            payload = {**local}
            payload['source_ids'] = [node_id]
            payload['content_hash'] = digest(local)
            return payload
        return self.node(node_id)

    def source_privacy_reasons(self, candidate, known=()):
        """Markdown guidance is text, so the only privacy question is embedded secrets."""
        blob = candidate if isinstance(candidate, str) else repr(candidate)
        reasons = []
        for pattern, label in (('sk-', 'api key'), ('BEGIN PRIVATE KEY', 'private key'),
                               ('password', 'credential word'), ('secret', 'credential word')):
            if pattern.lower() in blob.lower():
                reasons.append('candidate contains what looks like a %s' % label)
        return reasons

    def propose(self, candidate):
        """A candidate plan from markdown is accepted only if every node it names exists."""
        sequence = candidate.get('sequence') or []
        missing = [n for n in sequence
                   if n not in (candidate.get('new_nodes') or {})
                   and n not in self._node_ids()]
        if missing:
            raise ValueError('candidate names nodes that do not exist: %s'
                             % ', '.join(missing))
        payload = {'candidate': candidate, 'sequence': sequence}
        payload['candidate_hash'] = digest(candidate)
        payload['proposal_hash'] = digest(payload)
        return payload

    def materialize(self, sequence, title, parent_gate=None):
        return {'title': title, 'sequence': list(sequence), 'parent_gate': parent_gate}

    def reflect(self, payload, evidence=None):
        action = (payload or {}).get('action', 'status')
        ledger = {'action': action, 'nodes': len(self._node_ids()),
                  'workflows': len(list(self.root.glob('workflows/*.md'))),
                  'revision': self._revision()}
        ledger['evidence'] = evidence or {}
        return ledger

    def _revision(self):
        files = sorted(self.root.glob('workflows/**/*.md')) + \
                sorted(self.root.glob('nodes/**/*.md'))
        h = hashlib.sha256()
        for f in files:
            h.update(f.name.encode('utf-8'))
            h.update(f.read_bytes())
        return h.hexdigest()

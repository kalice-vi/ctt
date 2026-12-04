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
        | 1 | authority | `nodes/authority` | always - first |

    nodes/<id>/guide.md      the guide text, unchanged
"""

from __future__ import annotations

import hashlib
import pathlib
import re

TIERS = ('lite', 'standard', 'controlled')

_FRONT = re.compile(r'\A---\s*\n(.*?)\n---\s*\n', re.S)
_ROW = re.compile(r'^\|\s*(.+?)\s*\|\s*$', re.M)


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
        """Load a workflow, following one hop of the "Also covers" alias table.

        Collapsing 22 near-identical plans into 6 leaves gate choices pointing at files that
        no longer exist. Each survivor lists the entries it absorbed, so an alias resolves to
        the plan that actually serves it instead of a dead menu entry.
        """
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
        steps = []
        for cells in _table(text, '#', workflow_id + '.md'):
            if len(cells) < 4:
                raise ValueError('workflow %r step row needs 4 columns: %r'
                                 % (workflow_id, cells))
            node = cells[2].strip('`').split('/')[-1]
            steps.append({'page_id': cells[1], 'node_id': node, 'condition': cells[3]})
        if not steps:
            raise ValueError('workflow %r has no steps' % (workflow_id,))
        return {'workflow_id': workflow_id, 'title': meta.get('title', workflow_id),
                'summary': meta.get('summary', ''), 'tiers': tiers,
                'risk': meta.get('risk', 'local'), 'steps': steps,
                'revision': self._revision()}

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
        payload['content_hash'] = digest(payload)
        return payload

    def node(self, node_id):
        guide = self._text('nodes', node_id, 'guide.md')
        first = next((l.lstrip('# ').strip() for l in guide.splitlines()
                      if l.startswith('# ')), node_id)
        payload = {'node_id': node_id, 'title': first, 'summary': '',
                   'version': 'md', 'kind': 'guide', 'executable': False,
                   'guide': guide, 'sources': [], 'source_ids': [node_id]}
        payload['content_hash'] = hashlib.sha256(guide.encode('utf-8')).hexdigest()
        return payload

    def _revision(self):
        files = sorted(self.root.glob('workflows/**/*.md')) + \
                sorted(self.root.glob('nodes/**/*.md'))
        h = hashlib.sha256()
        for f in files:
            h.update(f.name.encode('utf-8'))
            h.update(f.read_bytes())
        return h.hexdigest()[:16]

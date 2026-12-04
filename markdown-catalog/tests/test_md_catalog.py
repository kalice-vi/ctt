"""Behaviour + parity tests for the Markdown catalog prototype.

The point of the prototype is that a Markdown tree serves the *same* menus, pages and
guides as the JSON tree, so parity is asserted against the real plugin data rather than
against hand-written fixtures.
"""

import json
import os
import pathlib
import re

import pytest

from ctt_workflows_md import MarkdownCatalog

PLUGIN = pathlib.Path(os.environ.get('CTT_PLUGIN_DIR', '')) if os.environ.get('CTT_PLUGIN_DIR') else None
ROOT = pathlib.Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(
    PLUGIN is None or not PLUGIN.is_dir(), reason='set CTT_PLUGIN_DIR to the plugin dir')


@pytest.fixture(scope='module')
def catalog():
    return MarkdownCatalog(ROOT)


def _gate_ids():
    return sorted(p.stem for p in (ROOT / 'workflows/gates').glob('*.md'))


# ------------------------------------------------------------------ structure
def test_every_gate_choice_resolves(catalog):
    problems = []
    for gate in _gate_ids():
        for choice in catalog.menu(gate, 'standard')['choices']:
            if not choice['eligible']:
                problems.append((gate, choice['id'], 'ineligible'))
                continue
            try:
                result = catalog.choose(gate, choice['id'], 'standard')
                if result['kind'] == 'workflow':
                    page = catalog.page(result['workflow_id'])
                    catalog.node(page['node_id'])
            except Exception as exc:                       # noqa: BLE001 - report all
                problems.append((gate, choice['id'], str(exc)))
    assert problems == []


def test_aliases_point_at_existing_workflows(catalog):
    for gate in _gate_ids():
        for choice in catalog.menu(gate, 'standard')['choices']:
            if choice['kind'] != 'workflow':
                continue
            if (ROOT / 'workflows' / (choice['id'] + '.md')).is_file():
                continue
            target = catalog._alias(choice['id'])
            assert target, 'no alias for %s' % choice['id']
            assert (ROOT / 'workflows' / (target + '.md')).is_file()


def test_unknown_workflow_raises(catalog):
    with pytest.raises(ValueError):
        catalog._workflow('no-such-workflow')


# --------------------------------------------------------------------- parity
def _json_menus():
    for path in sorted((PLUGIN / 'workflows/gates').glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        yield data['gate_id'], [c['id'] for c in data['choices']]


def test_menu_ids_match_json(catalog):
    for gate, ids in _json_menus():
        assert [c['id'] for c in catalog.menu(gate, 'standard')['choices']] == ids


def test_menu_hides_ineligible_choices(catalog):
    for gate in _gate_ids():
        assert all(c['eligible'] for c in catalog.menu(gate, 'standard')['choices'])


def test_page_sequences_match_json(catalog):
    for path in sorted((PLUGIN / 'workflows').glob('*.json')):
        if path.stem not in {p.stem for p in (ROOT / 'workflows').glob('*.md')}:
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        expected = [s['node_id'] for s in data['steps']]
        page = catalog.page(path.stem)
        walked = [page['node_id']]
        while page['next']:
            page = catalog.page(path.stem, page['next'][0])
            walked.append(page['node_id'])
        assert walked == expected


def test_node_guides_match_json(catalog):
    for path in sorted((PLUGIN / 'nodes').glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        node = catalog.node(path.stem)
        assert node['title'] == data['title']
        assert node['guide'] == data['guide']


# ------------------------------------------------------------------- behaviour
def test_revision_changes_with_content(tmp_path):
    tree = tmp_path / 'tree'
    (tree / 'workflows/gates').mkdir(parents=True)
    (tree / 'nodes').mkdir()
    gate = tree / 'workflows/gates/root.md'
    gate.write_text('---\ngate_id: root\ntitle: Root\n---\n\n'
                    '| choice | kind | title | summary |\n|---|---|---|---|\n'
                    '| w | workflow | W | s |\n', encoding='utf-8')
    (tree / 'workflows/w.md').write_text(
        '---\nworkflow_id: w\ntitle: W\ntiers: [standard]\n---\n\n'
        '## Steps\n\n1. one\n', encoding='utf-8')
    (tree / 'nodes/one.md').write_text('---\nnode_id: one\ntitle: One\n---\n\nGo.\n',
                                       encoding='utf-8')

    catalog = MarkdownCatalog(tree)
    before = catalog.menu('root', 'standard')['revision']
    gate.write_text(gate.read_text(encoding='utf-8') + '| x | workflow | X | s |\n',
                    encoding='utf-8')
    assert catalog.menu('root', 'standard')['revision'] != before


def test_tier_filtering(catalog):
    # the root gate only offers child gates, so tier narrowing shows on a leaf gate
    lite = {c['id'] for c in catalog.menu('creative', 'lite')['choices']}
    standard = {c['id'] for c in catalog.menu('creative', 'standard')['choices']}
    assert lite < standard
    assert catalog.menu('creative', 'lite')['choices'] == [] or \
        all(c['id'] in standard for c in catalog.menu('creative', 'lite')['choices'])


def test_fallback_choice_is_flagged(catalog):
    fallbacks = [c['id'] for c in catalog.menu('root', 'standard')['choices'] if c['fallback']]
    assert fallbacks == ['general']


def test_page_rejects_unknown_node(catalog):
    with pytest.raises(ValueError):
        catalog.page('creative-asset', 'no-such-node')


def test_guide_is_not_truncated(catalog):
    node = catalog.node('design-projection')
    assert len(node['guide']) > 2000
    assert node['guide'].startswith('# Design:')
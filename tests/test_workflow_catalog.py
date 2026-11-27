"""Contract tests for the CTT pyramid workflow catalog.

Synthetic fixtures only: no live model calls, no host credentials, no network.
"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

BUNDLE = Path(__file__).resolve().parents[1]


def engine():
    path = BUNDLE / 'ctt_workflows.py'
    spec = importlib.util.spec_from_file_location('pyramid_catalog_test', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class BundleFixture(unittest.TestCase):
    """A disposable copy of the shipped source so mutations stay out of the repo."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        self.root.mkdir()
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        self.mod = engine()
        self.cat = self.mod.Catalog(self.root)

    def read(self, rel):
        return json.loads((self.root / rel).read_text(encoding='utf-8'))

    def write(self, rel, obj):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, indent=2), encoding='utf-8')


class CatalogBasics(BundleFixture):
    def test_shipped_bundle_validates_without_errors(self):
        report = self.cat.validate()
        self.assertTrue(report['valid'], report['errors'])
        self.assertEqual(report['errors'], [])
        self.assertGreater(report['stats']['nodes'], 0)
        self.assertGreater(report['stats']['workflows'], 0)

    def test_root_menu_has_exactly_ten_family_gates(self):
        menu = self.cat.menu()
        self.assertEqual([c['id'] for c in menu['choices']], [
            'app-development', 'marketing', 'research', 'data-processing',
            'accounting', 'documents', 'operations', 'education', 'creative', 'general'])
        self.assertTrue(all(c['kind'] == 'gate' for c in menu['choices']))
        self.assertLessEqual(len(json.dumps(menu)), 6000)

    def test_app_family_exposes_four_named_children_and_fallback(self):
        ids = [c['id'] for c in self.cat.menu('app-development')['choices']]
        for child in ['build-app', 'design-2d-game', 'fix-app', 'website-api', 'app-development-generic']:
            self.assertIn(child, ids)

    def test_every_family_gate_has_a_fallback_workflow(self):
        for family in self.cat.validate()['families']:
            choices = self.cat.menu(family)['choices']
            self.assertTrue(any(c.get('fallback') and c['kind'] == 'workflow' for c in choices), family)

    def test_menu_fingerprint_is_stable_and_sha256_shaped(self):
        first = self.cat.menu()
        second = self.cat.menu()
        self.assertEqual(first['fingerprint'], second['fingerprint'])
        self.assertEqual(len(first['fingerprint']), 64)
        self.assertRegex(first['fingerprint'], r'^[0-9a-f]{64}$')
        self.assertEqual(len(first['revision']), 64)

    def test_lite_menu_only_offers_tier_eligible_destinations(self):
        menu = self.cat.menu(tier='lite')
        self.assertTrue(any(c['eligible'] for c in menu['choices']))
        general = next(c for c in menu['choices'] if c['id'] == 'general')
        self.assertTrue(general['eligible'])

    def test_choose_gate_returns_only_next_gate(self):
        result = self.cat.choose('root', 'app-development', 'standard')
        self.assertEqual(result['kind'], 'gate')
        self.assertEqual(result['gate_id'], 'app-development')
        self.assertNotIn('guide', result)

    def test_choose_workflow_returns_only_workflow_and_current_page(self):
        result = self.cat.choose('app-development', 'build-app', 'standard')
        self.assertEqual(result['kind'], 'workflow')
        self.assertEqual(result['workflow_id'], 'build-app')
        page = result['page']
        self.assertEqual(page['page_id'], result['page_id'])
        self.assertIn('node_id', page)
        self.assertIn('next', page)
        self.assertNotIn('guide', page)
        self.assertNotIn('instructions', page)
        self.assertEqual(len(result['menu_fingerprint']), 64)
        self.assertRegex(result['content_hash'], r'^[0-9a-f]{64}$')
        self.assertEqual(result['revision'], self.cat.page(result['workflow_id'])['revision'])

    def test_choose_rejects_unknown_or_ineligible_choice(self):
        with self.assertRaises(ValueError):
            self.cat.choose('root', 'no-such-family', 'standard')
        with self.assertRaises(ValueError):
            self.cat.choose('app-development', 'build-app', 'lite')

    def test_page_does_not_dump_instructions(self):
        page = self.cat.page('build-app')
        self.assertEqual(page['node_id'], 'contract')
        self.assertTrue(page['next'])
        self.assertFalse({'guide', 'instructions', 'body'} & set(page))
        self.assertRegex(page['content_hash'], r'^[0-9a-f]{64}$')
        self.assertRegex(page['revision'], r'^[0-9a-f]{64}$')
        self.assertEqual(page['content_hash'], self.cat.page('build-app', '01-contract')['content_hash'])

    def test_page_accepts_explicit_page_id_and_marks_terminal(self):
        first = self.cat.page('build-app')
        second = self.cat.page('build-app', first['next'][0])
        self.assertNotEqual(first['page_id'], second['page_id'])
        walk = second
        for _ in range(12):
            if not walk['next']:
                break
            walk = self.cat.page('build-app', walk['next'][0])
        self.assertTrue(walk['terminal'])

    def test_node_returns_shared_guide_and_optional_tool_source(self):
        node = self.cat.node('contract')
        self.assertEqual(node['node_id'], 'contract')
        self.assertTrue(node['guide'].strip())
        self.assertFalse(node['executable'])
        helper = self.cat.node('json-contract')
        self.assertTrue(helper['executable'])
        self.assertTrue(any(src['path'].endswith('.py') for src in helper['sources']))

    def test_unknown_node_and_page_ids_are_refused(self):
        with self.assertRaises(ValueError):
            self.cat.node('not-a-node')
        with self.assertRaises(ValueError):
            self.cat.page('build-app', 'does-not-exist')

    def test_lite_has_explicit_eligible_json_workflow(self):
        eligible = self.cat.validate()['lite_eligible']
        self.assertIn('json-data-task', eligible)
        chosen = self.cat.choose('general', 'json-data-task', 'lite')
        self.assertEqual(chosen['workflow_id'], 'json-data-task')

    def test_revision_is_bound_only_to_workflow_source(self):
        before = self.cat.menu()['revision']
        (self.root / 'runtime-notes.txt').write_text('private task data', encoding='utf-8')
        self.assertEqual(self.cat.menu()['revision'], before)
        page = self.read('workflows/build-app/01-contract.json')
        page['title'] = 'Changed contract label'
        self.write('workflows/build-app/01-contract.json', page)
        self.assertNotEqual(self.cat.menu()['revision'], before)

    def test_pages_reuse_nodes_across_workflows(self):
        ids = set()
        for wf in self.cat.validate()['workflows']:
            page = self.cat.page(wf)
            for _ in range(self.mod.MAX_PAGE_DEPTH + 2):
                ids.add(page['node_id'])
                if page['terminal']:
                    break
                page = self.cat.page(wf, page['next'][0])
        self.assertGreaterEqual(ids, {'contract', 'test', 'review', 'delivery'})


class ValidationNegative(BundleFixture):
    def assertInvalid(self, fragment):
        report = self.cat.validate()
        self.assertFalse(report['valid'], fragment)
        self.assertTrue(any(fragment in e for e in report['errors']), report['errors'])

    def test_symlink_in_bundle_is_rejected(self):
        outside = Path(self.tmp.name) / 'outside.txt'
        outside.write_text('private', encoding='utf-8')
        link = self.root / 'nodes' / 'learned-link'
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest('symlinks unavailable on this host')
        self.assertInvalid('symlink')

    def test_page_node_id_path_traversal_is_rejected(self):
        page = self.read('workflows/build-app/01-contract.json')
        page['node_id'] = '../contract'
        self.write('workflows/build-app/01-contract.json', page)
        self.assertInvalid('path')

    def test_page_absolute_next_reference_is_rejected(self):
        page = self.read('workflows/build-app/01-contract.json')
        page['next'] = ['/etc/passwd']
        self.write('workflows/build-app/01-contract.json', page)
        self.assertInvalid('path')

    def test_dangling_next_page_is_rejected(self):
        page = self.read('workflows/build-app/01-contract.json')
        page['next'] = ['99-missing']
        self.write('workflows/build-app/01-contract.json', page)
        self.assertInvalid('dangling')

    def test_dangling_node_reference_is_rejected(self):
        page = self.read('workflows/build-app/01-contract.json')
        page['node_id'] = 'missing-node'
        self.write('workflows/build-app/01-contract.json', page)
        self.assertInvalid('dangling')

    def test_page_cycle_is_rejected(self):
        page = self.read('workflows/build-app/01-contract.json')
        page['next'] = ['01-contract']
        self.write('workflows/build-app/01-contract.json', page)
        self.assertInvalid('cycle')

    def test_gate_cycle_is_rejected(self):
        gate = self.read('workflows/gates/app-development.json')
        gate['choices'].append({'kind': 'gate', 'id': 'root', 'title': 'Loop', 'summary': 'loop'})
        self.write('workflows/gates/app-development.json', gate)
        self.assertInvalid('cycle')

    def test_unreachable_workflow_is_rejected(self):
        self.write('workflows/orphan/workflow.json', {
            'workflow_id': 'orphan', 'title': 'Orphan', 'summary': 'orphan',
            'tiers': ['standard'], 'risk': 'none', 'start': '01-orphan'})
        self.write('workflows/orphan/01-orphan.json', {
            'page_id': '01-orphan', 'node_id': 'contract', 'next': []})
        self.assertInvalid('unreachable')

    def test_unreachable_node_is_rejected(self):
        (self.root / 'nodes' / 'lonely-node').mkdir()
        self.write('nodes/lonely-node/node.json', {
            'node_id': 'lonely-node', 'title': 'Lonely', 'summary': 'lonely',
            'version': 'v1', 'executable': False, 'source': ['guide.md']})
        (self.root / 'nodes' / 'lonely-node' / 'guide.md').write_text('unused text', encoding='utf-8')
        self.assertInvalid('unreachable')

    def test_excess_page_depth_is_rejected(self):
        workflow = self.read('workflows/build-app/workflow.json')
        workflow['start'] = '01-deep'
        self.write('workflows/build-app/workflow.json', workflow)
        count = self.mod.MAX_PAGE_DEPTH + 2
        for i in range(1, count + 1):
            self.write('workflows/build-app/%02d-deep.json' % i, {
                'page_id': '%02d-deep' % i, 'node_id': 'contract',
                'next': ['%02d-deep' % (i + 1)] if i < count else []})
        self.assertInvalid('depth')

    def test_excess_fanout_is_rejected(self):
        gate = self.read('workflows/gates/app-development.json')
        gate['choices'] = gate['choices'][:1] + [
            {'kind': 'workflow', 'id': 'build-app', 'title': 'x', 'summary': 'x'}
            for _ in range(self.mod.MAX_GATE_FANOUT + 1)]
        self.write('workflows/gates/app-development.json', gate)
        self.assertInvalid('fanout')

    def test_oversized_page_is_rejected(self):
        page = self.read('workflows/build-app/01-contract.json')
        page['title'] = 'x' * self.mod.MAX_PAGE_BYTES
        self.write('workflows/build-app/01-contract.json', page)
        self.assertInvalid('size')

    def test_instruction_field_in_page_is_rejected(self):
        page = self.read('workflows/build-app/01-contract.json')
        page['instructions'] = 'Do the whole task in one page.'
        self.write('workflows/build-app/01-contract.json', page)
        self.assertInvalid('instruction')

    def test_oversized_guide_is_rejected(self):
        path = self.root / 'nodes' / 'contract' / 'guide.md'
        path.write_text('x' * (self.mod.MAX_GUIDE_BYTES + 1), encoding='utf-8')
        self.assertInvalid('size')

    def test_lite_workflow_with_executable_node_is_rejected(self):
        workflow = self.read('workflows/json-data-task/workflow.json')
        workflow['risk'] = 'external'
        self.write('workflows/json-data-task/workflow.json', workflow)
        self.assertInvalid('lite')


if __name__ == '__main__':
    unittest.main()

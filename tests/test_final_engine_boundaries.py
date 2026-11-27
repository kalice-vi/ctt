"""Final review engine boundary tests: reserved learned source filenames.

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
    spec = importlib.util.spec_from_file_location('pyramid_final_boundary_test', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class BundleFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        self.root.mkdir()
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        self.mod = engine()
        self.cat = self.mod.Catalog(self.root)

    def learned_dirs(self):
        return sorted(p.name for folder in ('nodes', 'workflows')
                      for p in (self.root / folder).glob('learned-*'))

    def write(self, rel, obj):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, indent=2), encoding='utf-8')


class ReservedSourceBoundary(BundleFixture):
    def new_node_spec(self, source, node_id='learned-helper'):
        return {'node_id': node_id, 'title': 'Reviewed helper',
                'guide': 'Read the fixture, then report a short grounded summary.',
                'executable': True, 'source': source,
                'content': 'print("reviewed helper")'}

    def candidate(self, source, node_id='learned-helper'):
        built = self.cat.materialize(['contract', 'research'],
                                     'Reserved source boundary check', 'research')
        built['new_nodes'] = [self.new_node_spec(source, node_id)]
        return built

    def test_propose_rejects_reserved_descriptor_and_guide_source_names(self):
        for source in ('node.json', 'guide.md', 'NODE.JSON', 'Guide.MD'):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    self.cat.propose(self.candidate(source))
        self.assertEqual(self.learned_dirs(), [])

    def test_node_texts_refuses_reserved_source_name_case_insensitively(self):
        for source in ('node.json', 'NODE.JSON', 'guide.md', 'GUIDE.MD'):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    self.cat._node_texts(self.new_node_spec(source))

    def test_prepare_refuses_tampered_proposal_with_reserved_source(self):
        proposal = self.cat.propose(self.candidate('helper.py'))
        record = self.cat._proposals[proposal['proposal_hash']]
        tampered = json.loads(record['content'])
        tampered['new_nodes'][0]['source'] = 'node.json'
        record['content'] = json.dumps(tampered, sort_keys=True, separators=(',', ':'))
        with self.assertRaises(ValueError):
            self.cat.prepare(proposal['proposal_hash'])
        self.assertEqual(self.learned_dirs(), [])

    def test_prepare_writes_safe_helper_source_without_overwriting_descriptor(self):
        proposal = self.cat.propose(self.candidate('helper.py'))
        result = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(result['prepared'], result)
        descriptor = json.loads((self.root / 'nodes/learned-helper/node.json').read_text(encoding='utf-8'))
        guide = (self.root / 'nodes/learned-helper/guide.md').read_text(encoding='utf-8')
        source = (self.root / 'nodes/learned-helper/helper.py').read_text(encoding='utf-8')
        self.assertEqual(descriptor['source'], ['helper.py'])
        self.assertTrue(descriptor['prepared'])
        self.assertTrue(descriptor['candidate_hash'])
        self.assertIn('grounded summary', guide)
        self.assertEqual(source, 'print("reviewed helper")\n')


class GraphDepthBoundary(BundleFixture):
    def read(self, rel):
        return json.loads((self.root / rel).read_text(encoding='utf-8'))

    def write_page(self, page_id, nxt, node_id='contract'):
        self.write('workflows/build-app/%s.json' % page_id,
                   {'page_id': page_id, 'node_id': node_id, 'next': nxt})

    def write_gate(self, gate_id, choices):
        self.write('workflows/gates/%s.json' % gate_id,
                   {'gate_id': gate_id, 'title': gate_id, 'choices': choices})

    @staticmethod
    def gate_choice(gate_id):
        return {'kind': 'gate', 'id': gate_id, 'title': gate_id,
                'summary': 'Depth boundary fixture gate.'}

    @staticmethod
    def fallback_choice():
        return {'kind': 'workflow', 'id': 'general', 'title': 'General work',
                'summary': 'Depth boundary fixture fallback.', 'fallback': True}

    def register_gates(self, gate_ids):
        registry = self.read('workflows/registry.json')
        registry['gates'].extend(gate_ids)
        self.write('workflows/registry.json', registry)

    def test_page_longest_path_is_checked_after_short_branch_caches_terminal(self):
        start = self.read('workflows/build-app/01-contract.json')
        start['next'] = ['02-design', '05-delivery', 'depth-c1']
        self.write('workflows/build-app/01-contract.json', start)
        for index in range(1, 9):
            next_id = 'depth-c%d' % (index + 1) if index < 8 else '05-delivery'
            self.write_page('depth-c%d' % index, [next_id])
        errors = self.cat.validate()['errors']
        self.assertTrue(any('depth page build-app/' in error for error in errors), errors)

    def test_page_checks_deeper_arrival_at_cached_intermediary(self):
        start = self.read('workflows/build-app/01-contract.json')
        start['next'] = ['02-design', '05-delivery', 'depth-a1', 'depth-b1']
        self.write('workflows/build-app/01-contract.json', start)
        self.write_page('depth-a1', ['depth-a2'])
        self.write_page('depth-a2', ['depth-shared'])
        self.write_page('depth-t1', ['depth-t2'])
        self.write_page('depth-t2', ['05-delivery'])
        self.write_page('depth-shared', ['depth-t1'])
        for index in range(1, 6):
            next_id = 'depth-b%d' % (index + 1) if index < 5 else 'depth-shared'
            self.write_page('depth-b%d' % index, [next_id])
        errors = self.cat.validate()['errors']
        self.assertTrue(any('depth page build-app/depth-shared' in error
                            for error in errors), errors)

    def test_gate_longest_path_is_checked_after_short_branch_caches_leaf(self):
        root = self.read('workflows/gates/root.json')
        root['choices'].append(self.gate_choice('depth-g1'))
        self.write('workflows/gates/root.json', root)
        for index in range(1, 5):
            next_id = 'depth-g%d' % (index + 1) if index < 4 else 'general'
            self.write_gate('depth-g%d' % index,
                            [self.fallback_choice(), self.gate_choice(next_id)])
        self.register_gates(['depth-g%d' % index for index in range(1, 5)])
        errors = self.cat.validate()['errors']
        self.assertTrue(any('depth gate depth-' in error for error in errors), errors)

    def test_gate_checks_deeper_arrival_at_cached_intermediary(self):
        root = self.read('workflows/gates/root.json')
        root['choices'].extend([self.gate_choice('depth-g1'), self.gate_choice('depth-h1')])
        self.write('workflows/gates/root.json', root)
        self.write_gate('depth-g1', [self.fallback_choice(), self.gate_choice('gate-shared')])
        self.write_gate('gate-shared', [self.fallback_choice(), self.gate_choice('gate-leaf')])
        self.write_gate('gate-leaf', [self.fallback_choice(), self.gate_choice('general')])
        self.write_gate('depth-h1', [self.fallback_choice(), self.gate_choice('depth-h2')])
        self.write_gate('depth-h2', [self.fallback_choice(), self.gate_choice('gate-shared')])
        self.register_gates(['depth-g1', 'gate-shared', 'gate-leaf', 'depth-h1', 'depth-h2'])
        errors = self.cat.validate()['errors']
        self.assertTrue(any('depth gate gate-shared' in error for error in errors), errors)

    def test_cycle_and_unreachable_page_protections_still_hold(self):
        second = self.read('workflows/build-app/02-design.json')
        second['next'] = ['01-contract']
        self.write('workflows/build-app/02-design.json', second)
        self.write_page('orphan-page', [], 'research')
        errors = self.cat.validate()['errors']
        self.assertTrue(any('cycle page build-app/01-contract' in error for error in errors), errors)
        self.assertTrue(any('unreachable page build-app/orphan-page' in error
                            for error in errors), errors)

    def test_cycle_gate_protection_still_holds(self):
        root = self.read('workflows/gates/root.json')
        root['choices'].append(self.gate_choice('cycle-g1'))
        self.write('workflows/gates/root.json', root)
        self.write_gate('cycle-g1', [self.fallback_choice(), self.gate_choice('cycle-g2')])
        self.write_gate('cycle-g2', [self.fallback_choice(), self.gate_choice('cycle-g1')])
        self.register_gates(['cycle-g1', 'cycle-g2'])
        errors = self.cat.validate()['errors']
        self.assertTrue(any('cycle gate' in error for error in errors), errors)

    def test_unsafe_page_and_gate_references_still_reported(self):
        start = self.read('workflows/build-app/01-contract.json')
        start['next'] = ['../escape']
        self.write('workflows/build-app/01-contract.json', start)
        root = self.read('workflows/gates/root.json')
        root['choices'].append(self.gate_choice('../escape'))
        self.write('workflows/gates/root.json', root)
        errors = self.cat.validate()['errors']
        self.assertTrue(any('path next reference' in error for error in errors), errors)
        self.assertTrue(any('path choice id' in error for error in errors), errors)

    def test_content_hash_and_revision_still_bind_page_source(self):
        before = self.cat.page('build-app')
        self.write_page('01-contract', ['02-design', '05-delivery'], 'research')
        after = self.cat.page('build-app')
        self.assertNotEqual(before['content_hash'], after['content_hash'])
        self.assertNotEqual(before['revision'], after['revision'])


if __name__ == '__main__':
    unittest.main()

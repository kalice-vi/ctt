"""Red/green regressions: learned candidates must bind reused node bytes."""
import contextlib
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
    spec = importlib.util.spec_from_file_location('pyramid_reused_binding_test',
                                                  BUNDLE / 'ctt_workflows.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def evidence(proposal):
    h = proposal['candidate_hash']
    return {
        'validated': True, 'accepted': True, 'quality_not_degraded': True,
        'privacy_ok': True, 'approval_ok': True, 'invariants_ok': True,
        'validation_source': 'test-parent', 'candidate_hash': h,
        'checks': [{'id': 'check-1', 'verdict': 'pass',
                    'source_tool_call_id': 'source-1', 'candidate_hash': h}],
        'metrics': {'instruction_bytes_before': 2000, 'instruction_bytes_after': 1200,
                    'steps_before': 5, 'steps_after': 3},
        'independent_test': {'candidate_hash': h, 'verdict': 'pass',
                             'source_tool_call_id': 'source-2', 'reviewer': 'test-parent'},
    }


class BindingFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        self.root.mkdir()
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        self.lock = Path(self.tmp.name) / 'locks'
        self.lock.mkdir()
        self.mod = engine()
        self.cat = self.mod.Catalog(self.root, lock_dir=self.lock)

    def candidate(self, sequence=('contract', 'delivery'), new_node=True):
        candidate = self.cat.materialize(list(sequence), 'Reused binding probe', 'general')
        if new_node:
            candidate['new_nodes'] = [{'node_id': 'learned-probe', 'title': 'Probe',
                                       'guide': 'neutral guide', 'executable': False}]
        return candidate

    def node_file(self, node_id, name):
        return self.root / 'nodes' / node_id / name

    def learned_paths(self):
        nodes = sorted(p.name for p in (self.root / 'nodes').glob('learned-*'))
        workflows = sorted(p.name for p in (self.root / 'workflows').glob('learned-*'))
        return nodes, workflows


class ExplicitPayloadBinding(BindingFixture):
    def test_materialize_records_a_hash_for_every_reused_node(self):
        candidate = self.candidate(new_node=False)
        hashes = candidate.get('reused_node_hashes')
        self.assertEqual(set(hashes or {}), {'contract', 'delivery'})
        for value in hashes.values():
            self.assertRegex(value, r'^[0-9a-f]{64}$')

    def test_materialize_hash_changes_for_guide_descriptor_or_source_bytes(self):
        cases = (
            ('contract', 'guide.md', lambda p: p.write_text('changed guide\n', encoding='utf-8')),
            ('contract', 'node.json', lambda p: p.write_text(
                json.dumps({**json.loads(p.read_text(encoding='utf-8')),
                            'summary': 'changed summary'}), encoding='utf-8')),
            ('json-contract', 'validate_json.py', lambda p: p.write_text(
                p.read_text(encoding='utf-8') + '\n# changed source\n', encoding='utf-8')),
        )
        for node_id, name, mutate in cases:
            with self.subTest(node=node_id, file=name):
                fresh = self.mod.Catalog(self.root, lock_dir=self.lock)
                before = fresh.materialize([node_id], 'Probe', 'general')
                mutate(self.node_file(node_id, name))
                other = self.mod.Catalog(self.root, lock_dir=self.lock)
                after = other.materialize([node_id], 'Probe', 'general')
                self.assertNotEqual(before['candidate_hash'], after['candidate_hash'])

    def test_propose_rejects_candidate_when_a_reused_guide_changed(self):
        candidate = self.candidate(new_node=False)
        self.node_file('contract', 'guide.md').write_text('mutated guide\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'reused|hash|drift'):
            self.cat.propose(candidate)

    def test_restore_rejects_candidate_when_a_reused_descriptor_changed(self):
        candidate = self.candidate(new_node=False)
        proposal = self.cat.propose(candidate)
        descriptor = self.node_file('delivery', 'node.json')
        meta = json.loads(descriptor.read_text(encoding='utf-8'))
        meta['summary'] = 'mutated descriptor'
        descriptor.write_text(json.dumps(meta), encoding='utf-8')
        other = self.mod.Catalog(self.root, lock_dir=self.lock)
        with self.assertRaisesRegex(ValueError, 'reused|hash|drift'):
            other.restore_proposal(json.loads(json.dumps(candidate)))
        self.assertTrue(proposal['candidate_hash'])

    def test_candidate_without_or_with_extra_reused_hashes_is_rejected(self):
        candidate = self.candidate(new_node=False)
        missing = json.loads(json.dumps(candidate))
        missing.pop('reused_node_hashes', None)
        with self.assertRaises(ValueError):
            self.cat.propose(missing)
        extra = json.loads(json.dumps(candidate))
        extra['reused_node_hashes']['research'] = '0' * 64
        with self.assertRaises(ValueError):
            self.cat.propose(extra)


class ActivationDrift(BindingFixture):
    def test_activation_refuses_after_reused_guide_change_without_writing(self):
        proposal = self.cat.propose(self.candidate())
        self.node_file('contract', 'guide.md').write_text('mutated guide\n', encoding='utf-8')
        result = self.cat.activate(proposal['proposal_hash'], evidence(proposal))
        self.assertFalse(result['activated'], result)
        self.assertTrue(any('drift' in r or 'reused' in r for r in result['reasons']), result)
        self.assertEqual(self.learned_paths(), ([], []))

    def test_activation_refuses_after_reused_source_change(self):
        candidate = self.cat.materialize(['json-contract'], 'Source probe', 'general')
        proposal = self.cat.propose(candidate)
        source = self.node_file('json-contract', 'validate_json.py')
        source.write_text(source.read_text(encoding='utf-8') + '\n# mutated\n', encoding='utf-8')
        result = self.cat.activate(proposal['proposal_hash'], evidence(proposal))
        self.assertFalse(result['activated'], result)
        self.assertEqual(self.learned_paths(), ([], []))

    def test_idempotent_activation_rechecks_reused_node_bytes(self):
        proposal = self.cat.propose(self.candidate())
        first = self.cat.activate(proposal['proposal_hash'], evidence(proposal))
        self.assertTrue(first['activated'], first)
        self.node_file('delivery', 'guide.md').write_text('mutated guide\n', encoding='utf-8')
        second = self.cat.activate(proposal['proposal_hash'], evidence(proposal))
        self.assertFalse(second['activated'], second)
        self.assertFalse(second.get('idempotent'))

    def test_reused_bytes_are_checked_after_acquiring_the_process_lock(self):
        proposal = self.cat.propose(self.candidate())
        guide = self.node_file('delivery', 'guide.md')
        original_lock = self.cat._activation_lock

        @contextlib.contextmanager
        def mutate_inside_lock():
            with original_lock():
                guide.write_text('mutated after lock\n', encoding='utf-8')
                yield

        self.cat._activation_lock = mutate_inside_lock
        result = self.cat.activate(proposal['proposal_hash'], evidence(proposal))
        self.assertFalse(result['activated'], result)
        self.assertEqual(self.learned_paths(), ([], []))

    def test_unrelated_node_change_does_not_invalidate_a_binding(self):
        candidate = self.candidate(new_node=False)
        proposal = self.cat.propose(candidate)
        self.node_file('research', 'guide.md').write_text('unrelated change\n', encoding='utf-8')
        other = self.mod.Catalog(self.root, lock_dir=self.lock)
        restored = other.restore_proposal(json.loads(json.dumps(candidate)))
        self.assertEqual(restored['proposal_hash'], proposal['proposal_hash'])
        result = other.activate(restored['proposal_hash'], evidence(restored))
        self.assertTrue(result['activated'], result)

    def test_new_node_guide_drift_is_still_detected(self):
        proposal = self.cat.propose(self.candidate())
        first = self.cat.activate(proposal['proposal_hash'], evidence(proposal))
        self.assertTrue(first['activated'], first)
        guide = self.node_file('learned-probe', 'guide.md')
        guide.write_text('mutated learned guide\n', encoding='utf-8')
        second = self.cat.activate(proposal['proposal_hash'], evidence(proposal))
        self.assertFalse(second['activated'], second)
        self.assertTrue(any('drift' in r for r in second['reasons']), second)


if __name__ == '__main__':
    unittest.main()

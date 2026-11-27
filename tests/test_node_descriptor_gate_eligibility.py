"""Regressions for learned-descriptor budgets and tier-filtered gate eligibility.

All fixtures are synthetic and local: no live model, credential, network, or
installed-package mutation. The engine only reads and writes the temporary
catalog copy under ``TMPDIR``.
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
    spec = importlib.util.spec_from_file_location('descriptor_eligibility_test', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def evidence(candidate_hash):
    return {
        'validated': True,
        'validation_source': 'parent-integration',
        'candidate_hash': candidate_hash,
        'checks': [{'id': 'acceptance-check', 'verdict': 'pass',
                    'source_tool_call_id': 'observed-1',
                    'candidate_hash': candidate_hash}],
        'accepted': True,
        'metrics': {'instruction_bytes_before': 2000, 'instruction_bytes_after': 1200,
                    'steps_before': 5, 'steps_after': 3},
        'quality_not_degraded': True,
        'privacy_ok': True,
        'approval_ok': True,
        'invariants_ok': True,
        'independent_test': {'candidate_hash': candidate_hash, 'verdict': 'pass',
                             'source_tool_call_id': 'independent-test-1',
                             'reviewer': 'parent-integration'},
    }


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        self.root.mkdir()
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        self.mod = engine()
        self.cat = self.mod.Catalog(self.root)

    def snapshot(self):
        return {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for folder in ('nodes', 'workflows')
            for path in (self.root / folder).rglob('*')
            if path.is_file() and not path.is_symlink()
        }

    def learned_paths(self):
        return sorted(
            str(path.relative_to(self.root)).replace('\\', '/')
            for folder in ('nodes', 'workflows')
            for path in (self.root / folder).glob('learned-*')
        )

    def spec(self, node_id='learned-probe', title='Probe guide', **overrides):
        value = {
            'node_id': node_id,
            'title': title,
            'guide': 'Read the local fixture and report a short grounded summary.',
            'executable': False,
        }
        value.update(overrides)
        return value

    def candidate(self, specs, parent_gate='research', title='Descriptor probe'):
        built = self.cat.materialize(['contract', 'research'], title, parent_gate)
        built['new_nodes'] = specs
        return built

    def normalize_spec(self, proposal, index=0):
        content = json.loads(self.cat._proposals[proposal['proposal_hash']]['content'])
        return content['new_nodes'][index]

    def assert_rejected_without_writes(self, candidate, fragment=None):
        before = self.snapshot()
        with self.assertRaises(ValueError) as caught:
            self.cat.propose(candidate)
        if fragment:
            self.assertIn(fragment, str(caught.exception))
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.learned_paths(), [])


class LearnedNodeDescriptorBudget(Fixture):
    """A learned node descriptor is a bounded, public, serializable artifact."""

    def test_propose_rejects_non_string_or_blank_public_title_without_writes(self):
        for title in (None, 17, '', '   '):
            with self.subTest(title=title):
                self.assert_rejected_without_writes(
                    self.candidate([self.spec(title=title)]), 'title')

    def test_propose_rejects_control_character_title_without_writes(self):
        self.assert_rejected_without_writes(
            self.candidate([self.spec(title='Probe\ninjected')]), 'title')

    def test_propose_rejects_long_title_without_writes(self):
        self.assert_rejected_without_writes(
            self.candidate([self.spec(title='T' * 121)]), 'title')

    def test_propose_rejects_multibyte_title_over_reasonable_limit_without_writes(self):
        self.assert_rejected_without_writes(
            self.candidate([self.spec(title='記' * 500)]), 'title')

    def test_propose_accepts_bounded_multibyte_neutral_title(self):
        title = 'Local review — 日本語 notes'
        proposal = self.cat.propose(self.candidate([self.spec(title=title)]))
        spec = self.normalize_spec(proposal)
        self.assertEqual(spec['title'], title)
        for prepared in (False, True):
            descriptor = self.cat._node_texts(spec, prepared)['node.json']
            self.assertLessEqual(len(descriptor.encode('utf-8')),
                                 self.mod.MAX_NODE_JSON_BYTES)
        self.assertEqual(self.learned_paths(), [])

    def test_propose_rejects_oversized_optional_source_field_without_writes(self):
        spec = self.spec('learned-big-source', title='Probe', executable=True,
                         source='s' * 5000, content='print(1)')
        self.assert_rejected_without_writes(self.candidate([spec]), 'descriptor')

    def test_propose_checks_exact_prepared_descriptor_bytes_too(self):
        # This source id fits the unprepared descriptor by 19 bytes but adds a
        # 'prepared': true line that pushes the exact prepared bytes over budget.
        spec = self.spec('learned-boundary', title='Probe', executable=True,
                         source='s' * 3771, content='print(1)')

        def descriptor(prepared):
            meta = {'node_id': spec['node_id'], 'title': spec['title'],
                    'summary': 'Locally learned reusable guide.', 'version': 'v1',
                    'kind': 'tool', 'executable': True, 'source': [spec['source']],
                    'origin': 'local-learned', 'candidate_hash': self.mod.digest(spec)}
            if prepared:
                meta['prepared'] = True
            return json.dumps(meta, indent=2) + '\n'

        unprepared = descriptor(False)
        prepared = descriptor(True)
        self.assertEqual(len(unprepared.encode('utf-8')), 4077)
        self.assertEqual(len(prepared.encode('utf-8')), 4097)
        self.assert_rejected_without_writes(self.candidate([spec]), 'descriptor')

    def test_propose_rejects_unknown_new_node_keys_without_writes(self):
        spec = self.spec('learned-extra', internal_note='private field')
        self.assert_rejected_without_writes(self.candidate([spec]), 'unknown')

    def test_explicit_null_pair_is_equivalent_to_absence(self):
        absent = self.cat.propose(self.candidate([self.spec('learned-null-absent')]))
        explicit = self.cat.propose(self.candidate([self.spec(
            'learned-null-absent', source=None, content=None)]))
        self.assertEqual(absent['candidate_hash'], explicit['candidate_hash'])
        self.assertEqual(absent['proposal_hash'], explicit['proposal_hash'])
        spec = self.normalize_spec(explicit)
        self.assertNotIn('source', spec)
        self.assertNotIn('content', spec)
        for prepared in (False, True):
            descriptor = self.cat._node_texts(spec, prepared)['node.json']
            self.assertLessEqual(len(descriptor.encode('utf-8')),
                                 self.mod.MAX_NODE_JSON_BYTES)

    def test_prepare_rejects_tampered_oversized_descriptor_before_any_write(self):
        valid = self.cat.propose(self.candidate([
            self.spec('learned-tamper', title='Probe', executable=True,
                      source='helper.py', content='print(1)')]))
        record = self.cat._proposals[valid['proposal_hash']]
        tampered = json.loads(record['content'])
        tampered['new_nodes'][0]['title'] = 'T' * 5000
        content_hash = self.mod.digest(
            {key: value for key, value in tampered.items() if key != 'candidate_hash'})
        record_hash = self.mod.digest({'candidate_hash': content_hash,
                                       'class': record['class'], 'content': tampered})
        self.cat._proposals[record_hash] = {
            'proposal_hash': record_hash, 'candidate_hash': content_hash,
            'class': record['class'], 'activatable': record['activatable'],
            'requirements': record['requirements'],
            'content': json.dumps(tampered, sort_keys=True, separators=(',', ':')),
        }
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.cat.prepare(record_hash)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.learned_paths(), [])

    def test_prepared_descriptor_bytes_are_exact_and_bounded(self):
        proposal = self.cat.propose(self.candidate([
            self.spec('learned-exact', title='Exact probe', executable=True,
                      source='helper.py', content='print(1)')]))
        spec = self.normalize_spec(proposal)
        expected = self.cat._node_texts(spec, True)['node.json'].encode('utf-8')
        self.assertLessEqual(len(expected), self.mod.MAX_NODE_JSON_BYTES)
        result = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(result['prepared'], result)
        actual = (self.root / 'nodes/learned-exact/node.json').read_bytes()
        self.assertEqual(actual, expected)
        self.assertEqual(json.loads(actual)['prepared'], True)
        self.assertEqual(json.loads(actual)['title'], 'Exact probe')


class TierFilteredGateEligibility(Fixture):
    """Learned choices are eligible only when they are usable at the tier."""

    def activate(self, spec_nodes, parent_gate, title):
        proposal = self.cat.propose(
            self.candidate(spec_nodes, parent_gate=parent_gate, title=title))
        result = self.cat.activate(proposal['proposal_hash'], evidence(
            proposal['candidate_hash']))
        self.assertTrue(result['activated'], result)
        return 'learned-' + proposal['candidate_hash'][:8]

    def eligible(self, gate_id, tier):
        return sorted(choice['id'] for choice in
                      self.cat.menu(gate_id, tier)['choices'] if choice['eligible'])

    def test_standard_only_learned_child_keeps_accounting_out_of_lite(self):
        self.assertEqual(self.eligible('accounting', 'lite'), [])
        learned = self.activate([], 'accounting', 'Standard-only child')
        self.assertTrue(self.cat.validate()['valid'], self.cat.validate()['errors'])

        accounting_lite = self.eligible('accounting', 'lite')
        root_lite = self.eligible('root', 'lite')
        self.assertEqual(accounting_lite, [])
        self.assertNotIn('accounting', root_lite)

        self.assertIn(learned, self.eligible('accounting', 'standard'))
        self.assertIn('accounting', self.eligible('root', 'standard'))
        self.assertIn(learned, self.eligible(learned, 'standard'))
        self.assertEqual(self.eligible(learned, 'lite'), [])

        self.cat.choose('accounting', learned, 'standard')
        with self.assertRaises(ValueError):
            self.cat.choose('accounting', learned, 'lite')

    def test_nested_virtual_learned_gates_follow_the_same_tier_rule(self):
        first = self.activate([], 'accounting', 'First standard child')
        second = self.activate([], first, 'Nested standard child')
        self.assertTrue(self.cat.validate()['valid'], self.cat.validate()['errors'])

        self.assertEqual(self.eligible('accounting', 'lite'), [])
        self.assertEqual(self.eligible(first, 'lite'), [])
        self.assertNotIn('accounting', self.eligible('root', 'lite'))
        self.assertIn('general', self.eligible('root', 'lite'))

        self.assertIn(first, self.eligible('accounting', 'standard'))
        self.assertIn(second, self.eligible(first, 'standard'))
        self.assertIn(second, self.eligible(second, 'standard'))

    def test_learning_preserves_graph_bounds_flags_and_lite_fallback(self):
        before = self.cat.validate()
        self.assertTrue(before['valid'], before['errors'])
        lite_before = set(before['lite_eligible'])
        flags_before = sorted(
            (gate_id, tuple(sorted((choice.get('id'), bool(choice.get('fallback')))
                                   for choice in record['meta'].get('choices', []))))
            for gate_id, record in self.cat._load()[2].items()
            if not record.get('virtual'))

        self.activate([], 'accounting', 'Bounded standard child')
        self.activate([], 'general', 'Second bounded child')
        after = self.cat.validate()
        self.assertTrue(after['valid'], after['errors'])
        self.assertEqual(set(after['lite_eligible']), lite_before)
        flags_after = sorted(
            (gate_id, tuple(sorted((choice.get('id'), bool(choice.get('fallback')))
                                   for choice in record['meta'].get('choices', []))))
            for gate_id, record in self.cat._load()[2].items()
            if not record.get('virtual'))
        self.assertEqual(flags_after, flags_before)
        self.assertLessEqual(len(after['workflows']), 16 + len(before['workflows']))
        self.assertTrue(self.eligible('general', 'lite'))


if __name__ == '__main__':
    unittest.main()

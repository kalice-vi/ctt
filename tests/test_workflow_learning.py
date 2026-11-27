"""Contract tests for bounded, hash-immutable local learning in the catalog.

Evidence here is synthetic and supplied by a fake parent integration; the
engine never certifies provenance or executes candidate content.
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
    spec = importlib.util.spec_from_file_location('pyramid_learning_test', BUNDLE / 'ctt_workflows.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def evidence(**overrides):
    base = {
        'validated': True,
        'validation_source': 'parent-integration',
        'candidate_hash': '0' * 64,
        'checks': [{'id': 'acceptance-check', 'verdict': 'pass',
                    'source_tool_call_id': 'observed-1', 'candidate_hash': '0' * 64}],
        'accepted': True,
        'metrics': {'instruction_bytes_before': 2000, 'instruction_bytes_after': 1200,
                    'steps_before': 5, 'steps_after': 3},
        'quality_not_degraded': True,
        'privacy_ok': True,
        'approval_ok': True,
        'invariants_ok': True,
        'independent_test': {'candidate_hash': '0' * 64, 'verdict': 'pass',
                             'source_tool_call_id': 'independent-test-1',
                             'reviewer': 'parent-integration'},
    }
    base.update(overrides)
    return base


def bound(proposal, **overrides):
    candidate_hash = proposal['candidate_hash']
    value = evidence(**overrides)
    value['candidate_hash'] = candidate_hash
    value['checks'] = [{**c, 'candidate_hash': candidate_hash} for c in value['checks']]
    value['independent_test'] = {**value['independent_test'], 'candidate_hash': candidate_hash}
    return value


class LearningFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        self.root.mkdir()
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        self.mod = engine()
        self.cat = self.mod.Catalog(self.root)

    def candidate(self, **overrides):
        built = self.cat.materialize(
            ['contract', 'research', 'test', 'delivery'], 'Research report pipeline', 'research')
        built.update(overrides)
        return built

    def activation_paths(self):
        nodes = sorted(str(p.relative_to(self.root)).replace('\\', '/')
                       for p in (self.root / 'nodes').glob('learned-*'))
        workflows = sorted(str(p.relative_to(self.root)).replace('\\', '/')
                           for p in (self.root / 'workflows').glob('learned-*'))
        return nodes, workflows


class MaterializeContract(LearningFixture):
    def test_materialize_builds_hash_stable_candidate_from_reused_nodes(self):
        first = self.cat.materialize(['contract', 'research', 'test'], 'Short pipeline', 'research')
        second = self.cat.materialize(['contract', 'research', 'test'], 'Short pipeline', 'research')
        self.assertEqual(first['candidate_hash'], second['candidate_hash'])
        self.assertEqual(first['node_sequence'], ['contract', 'research', 'test'])
        self.assertEqual(first['parent_gate'], 'research')
        self.assertEqual(len(first['candidate_hash']), 64)
        self.assertEqual(first['new_nodes'], [])

    def test_materialize_rejects_unknown_and_empty_sequences(self):
        with self.assertRaises(ValueError):
            self.cat.materialize(['contract', 'ghost-node'], 'Bad', 'research')
        with self.assertRaises(ValueError):
            self.cat.materialize([], 'Empty', 'research')

    def test_materialize_bounds_sequence_length(self):
        with self.assertRaises(ValueError):
            self.cat.materialize(['contract'] * (self.mod.MAX_LEARNED_STEPS + 1), 'Long', 'research')

    def test_materialize_rejects_unknown_parent_gate(self):
        with self.assertRaises(ValueError):
            self.cat.materialize(['contract'], 'Bad parent', 'no-such-gate')

    def test_materialize_accepts_attached_neutral_learned_node_at_propose(self):
        candidate = self.cat.materialize(['contract', 'test'], 'Short', 'research')
        candidate['new_nodes'] = [{'node_id': 'learned-special', 'title': 'Special guide',
                                   'guide': 'Read the fixture, then summarise it.',
                                   'executable': False}]
        proposal = self.cat.propose(candidate)
        self.assertEqual(proposal['class'], 'learned')


class ProposeContract(LearningFixture):
    def test_neutral_candidate_is_proposable_and_activatable_in_principle(self):
        proposal = self.cat.propose(self.candidate())
        self.assertEqual(proposal['class'], 'learned')
        self.assertTrue(proposal['activatable'])
        self.assertEqual(proposal['requirements'], [])

    def test_executable_candidate_requires_observed_review_and_test(self):
        candidate = self.candidate(new_nodes=[{
            'node_id': 'learned-tool', 'title': 'Tool', 'guide': 'Run the reviewed helper.',
            'executable': True, 'source': 'helper.py', 'content': 'print("reviewed")'}])
        proposal = self.cat.propose(candidate)
        self.assertFalse(proposal['activatable'])
        self.assertEqual(proposal['requirements'], ['review', 'test'])

    def test_core_target_proposal_is_not_self_applied(self):
        proposal = self.cat.propose(self.candidate(target='core'))
        self.assertEqual(proposal['class'], 'core')
        self.assertFalse(proposal['activatable'])
        self.assertIn('patch', proposal)

    def test_proposal_is_idempotent_on_identical_candidate(self):
        candidate = self.candidate()
        first = self.cat.propose(candidate)
        second = self.cat.propose(self.candidate())
        self.assertEqual(first['proposal_hash'], second['proposal_hash'])

    def test_proposal_hash_binds_exact_content(self):
        candidate = self.candidate()
        first = self.cat.propose(candidate)
        changed = self.candidate(title='Different title')
        second = self.cat.propose(changed)
        self.assertNotEqual(first['proposal_hash'], second['proposal_hash'])
        self.assertNotEqual(first['candidate_hash'], second['candidate_hash'])

    def test_candidate_rejects_private_runtime_fields(self):
        with self.assertRaises(ValueError):
            self.cat.propose(self.candidate(task_id='secret-mission', receipts=['private']))


class ActivateContract(LearningFixture):
    def test_activation_refuses_unvalidated_or_unsupported_evidence(self):
        proposal = self.cat.propose(self.candidate())
        for ev in [None, evidence(validated=False), evidence(checks=[]),
                   evidence(metrics={}), evidence(quality_not_degraded=False),
                   evidence(validation_source=''), evidence(candidate_hash='f' * 64),
                   evidence(independent_test={'candidate_hash': 'f' * 64,
                                              'verdict': 'pass',
                                              'source_tool_call_id': 'wrong-test'})]:
            with self.subTest(ev=ev):
                result = self.cat.activate(proposal['proposal_hash'], ev)
                self.assertFalse(result['activated'])
                self.assertEqual(self.activation_paths(), ([], []))

    def test_neutral_activation_writes_only_learned_source_files(self):
        proposal = self.cat.propose(self.candidate())
        result = self.cat.activate(proposal['proposal_hash'], bound(proposal))
        self.assertTrue(result['activated'], result)
        node_paths, workflow_paths = self.activation_paths()
        self.assertTrue(all('learned-' in p for p in node_paths + workflow_paths))
        self.assertFalse((self.root / 'plugin-data').exists())
        self.assertFalse(list(self.root.glob('**/*receipt*')))
        self.assertTrue(all('workflow_id' in json.loads((self.root / p / 'workflow.json').read_text())
                            for p in workflow_paths))

    def test_activation_is_hash_idempotent(self):
        proposal = self.cat.propose(self.candidate())
        first = self.cat.activate(proposal['proposal_hash'], bound(proposal))
        before = {p: p.read_bytes() for p in self.root.rglob('*.json')}
        second = self.cat.activate(proposal['proposal_hash'], bound(proposal))
        self.assertTrue(second['activated'])
        self.assertTrue(second['idempotent'])
        self.assertEqual(first['candidate_hash'], second['candidate_hash'])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*.json')})

    def test_activation_refuses_core_proposal(self):
        proposal = self.cat.propose(self.candidate(target='core'))
        result = self.cat.activate(proposal['proposal_hash'], bound(proposal))
        self.assertFalse(result['activated'])
        self.assertEqual(self.activation_paths(), ([], []))

    def test_executable_source_is_prepared_but_never_autoactivated(self):
        candidate = self.candidate(new_nodes=[{
            'node_id': 'learned-tool', 'title': 'Tool', 'guide': 'Run the reviewed helper.',
            'executable': True, 'source': 'helper.py', 'content': 'print("reviewed")'}])
        proposal = self.cat.propose(candidate)
        refused = self.cat.activate(proposal['proposal_hash'], bound(proposal))
        self.assertFalse(refused['activated'])
        self.assertIn('executable', ' '.join(refused['reasons']))
        self.assertEqual(self.activation_paths(), ([], []))
        prepared = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(prepared['prepared'])
        self.assertEqual(prepared['workflow_paths'], [])
        node_paths, workflow_paths = self.activation_paths()
        self.assertEqual(workflow_paths, [])
        self.assertTrue(node_paths)
        self.assertTrue((self.root / node_paths[0] / 'helper.py').is_file())
        node_meta = json.loads((self.root / node_paths[0] / 'node.json').read_text())
        self.assertTrue(node_meta['executable'])
        self.assertNotIn('learned-', ' '.join(workflow_paths))

    def test_prepared_script_cannot_be_promoted_by_neutral_candidate(self):
        executable = self.candidate(new_nodes=[{
            'node_id': 'learned-tool', 'title': 'Tool', 'guide': 'Run the reviewed helper.',
            'executable': True, 'source': 'helper.py', 'content': 'print("reviewed")'}])
        proposal = self.cat.propose(executable)
        self.cat.prepare(proposal['proposal_hash'])
        neutral = self.cat.materialize(['contract', 'learned-tool', 'test'], 'Promote', 'research')
        with self.assertRaises(ValueError):
            self.cat.propose(neutral)

    def test_activated_workflow_is_routable_but_validate_stays_clean(self):
        proposal = self.cat.propose(self.candidate())
        self.cat.activate(proposal['proposal_hash'], bound(proposal))
        report = self.cat.validate()
        self.assertTrue(report['valid'], report['errors'])
        workflow_id = 'learned-' + proposal['candidate_hash'][:8]
        self.assertIn(workflow_id, report['workflows'])
        choices = [c['id'] for c in self.cat.menu('research', tier='standard')['choices']]
        self.assertIn(workflow_id, choices)

    def test_frozen_selection_is_not_changed_by_activation(self):
        before = self.cat.page('build-app')
        stable = ('workflow_id', 'page_id', 'node_id', 'next', 'content_hash')
        proposal = self.cat.propose(self.candidate())
        self.cat.activate(proposal['proposal_hash'], bound(proposal))
        after = self.cat.page('build-app')
        self.assertEqual({k: before[k] for k in stable}, {k: after[k] for k in stable})

    def test_activation_bounds_learned_node_size(self):
        candidate = self.candidate(new_nodes=[{
            'node_id': 'learned-huge', 'title': 'Huge', 'guide': 'x' * (self.mod.MAX_GUIDE_BYTES + 1),
            'executable': False}])
        with self.assertRaises(ValueError):
            self.cat.propose(candidate)


class ReflectionContract(LearningFixture):
    def test_reflection_without_validated_evidence_is_insufficient(self):
        result = self.cat.reflect({'workflow_id': 'build-app', 'action': 'keep'})
        self.assertEqual(result['verdict'], 'insufficient-evidence')

    def test_reflection_core_suggestion_becomes_proposal_not_self_update(self):
        result = self.cat.reflect({'workflow_id': 'build-app', 'action': 'core-proposal',
                                   'target': 'core'}, evidence())
        self.assertEqual(result['verdict'], 'core-proposal')
        self.assertTrue(result['requires_independent_review'])

    def test_reflection_measured_reduction_yields_child_candidate(self):
        result = self.cat.reflect({
            'workflow_id': 'build-app', 'action': 'create-child',
            'node_sequence': ['contract', 'test', 'delivery'],
            'instruction_bytes_before': 2000, 'instruction_bytes_after': 1200,
            'quality_not_degraded': True}, evidence())
        self.assertEqual(result['verdict'], 'create-child')
        self.assertTrue(result['candidate_hash'])

    def test_reflection_keep_does_not_require_a_hypothetical_improvement(self):
        facts = evidence(metrics={'instruction_bytes_before': 1000, 'instruction_bytes_after': 1000,
                                  'steps_before': 4, 'steps_after': 4})
        result = self.cat.reflect({'action': 'keep'}, facts)
        self.assertEqual(result['verdict'], 'keep')

    def test_reflection_no_measurable_gain_defaults_to_keep(self):
        result = self.cat.reflect({'workflow_id': 'build-app', 'action': 'keep'}, evidence())
        self.assertEqual(result['verdict'], 'keep')


if __name__ == '__main__':
    unittest.main()

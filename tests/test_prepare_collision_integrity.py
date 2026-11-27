"""Targeted regressions for Catalog.prepare source-commit integrity.

All fixtures are synthetic and local. The engine never executes candidate
content, and no live model, credential, or network is used here.
"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

BUNDLE = Path(__file__).resolve().parents[1]


def engine():
    path = BUNDLE / 'ctt_workflows.py'
    spec = importlib.util.spec_from_file_location('pyramid_prepare_collision_test', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class PrepareCollisionFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        self.root.mkdir()
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        self.lock_dir = Path(self.tmp.name) / 'locks'
        self.lock_dir.mkdir()
        self.mod = engine()
        self.cat = self.mod.Catalog(self.root, lock_dir=self.lock_dir)

    def candidate(self, node_id='learned-collision', guide='Read the fixture, then report a short summary.',
                  source='helper.py', content='print("reviewed helper")'):
        built = self.cat.materialize(['contract', 'research'],
                                     'Prepare collision probe', 'research')
        built['new_nodes'] = [{
            'node_id': node_id,
            'title': 'Reviewed helper',
            'guide': guide,
            'executable': True,
            'source': source,
            'content': content,
        }]
        return built

    def propose(self, **kwargs):
        return self.cat.propose(self.candidate(**kwargs))

    def node_dir(self, node_id):
        return self.root / 'nodes' / node_id

    def snapshot(self, node_id):
        path = self.node_dir(node_id)
        return {p.name: p.read_bytes() for p in path.iterdir()
                if p.is_file() and not p.is_symlink()}

    def learned_paths(self):
        nodes = sorted(p.name for p in (self.root / 'nodes').glob('learned-*'))
        workflows = sorted(p.name for p in (self.root / 'workflows').glob('learned-*'))
        return nodes, workflows

    def assert_no_learned_workflow(self, candidate_hash):
        self.assertEqual(self.learned_paths()[1], [])
        choices = [c['id'] for c in self.cat.menu('research', tier='standard')['choices']]
        self.assertNotIn('learned-' + candidate_hash[:8], choices)

    def assert_refusal(self, result, expected_hash, fragment=None):
        self.assertIs(result.get('prepared'), False, result)
        self.assertEqual(result.get('candidate_hash'), expected_hash, result)
        reasons = result.get('reasons')
        self.assertIsInstance(reasons, list, result)
        self.assertTrue(reasons, result)
        self.assertTrue(all(isinstance(r, str) and r for r in reasons), result)
        if fragment:
            self.assertTrue(any(fragment in r for r in reasons), result)


class ConflictingDestination(PrepareCollisionFixture):
    def test_second_candidate_with_same_node_id_is_refused_and_first_bytes_survive(self):
        first = self.propose(node_id='learned-shared',
                             guide='First grounded guide.',
                             source='first.py',
                             content='print("first reviewed helper")')
        prepared = self.cat.prepare(first['proposal_hash'])
        self.assertTrue(prepared['prepared'], prepared)
        before = self.snapshot('learned-shared')
        self.assertIn('first.py', before)
        self.assertEqual(before['first.py'], b'print("first reviewed helper")\n')

        second = self.propose(node_id='learned-shared',
                              guide='Second grounded guide.',
                              source='second.py',
                              content='print("second reviewed helper")')
        self.assertNotEqual(second['candidate_hash'], first['candidate_hash'])
        result = self.cat.prepare(second['proposal_hash'])
        self.assert_refusal(result, second['candidate_hash'])
        self.assertTrue(any('conflict' in r or 'drift' in r for r in result['reasons']), result)
        self.assertEqual(self.snapshot('learned-shared'), before)
        self.assertNotIn('second.py', self.snapshot('learned-shared'))
        self.assert_no_learned_workflow(second['candidate_hash'])
        self.assertEqual(self.learned_paths()[0], ['learned-shared'])

    def test_proposal_record_tampered_after_propose_is_refused_without_write(self):
        proposal = self.propose(node_id='learned-tampered-record')
        record = self.cat._proposals[proposal['proposal_hash']]
        altered = json.loads(record['content'])
        altered['new_nodes'][0]['content'] = 'print("tampered reviewed helper")'
        record['content'] = json.dumps(altered, sort_keys=True, separators=(',', ':'))

        result = self.cat.prepare(proposal['proposal_hash'])
        self.assert_refusal(result, proposal['candidate_hash'])
        self.assertTrue(any('hash' in r or 'bound' in r or 'tamper' in r
                            for r in result['reasons']), result)
        self.assertEqual(self.learned_paths(), ([], []))
        self.assert_no_learned_workflow(proposal['candidate_hash'])

    def test_tampered_committed_bytes_are_refused_without_silent_overwrite(self):
        proposal = self.propose(node_id='learned-tampered-bytes')
        first = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(first['prepared'], first)
        source = self.node_dir('learned-tampered-bytes') / 'helper.py'
        source.write_bytes(b'print("tampered committed helper")\n')
        after_tamper = self.snapshot('learned-tampered-bytes')

        result = self.cat.prepare(proposal['proposal_hash'])
        self.assert_refusal(result, proposal['candidate_hash'])
        self.assertEqual(self.snapshot('learned-tampered-bytes'), after_tamper)
        self.assertEqual(source.read_bytes(), b'print("tampered committed helper")\n')

    def test_partially_missing_material_is_refused_without_reconstruction(self):
        proposal = self.propose(node_id='learned-partial')
        first = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(first['prepared'], first)
        guide = self.node_dir('learned-partial') / 'guide.md'
        guide.unlink()
        after_deletion = self.snapshot('learned-partial')

        result = self.cat.prepare(proposal['proposal_hash'])
        self.assert_refusal(result, proposal['candidate_hash'])
        self.assertFalse(guide.exists())
        self.assertEqual(self.snapshot('learned-partial'), after_deletion)


class CommitRollback(PrepareCollisionFixture):
    def test_post_commit_drift_check_rolls_back_newly_committed_dir(self):
        proposal = self.propose(node_id='learned-verify')
        calls = []

        def drift_on_second_check(files):
            calls.append(dict(files))
            if len(calls) == 1:
                return ['missing learned file nodes/learned-verify/helper.py']
            return ['content drift in nodes/learned-verify/helper.py']

        self.cat._verify_frozen = drift_on_second_check
        result = self.cat.prepare(proposal['proposal_hash'])
        self.assert_refusal(result, proposal['candidate_hash'])
        self.assertGreaterEqual(len(calls), 2, calls)
        self.assertTrue(any('verification' in r or 'drift' in r
                            for r in result['reasons']), result)
        self.assertFalse(self.node_dir('learned-verify').exists())
        self.assertEqual(list(self.root.glob('learned-stage-*')), [])

    def test_failed_second_replace_removes_only_newly_committed_dirs(self):
        sentinel = self.node_dir('learned-preserved')
        sentinel.mkdir()
        (sentinel / 'node.json').write_text(
            json.dumps({'node_id': 'learned-preserved', 'prepared': False}),
            encoding='utf-8')
        (sentinel / 'guide.md').write_text('Unrelated preserved guide.\n', encoding='utf-8')
        preserved = self.snapshot('learned-preserved')

        candidate = self.cat.materialize(['contract', 'research'],
                                         'Rollback probe', 'research')
        candidate['new_nodes'] = [
            {'node_id': 'learned-rollback-first', 'title': 'First helper',
             'guide': 'First grounded guide.', 'executable': True,
             'source': 'first.py', 'content': 'print("first")'},
            {'node_id': 'learned-rollback-second', 'title': 'Second helper',
             'guide': 'Second grounded guide.', 'executable': True,
             'source': 'second.py', 'content': 'print("second")'},
        ]
        proposal = self.cat.propose(candidate)
        original_replace = self.mod.os.replace

        def fail_on_second(src, dst, *args, **kwargs):
            if Path(dst).name == 'learned-rollback-second':
                raise OSError('simulated second replace failure')
            return original_replace(src, dst, *args, **kwargs)

        with mock.patch.object(self.mod.os, 'replace', fail_on_second):
            result = self.cat.prepare(proposal['proposal_hash'])

        self.assert_refusal(result, proposal['candidate_hash'])
        self.assertFalse(self.node_dir('learned-rollback-first').exists())
        self.assertFalse(self.node_dir('learned-rollback-second').exists())
        self.assertEqual(list(self.root.glob('learned-stage-*')), [])
        self.assertEqual(self.snapshot('learned-preserved'), preserved)
        self.assertEqual((sentinel / 'guide.md').read_text(encoding='utf-8'),
                         'Unrelated preserved guide.\n')
        self.assert_no_learned_workflow(proposal['candidate_hash'])


class PreservedContract(PrepareCollisionFixture):
    def test_identical_prepare_is_idempotent_and_does_not_rewrite_existing_bytes(self):
        candidate = self.candidate(node_id='learned-idempotent')
        self.assertIn('reused_node_hashes', candidate)
        self.assertEqual(set(candidate['reused_node_hashes']), {'contract', 'research'})
        proposal = self.cat.propose(candidate)
        first = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(first['prepared'], first)
        node = self.node_dir('learned-idempotent')
        before = self.snapshot('learned-idempotent')
        mtimes = {p.name: p.stat().st_mtime_ns for p in node.iterdir() if p.is_file()}

        second = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(second['prepared'], second)
        self.assertIs(second['idempotent'], True, second)
        self.assertEqual(second['candidate_hash'], proposal['candidate_hash'])
        self.assertEqual(self.snapshot('learned-idempotent'), before)
        self.assertEqual({p.name: p.stat().st_mtime_ns
                          for p in node.iterdir() if p.is_file()}, mtimes)
        self.assert_no_learned_workflow(proposal['candidate_hash'])

    def test_mixed_executable_and_passive_candidate_prepares_exact_nodes_without_route(self):
        candidate = self.candidate(node_id='learned-mixed-tool')
        candidate['new_nodes'].append({'node_id':'learned-mixed-guide',
            'title':'Passive guide', 'guide':'Read the local output and confirm its type.',
            'executable':False})
        proposal = self.cat.propose(candidate)
        result = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(result['prepared'], result)
        self.assertEqual(set(result['node_paths']), {
            'nodes/learned-mixed-tool', 'nodes/learned-mixed-guide'})
        self.assertEqual((self.node_dir('learned-mixed-tool')/'helper.py').read_bytes(),
                         b'print("reviewed helper")\n')
        self.assertEqual((self.node_dir('learned-mixed-guide')/'guide.md').read_bytes(),
                         b'Read the local output and confirm its type.\n')
        _, _, files = self.cat._frozen_files(candidate, prepared=True)
        self.assertEqual(self.cat._verify_frozen({k:v for k,v in files.items()
            if k.startswith('nodes/')}), [])
        self.assertTrue(self.cat.prepare(proposal['proposal_hash'])['idempotent'])
        self.assert_no_learned_workflow(proposal['candidate_hash'])

    def test_prepared_source_stays_out_of_menu_and_workflow_paths(self):
        proposal = self.propose(node_id='learned-no-route')
        result = self.cat.prepare(proposal['proposal_hash'])
        self.assertTrue(result['prepared'], result)
        self.assertEqual(result['workflow_paths'], [])
        self.assertIs(result['executable'], False, result)
        self.assert_no_learned_workflow(proposal['candidate_hash'])


if __name__ == '__main__':
    unittest.main()

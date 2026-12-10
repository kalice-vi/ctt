"""Activation authority race: every source write must follow a serialized check.

The registry (real SQLite), journal, decisions and catalog files are real; test
doubles only pause threads at precise boundaries or shape typed choices.
"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from test_host_integration import HostContext
from test_workflow_integration import fake_choice

B = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


WS = load('authority_race_workflow_service', B / 'ctt_workflow_service.py').WorkflowService


class CountingRegistry:
    """Count authority transactions; delegate every real operation unchanged."""

    def __init__(self, delegate):
        self._delegate = delegate
        self.commits = 0
        self.expected = None

    def commit_workflow_activation(self, mission_id, expected, callback):
        self.commits += 1
        self.expected = expected
        return self._delegate.commit_workflow_activation(mission_id, expected, callback)

    def __getattr__(self, name):
        return getattr(self._delegate, name)


class PausedRegistry(CountingRegistry):
    """Hold the commit boundary so the task authority can be invalidated."""

    def __init__(self, delegate, entered, release):
        super().__init__(delegate)
        self._entered = entered
        self._release = release

    def commit_workflow_activation(self, mission_id, expected, callback):
        self._entered.set()
        if not self._release.wait(10):
            raise AssertionError('activation commit was never released')
        return super().commit_workflow_activation(mission_id, expected, callback)


class ActivationAuthorityRace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.host = load('authority_race_host', B / 'ctt_host.py')
        self.bundle = Path(self.tmp.name) / 'bundle'
        self.bundle.mkdir()
        shutil.copy2(B / 'ctt_workflows.py', self.bundle / 'ctt_workflows.py')
        (self.bundle / 'scripts').mkdir(exist_ok=True)
        shutil.copy2(B / 'scripts/privacy_scan.py', self.bundle / 'scripts/privacy_scan.py')
        shutil.copytree(B / 'nodes', self.bundle / 'nodes')
        shutil.copytree(B / 'workflows', self.bundle / 'workflows')

        def isolated_service(secret_scope=None):
            return WS(self.bundle, self.host.root(), self.host.registry(),
                      self.host.helper(), secret_scope)
        patcher = patch.object(self.host, 'service', isolated_service)
        patcher.start()
        self.addCleanup(patcher.stop)
        ctx = HostContext()
        self.host.register(ctx)
        ctx.hooks['pre_llm_call'](
            session_id='s', user_message='Create a reusable data report script',
            is_first_turn=True, turn_id='t', task_id='host-s')
        self.r = self.host.registry()
        self.mid = self.r.resolve(session_id='s', host_task_id='host-s')['mission_id']
        self.r.enable_pyramid(self.mid)
        self.r.append_decision(self.mid, {
            'request_id': 'real-gate', 'step': 'gate', 'status': 'succeeded',
            'actual_model': 'gemini-decision-1', 'inference_succeeded': True,
            'decision_valid': True, 'test_mode': False,
            'result': {'decision': 'NEW', 'needs_review': False}})
        self.r.route_task(self.mid)
        self.helper = self.host.helper()
        self.service = isolated_service()
        self.observations = 0

    def state(self):
        return self.r.get(self.mid)

    def choose(self, decision, prefix, action, args=None):
        fixture = fake_choice(decision, prefix)
        with patch.object(self.helper, 'choose_options', fixture):
            result = getattr(self.service, action)(self.state(), args or {})
        return result, fixture

    def select_path(self):
        # Main-owned choice; no Decision auto-selection is exercised here.
        self.service.menu(self.state(), {})
        first = self.service.select(self.state(), {'choice_id': 'general',
            'rationale': 'Main selects the family covering the whole task.'})
        self.assertEqual(first['kind'], 'gate')
        leaf = self.service.select(self.state(), {'choice_id': 'general-json-check',
            'rationale': 'Main selects the workflow covering dependencies and outcomes.'})
        self.assertEqual(leaf['kind'], 'workflow')
        return leaf['state']

    def observe(self, facts, call_id=None):
        self.observations += 1
        call_id = call_id or 'observed-authority-%d' % self.observations
        result = dict(facts)
        result.setdefault('verdict', 'pass')
        result.setdefault('exit_code', 0)
        self.r.record_tool('s', 'host-s', 'terminal', {'facts': facts}, result, call_id)
        return call_id

    def walk(self, state):
        while True:
            out = self.service.page(state)
            state = out['state']
            source = self.observe({'label': 'page-' + out['page']['page_id']})
            out = self.service.next(state, {'source_tool_call_ids': [source]})
            state = out['state']
            if out['current_page'] is None:
                return state

    def verified(self, state):
        source = self.observe({'label': 'artifact-check'})
        return self.r.checkpoint(self.mid, 'verification', {
            'result': 'pass', 'gaps': [],
            'checks': [{'id': 'artifact', 'verdict': 'pass', 'source_tool_call_id': source}]})

    def invalidate(self):
        """A real failed observed check, then a real failing verification event."""
        failed = self.observe({'label': 'failed-verification', 'verdict': 'fail',
                               'exit_code': 1}, 'authority-failed-check')
        return self.r.checkpoint(self.mid, 'verification', {
            'result': 'fail',
            'checks': [{'id': 'failed', 'verdict': 'fail',
                        'source_tool_call_id': failed}],
            'gaps': [{'id': 'failed-check', 'blocking': True}]})

    def prepare(self, new_nodes=None):
        state = self.walk(self.select_path())
        state = self.verified(state)
        reflected, _ = self.choose('create_child', 'authority-fit', 'reflect')
        state = reflected['state']
        args = {'node_sequence': ['contract', 'test'], 'title': 'Authority race path'}
        if new_nodes:
            args['new_nodes'] = new_nodes
        out = self.service.propose(state, args)
        return self.state(), out['candidate_hash']

    def activate_evidence(self, candidate_hash):
        checks = []
        for label in ('review', 'test'):
            source = self.observe({'candidate_hash': candidate_hash,
                                   'verdict': 'pass', 'label': label})
            checks.append({'id': label, 'verdict': 'pass',
                           'source_tool_call_id': source,
                           'candidate_hash': candidate_hash})
        independent = self.observe({'candidate_hash': candidate_hash,
                                    'verdict': 'pass', 'reviewer': 'test-observer'})
        return {'candidate_hash': candidate_hash, 'checks': checks,
                'independent_test': {'candidate_hash': candidate_hash,
                                     'verdict': 'pass',
                                     'source_tool_call_id': independent,
                                     'reviewer': 'test-observer'}}

    def learned_paths(self):
        nodes = sorted(str(p.relative_to(self.bundle))
                       for p in (self.bundle / 'nodes').glob('learned-*'))
        workflows = sorted(str(p.relative_to(self.bundle))
                           for p in (self.bundle / 'workflows').glob('learned-*'))
        return nodes, workflows

    def test_stale_snapshot_cannot_route_learned_source_after_real_verify_fail(self):
        snapshot, candidate_hash = self.prepare()
        evidence = self.activate_evidence(candidate_hash)
        before_nodes, before_workflows = self.learned_paths()
        before_revision = self.service.catalog._revision()
        entered, release = threading.Event(), threading.Event()
        spy = PausedRegistry(self.r, entered, release)
        self.service.r = spy
        outcomes = []

        def worker():
            try:
                outcomes.append({'ok': True,
                                 'result': self.service.activate(snapshot, {'evidence': evidence})})
            except Exception as exc:
                outcomes.append({'ok': False, 'error': str(exc), 'type': type(exc).__name__})

        thread = threading.Thread(target=worker, name='stale-activation')
        thread.start()
        try:
            self.assertTrue(entered.wait(6), 'service never reached the commit boundary')
            invalidated = self.invalidate()
            self.assertFalse(invalidated['pyramid']['reflection'].get('current'))
        finally:
            release.set()
        thread.join(15)
        self.assertFalse(thread.is_alive(), 'activation did not finish')
        self.assertEqual(len(outcomes), 1)
        self.assertFalse(outcomes[0]['ok'], outcomes)
        self.assertIn('verification', outcomes[0]['error'].lower(), outcomes)
        self.assertEqual(spy.commits, 1)
        self.assertEqual(spy.expected['candidate_hash'], candidate_hash)
        self.assertEqual(spy.expected['reflection_request_id'],
                         snapshot['pyramid']['reflection']['request_id'])
        self.assertEqual(spy.expected['verification_fingerprint'],
                         self.r.verification_fingerprint(snapshot))
        self.assertEqual(self.learned_paths(), (before_nodes, before_workflows))
        self.assertEqual(self.service.catalog._revision(), before_revision)
        frozen = self.state()['pyramid']['candidate']
        self.assertEqual(frozen['id'], candidate_hash)
        self.assertFalse(frozen.get('activated'))
        self.assertFalse(self.state()['pyramid']['reflection'].get('current'))

    def test_invalidation_during_callback_serializes_after_activation(self):
        state, candidate_hash = self.prepare()
        evidence = self.activate_evidence(candidate_hash)
        spy = CountingRegistry(self.r)
        self.service.r = spy
        threads = []
        failures = []
        attempting = threading.Event()
        invalidated = threading.Event()
        original = self.service.catalog.activate

        def invalidate_during_callback(*args, **kwargs):
            def worker():
                attempting.set()
                try:
                    self.invalidate()
                except Exception as exc:
                    failures.append('%s: %s' % (type(exc).__name__, exc))
                finally:
                    invalidated.set()
            thread = threading.Thread(target=worker, name='concurrent-invalidation')
            threads.append(thread)
            thread.start()
            self.assertTrue(attempting.wait(6), 'invalidation never started')
            time.sleep(0.1)
            self.assertFalse(invalidated.is_set(),
                             'invalidation committed before the activation transaction')
            return original(*args, **kwargs)

        with patch.object(self.service.catalog, 'activate', invalidate_during_callback):
            result = self.service.activate(self.state(), {'evidence': evidence})
        for thread in threads:
            thread.join(15)
            self.assertFalse(thread.is_alive(), 'invalidation deadlocked behind activation')
        self.assertEqual(failures, [])
        self.assertTrue(result['activated'], result)
        self.assertEqual(spy.commits, 1)
        nodes, workflows = self.learned_paths()
        self.assertTrue(any('learned-' in p for p in workflows), (nodes, workflows))
        activated = self.state()
        self.assertTrue(activated['pyramid']['candidate']['activated'])
        self.assertFalse(activated['pyramid']['reflection'].get('current'))

    def test_executable_preparation_uses_commit_api_and_leaves_state_unchanged(self):
        _, candidate_hash = self.prepare(new_nodes=[{
            'node_id': 'learned-authority-tool', 'title': 'Tool',
            'guide': 'Run the reviewed helper.', 'executable': True,
            'source': 'helper.py', 'content': 'print("reviewed")'}])
        evidence = self.activate_evidence(candidate_hash)
        spy = CountingRegistry(self.r)
        self.service.r = spy
        before = self.state()
        result = self.service.activate(before, {'evidence': evidence})
        self.assertFalse(result.get('activated'), result)
        self.assertTrue(result['prepared'], result)
        self.assertEqual(spy.commits, 1)
        after = self.state()
        self.assertEqual(after['checkpoint_version'], before['checkpoint_version'])
        self.assertFalse(after['pyramid']['candidate'].get('activated'))
        self.assertEqual(after['pyramid']['candidate']['id'], candidate_hash)
        self.assertEqual(self.learned_paths()[1], [])
        nodes = self.learned_paths()[0]
        self.assertTrue(any('learned-authority-tool' in p for p in nodes), nodes)

    def test_repeat_activation_rechecks_source_without_duplicate_checkpoint(self):
        _, candidate_hash = self.prepare()
        evidence = self.activate_evidence(candidate_hash)
        first = self.service.activate(self.state(), {'evidence': evidence})
        self.assertTrue(first['activated'], first)
        before = self.state()
        before_events = self.r.journal(self.mid)
        with patch.object(self.service.catalog, 'activate', wraps=self.service.catalog.activate) as activate:
            second = self.service.activate(before, {'evidence': evidence})
        self.assertTrue(second['activated'], second)
        self.assertTrue(second['idempotent'], second)
        self.assertEqual(activate.call_count, 1, 'idempotence must still check actual source bytes')
        after = self.state()
        self.assertEqual(after['checkpoint_version'], before['checkpoint_version'])
        self.assertEqual(after['pyramid']['candidate'], before['pyramid']['candidate'])
        self.assertEqual(len(self.r.journal(self.mid)), len(before_events))
        events = [row for row in self.r.journal(self.mid) if row.get('event_key') == 'activation:' + candidate_hash]
        self.assertEqual(len(events), 1)

    def test_missing_observed_source_refuses_before_any_commit(self):
        snapshot, candidate_hash = self.prepare()
        evidence = self.activate_evidence(candidate_hash)
        evidence['checks'][0]['source_tool_call_id'] = 'invented-source'
        spy = CountingRegistry(self.r)
        self.service.r = spy
        with self.assertRaisesRegex(ValueError, 'authoritative observation'):
            self.service.activate(snapshot, {'evidence': evidence})
        self.assertEqual(spy.commits, 0)
        self.assertEqual(self.learned_paths()[1], [])
        self.assertFalse(self.state()['pyramid']['candidate'].get('activated'))


if __name__ == '__main__':
    unittest.main(verbosity=2)

"""Concurrency and revision-binding integration tests for WorkflowService.

Test doubles shape decisions only; the runtime journal, SQLite checkpoints and
catalog source files are real. No network or private profile state is used.
"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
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


WS = load('concurrency_workflow_service', B / 'ctt_workflow_service.py').WorkflowService


def engine_evidence(candidate_hash):
    """Shape accepted by Catalog.activate; provenance is observed in the test."""
    return {
        'validated': True, 'accepted': True, 'quality_not_degraded': True,
        'privacy_ok': True, 'approval_ok': True, 'invariants_ok': True,
        'validation_source': 'parent-integration',
        'candidate_hash': candidate_hash,
        'checks': [{'id': 'static', 'verdict': 'pass',
                    'source_tool_call_id': 'engine-static', 'candidate_hash': candidate_hash},
                   {'id': 'behavior', 'verdict': 'pass',
                    'source_tool_call_id': 'engine-behavior', 'candidate_hash': candidate_hash}],
        'metrics': {'instruction_bytes_before': 2000, 'instruction_bytes_after': 1200,
                    'steps_before': 5, 'steps_after': 3},
        'independent_test': {'candidate_hash': candidate_hash, 'verdict': 'pass',
                             'source_tool_call_id': 'engine-independent',
                             'reviewer': 'test-observer'},
    }


class GatedRegistry:
    """Delegate everything; force A's candidate checkpoint before B's."""

    def __init__(self, delegate, name, first_done):
        self._delegate = delegate
        self._name = name
        self._first_done = first_done

    def checkpoint(self, mission_id, kind, payload, event_key=''):
        if kind == 'workflow_candidate':
            if self._name == 'A':
                try:
                    return self._delegate.checkpoint(mission_id, kind, payload, event_key)
                finally:
                    self._first_done.set()
            if not self._first_done.wait(15):
                raise AssertionError('first candidate checkpoint timed out')
        return self._delegate.checkpoint(mission_id, kind, payload, event_key)

    def __getattr__(self, name):
        return getattr(self._delegate, name)


class ServiceConcurrencyIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.host = load('concurrency_host', B / 'ctt_host.py')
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
        self.service.menu(self.state(), {})
        first = self.service.select(self.state(), {'choice_id': 'general',
            'rationale': 'Main selects the family covering the whole task.'})
        self.assertEqual(first['kind'], 'gate')
        leaf = self.service.select(self.state(), {'choice_id': 'general-json-check',
            'rationale': 'Main selects the workflow covering dependencies and outcomes.'})
        self.assertEqual(leaf['kind'], 'workflow')
        return leaf['state']

    def observe(self, facts):
        self.observations += 1
        call_id = 'observed-concurrency-%d' % self.observations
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

    def test_final_fit_binds_frozen_revision_after_unrelated_activation(self):
        state = self.walk(self.select_path())
        state = self.verified(state)
        selection = state['pyramid']['selection']
        before_revision = selection['revision']
        before_hash = selection['content_hash']

        learned = self.service.catalog.materialize(
            ['contract', 'test', 'delivery'], 'Unrelated learned path', 'general')
        proposal = self.service.catalog.propose(learned)
        activated = self.service.catalog.activate(
            proposal['proposal_hash'], engine_evidence(proposal['candidate_hash']))
        self.assertTrue(activated['activated'], activated.get('reasons'))
        self.assertNotEqual(self.service._revision(), before_revision)

        fit, fixture = self.choose('keep', 'fit-after-growth', 'reflect')
        self.assertEqual(fit['action'], 'keep')
        self.assertEqual(fixture.calls[0]['evidence']['revision'], before_revision)
        self.assertEqual(self.state()['pyramid']['reflection']['revision'], before_revision)
        self.assertEqual(
            self.service.catalog.page(selection['workflow_id'],
                                      selection['first_page'])['content_hash'],
            before_hash)

    def test_reflect_still_rejects_changed_selected_content(self):
        state = self.walk(self.select_path())
        state = self.verified(state)
        selection = state['pyramid']['selection']
        page_path = self.bundle / 'workflows' / selection['workflow_id'] / (
            selection['first_page'] + '.json')
        page = json.loads(page_path.read_text(encoding='utf-8'))
        page['title'] = 'Changed after selection'
        page_path.write_text(json.dumps(page, indent=2), encoding='utf-8')

        with self.assertRaisesRegex(ValueError, r'content changed|selection is frozen'):
            self.choose('keep', 'fit-after-drift', 'reflect')

    def test_concurrent_propose_keeps_authoritative_content_addressed_candidate(self):
        state = self.walk(self.select_path())
        state = self.verified(state)
        state, _ = self.choose('create_child', 'fit-race', 'reflect')
        snapshot = self.state()
        self.assertTrue(snapshot['pyramid']['reflection']['current'])

        both_saved = threading.Barrier(2, timeout=15)
        first_checkpoint = threading.Event()

        def worker(name, title):
            service = WS(self.bundle, self.host.root(), self.r, self.helper, None)
            service.r = GatedRegistry(self.r, name, first_checkpoint)
            original = service._save_candidate

            def save_and_barrier(mission_id, record, **kwargs):
                result = original(mission_id, record, **kwargs)
                both_saved.wait()
                return result
            service._save_candidate = save_and_barrier
            try:
                out = service.propose(snapshot, {'node_sequence': ['contract', 'test'],
                                                 'title': title})
                return {'name': name, 'ok': True, 'hash': out['candidate_hash'],
                        'proposal': out['proposal_hash'], 'result': out}
            except Exception as exc:  # captured; never silently dropped
                return {'name': name, 'ok': False, 'error': str(exc)}

        outcomes = []
        threads = [threading.Thread(target=lambda n=n, t=t: outcomes.append(worker(n, t)),
                                    args=(), name='propose-' + n)
                   for n, t in (('A', 'Candidate A'), ('B', 'Candidate B'))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(30)
            self.assertFalse(thread.is_alive(), 'propose worker did not finish')

        self.assertEqual(len(outcomes), 2)
        accepted = [o for o in outcomes if o['ok']]
        rejected = [o for o in outcomes if not o['ok']]
        self.assertEqual(len(accepted), 1, outcomes)
        self.assertEqual(len(rejected), 1, outcomes)
        self.assertEqual(accepted[0]['name'], 'A', outcomes)
        self.assertIn('Only one candidate', rejected[0]['error'], outcomes)

        frozen = self.state()['pyramid']['candidate']
        self.assertEqual(frozen['id'], accepted[0]['hash'])
        self.assertEqual(frozen['proposal_hash'], accepted[0]['proposal'])
        mission_dir = Path(self.host.root()) / 'missions' / self.mid
        content_files = sorted(p.name for p in mission_dir.glob('workflow-candidate-*.json'))
        self.assertEqual(len(content_files), 1, content_files)
        self.assertEqual(content_files[0], 'workflow-candidate-' + accepted[0]['proposal'] + '.json')
        alias = json.loads((mission_dir / 'workflow-candidate.json').read_text(encoding='utf-8'))
        self.assertEqual(alias['candidate_hash'], accepted[0]['hash'])

        # A fresh service must recover from the state's frozen proposal hash,
        # not from whichever worker happened to write a shared filename last.
        recovered = WS(self.bundle, self.host.root(), self.r, self.helper, None)
        record = recovered._load_candidate(self.mid, self.state())
        self.assertEqual(record['candidate_hash'], accepted[0]['hash'])
        activated = recovered.activate(
            self.state(), {'evidence': self.activate_evidence(accepted[0]['hash'])})
        self.assertTrue(activated['activated'], activated.get('reasons'))
        self.assertIn(accepted[0]['hash'][:8], activated['workflow_id'])


if __name__ == '__main__':
    unittest.main(verbosity=2)

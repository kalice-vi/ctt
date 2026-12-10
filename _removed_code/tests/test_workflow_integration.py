"""End-to-end pyramid workflow integration through the native host tool.

Test doubles below only shape receipts; they never count as real inference.
They exist to exercise binding, evidence and journal invariants deterministically.
"""
import hashlib
import importlib.util
import io
import json
import os
import shutil
from contextlib import redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_host_integration import HostContext

B = Path(__file__).resolve().parents[1]


def module(name, path=None):
    spec = importlib.util.spec_from_file_location(name, path or (B / (name + '.py')))
    obj = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = obj
    spec.loader.exec_module(obj)
    return obj


WS = module('integration_workflow_service', B / 'ctt_workflow_service.py').WorkflowService
DEC = module('integration_decision_call', B / 'skills/ctt/decisions/decision_call.py')


def fake_choice(decision, request_id='wf-req', *, test_mode=False, needs_review=False):
    """A deterministic fixture for helper.choose_options with a live-shaped receipt."""
    calls = []

    def fake(options=None, evidence=None, phase='workflow_gate', mission_id=None, **kw):
        opts = dict(options or {})
        if decision not in opts:
            raise AssertionError('fixture decision %r not offered: %s' % (decision, sorted(opts)))
        ev = dict(evidence or {})
        fingerprint = hashlib.sha256(json.dumps(
            {'phase': phase, 'question_id': kw.get('question_id'),
             'menu': opts, 'feature_contract': ev},
            sort_keys=True, separators=(',', ':'), ensure_ascii=False, default=str).encode()).hexdigest()
        rid = '%s-%d' % (request_id, len(calls))
        receipt = {
            'request_id': rid, 'timestamp': '2026-01-01T00:00:00+00:00',
            'phase': phase, 'step': phase, 'status': 'succeeded',
            'actual_model': 'gemini-decision-1',
            'endpoint': 'https://generativelanguage.googleapis.com/v1beta/decisions',
            'inference_succeeded': not test_mode, 'decision_valid': not test_mode,
            'test_mode': test_mode, 'native_decisions': True,
            'network_called': not test_mode,
            'http_status': None if test_mode else 200,
            'input_fingerprint': fingerprint, 'feature_contract': ev,
            'option_ids': sorted(opts), 'option_criteria': opts, 'question_id': kw.get('question_id'),
            'criteria_fingerprint': hashlib.sha256(json.dumps(opts,sort_keys=True,separators=(',', ':'),ensure_ascii=False).encode()).hexdigest(),
            'mission_id': mission_id or '',
            'result': {'decision': decision, 'needs_review': needs_review},
        }
        calls.append({'options': opts, 'evidence': ev, 'phase': phase,
                      'question_id': kw.get('question_id'), 'receipt': receipt})
        return {
            'ok': not test_mode, 'decision': decision, 'choice': decision,
            'confidence': 0.95, 'needs_review': bool(needs_review or test_mode),
            'test_mode': test_mode, 'real_inference': not test_mode,
            'native_decisions': True, 'phase': phase,
            'question_id': kw.get('question_id'),
            'input_fingerprint': fingerprint, 'options': sorted(opts),
            'result': {'decision': decision, 'confidence': 0.95,
                       'needs_review': bool(needs_review), 'test_mode': test_mode,
                       'native_decisions': True, 'valid': not test_mode},
            'receipt': receipt, 'request_id': rid, 'error': None,
        }

    fake.calls = calls
    return fake


ALLOWLIST = {
    'phase', 'step', 'gate_id', 'workflow_id', 'node_id', 'page_id', 'family',
    'tier', 'check_id', 'verdict', 'status', 'checks', 'failures', 'metrics',
    'count', 'revision', 'source_count', 'failure_count', 'pass_count',
    'evidence_count', 'fit', 'proposal_id', 'choice_id', 'route', 'outcome',
    'domain', 'task_type', 'artifact_type', 'task_scale', 'needs_research', 'multi_step',
    'external_effect', 'high_risk', 'ambiguous', 'verification_failed',
    'intake_revision', 'menu_revision', 'workflow_revision', 'verification_fingerprint', 'workflow_completion_fingerprint',
    'instruction_bytes_before', 'instruction_bytes_after', 'steps_before',
    'steps_after', 'rework_count', 'reused_nodes', 'new_nodes', 'node_count',
    'page_count', 'instruction_bytes', 'quality_not_degraded',
}


class WorkflowIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.host = module('integration_host', B / 'ctt_host.py')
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
        self.ctx = HostContext()
        self.host.register(self.ctx)
        self.r = self.host.registry()
        self.ctx.hooks['pre_llm_call'](
            session_id='s', user_message='Create a reusable data report script',
            is_first_turn=True, turn_id='t', task_id='host-s')
        self.state = self.r.resolve(session_id='s', host_task_id='host-s')
        self.mid = self.state['mission_id']
        self.r.append_decision(self.mid, {
            'request_id': 'gate-real', 'step': 'gate', 'status': 'succeeded',
            'actual_model': 'gemini-decision-1', 'inference_succeeded': True,
            'decision_valid': True, 'test_mode': False,
            'result': {'decision': 'NEW', 'needs_review': False}})
        self.r.route_task(self.mid)
        self.tool = self.ctx.tools['ctt_workflow']
        self.task_tool = self.ctx.tools['ctt_task']

    def call(self, action, **args):
        raw = self.tool({'action': action, **args}, session_id='s', task_id='host-s')
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertTrue(out.get('ok'), 'call %s failed: %s' % (action, out.get('error')))
        return out

    def fail_call(self, action, fragment, **args):
        raw = self.tool({'action': action, **args}, session_id='s', task_id='host-s')
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertFalse(out['ok'])
        self.assertRegex(out['error'], fragment)
        return out

    def state_now(self):
        return self.r.get(self.mid)

    def select_path(self, workflow='general-json-check', family='general'):
        # Main-owned choice: no Decision auto-selection is exercised here.
        root = self.call('menu')
        first = self.call('select', choice_id=family,
                          rationale='Main selects the family covering the whole task.')
        self.assertEqual(first['kind'], 'gate')
        self.assertEqual(first['choice_id'], family)
        self.assertEqual(first['selection_source'], 'main')
        leaf = self.call('select', choice_id=workflow,
                         rationale='Main selects the workflow covering dependencies and outcomes.')
        self.assertEqual(leaf['kind'], 'workflow')
        self.assertEqual(leaf['choice_id'], workflow)
        self.assertEqual(leaf['selection_source'], 'main')
        return root, leaf

    def observe(self, label):
        self.r.record_tool('s', 'host-s', 'read_file', {'label': label},
                           {'content': 'observed ' + label}, label)
        return label

    def observe_with(self, label, result):
        self.r.record_tool('s', 'host-s', 'terminal', {'label': label}, result, label)
        return label

    def walk(self):
        seen = []
        while True:
            page = self.call('page')['page']
            seen.append(page['page_id'])
            src = self.observe('src-' + page['page_id'])
            nxt = self.call('next', source_tool_call_ids=[src])
            if nxt.get('current_page') is None:
                break
        return seen

    def verify(self, source_id='behavior-check'):
        # Synthetic successful execution check, not an instruction/status read.
        self.observe_with(source_id, {'exit_code': 0, 'verdict': 'pass'})
        raw = self.task_tool({'action': 'verify', 'payload': {
            'result': 'pass', 'checks': [{'id': 'artifact-check', 'verdict': 'pass',
                                          'source_tool_call_id': source_id}], 'gaps': []}},
            session_id='s', task_id='host-s')
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertTrue(out['ok'], out.get('error'))
        return out

    # --------------------------------------------------------------- positive

    def test_menu_is_compact_and_root_has_ten_families(self):
        out = self.call('menu')
        self.assertEqual(out['menu']['gate_id'], 'root')
        self.assertEqual(len(out['menu']['choices']), 10)
        self.assertEqual(len(out['menu']['fingerprint']), 64)
        self.assertNotIn('guide', out['menu'])
        self.assertIn('NEXT', out['next'])

    def test_gate_selection_is_bound_to_exact_menu_revision_and_intake(self):
        menu = self.call('menu')['menu']
        calls = []
        def fake_rank(options, evidence=None, **kw):
            calls.append({'options': options, 'evidence': dict(evidence or {})})
            return {'ok': True, 'ranking': [{'id': k, 'score': 2.0, 'confidence': 0.9}
                                            for k in options],
                    'selected': False, 'can_continue': True, 'source': 'fixture',
                    'test_mode': True, 'receipt': {},
                    'input_fingerprint': DEC.rank_fingerprint(options, evidence)}
        with patch.object(self.host.helper(), 'rank_options', fake_rank):
            ranked = self.call('rank')
        self.assertTrue(ranked['ok'], ranked.get('error'))
        self.assertEqual(len(calls), 1)
        evidence = calls[0]['evidence']
        self.assertEqual(evidence['gate_id'], 'root')
        self.assertEqual(evidence['tier'], menu['tier'])
        self.assertEqual(evidence['revision'], menu['revision'])
        self.assertEqual(evidence['menu_revision'], menu['fingerprint'])
        self.assertEqual(evidence['workflow_revision'], menu['revision'])
        self.assertEqual(evidence['intake_revision'], self.state_now()['workflow']['intake_revision'])
        self.assertIn(evidence['domain'], {'general', 'data-processing', 'app-development', 'research'})
        self.assertIsInstance(evidence['needs_research'], bool)
        self.assertEqual(ranked['menu_fingerprint'], menu['fingerprint'])
        self.assertFalse(ranked['selected'])
        self.assertEqual(self.state_now()['pyramid']['gate_id'], 'root')
        out = self.call('select', choice_id='app-development',
                        rationale='Main selects the family covering the whole requested app work.')
        self.assertEqual(out['selection_source'], 'main')
        self.assertFalse(out['inference_counted'])
        self.assertEqual(self.state_now()['pyramid']['gate_id'], 'app-development')
        history = self.state_now()['pyramid']['gate_history'][-1]
        self.assertEqual(history['menu_fingerprint'], menu['fingerprint'])
        self.assertEqual(history['intake_revision'], menu['revision'] and self.state_now()['workflow']['intake_revision'])
        self.assertFalse(history['request_id'])

    def test_leaf_selection_pages_and_advance_use_immutable_catalog(self):
        self.select_path(workflow='build-app', family='app-development')
        frozen = self.state_now()['pyramid']['selection']
        self.assertEqual(frozen['workflow_id'], 'build-app')
        self.fail_call('select', 'frozen|selected', choice_id='fix-app')
        first = self.call('page')
        self.assertEqual(first['page']['page_id'], '01-contract')
        self.assertTrue(first['node']['guide'])
        self.assertEqual(first['page']['content_hash'], frozen['content_hash'])
        self.assertNotIn('guide', json.dumps(first['page']))
        # A request for a page the workflow has not reached is answered with the open page
        # rather than refused: round 83 measured that exact refusal costing a run its whole
        # task, and a refusal the model cannot see around is a gate. The rule this test exists
        # to protect is narrower, so it is asserted directly - the cursor must not move, and
        # the payload must name the page that was asked for, otherwise "no skipping" survives
        # only as an unexplained mismatch.
        wrong = self.call('page', page_id='05-delivery')
        self.assertEqual(wrong['page']['page_id'], '01-contract')
        self.assertIn('05-delivery', json.dumps(wrong))
        self.assertEqual(self.state_now()['pyramid']['current_page'], '01-contract')
        src = self.observe('src-contract')
        # An advance that names an undeclared successor is not refused either - the cursor
        # follows the successor the page actually declares and says so. Measured on the
        # registered tool: 01-contract declares exactly ['02-design'], so a request for
        # 05-delivery moves to 02-design. The invariant worth asserting is that a request can
        # never move the cursor to a page this page does not declare.
        skipped = self.call('next', source_tool_call_ids=[src], next_page='05-delivery')
        self.assertEqual(skipped['current_page'], '02-design')
        self.assertIn('05-delivery', skipped.get('note') or '')
        self.assertNotIn('05-delivery', (skipped['current_page'] or ''))
        # The skip consumed `src`, so the cursor is already at the declared successor. Reading
        # the page and re-presenting the same observed id is the replay case, and it must fail.
        self.call('page')
        self.fail_call('next', 'reused|already', source_tool_call_ids=[src])

    def test_missing_observation_cannot_advance_and_sources_are_unique(self):
        self.select_path()
        self.call('page')
        self.fail_call('next', 'source|observ', source_tool_call_ids=['invented'])
        src1 = self.observe('unique-one')
        self.call('next', source_tool_call_ids=[src1])
        self.call('page')
        self.fail_call('next', 'reused|already', source_tool_call_ids=[src1])

    def test_full_walk_fit_and_close(self):
        self.select_path()
        pages = self.walk()
        self.assertEqual(pages[-1], '04-delivery')
        self.assertIsNone(self.state_now()['pyramid']['current_page'])
        self.verify()
        fixture = fake_choice('keep', 'fit-real')
        with patch.object(self.host.helper(), 'choose_options', fixture):
            fit = self.call('reflect')
        self.assertEqual(fit['action'], 'keep')
        self.assertTrue(self.state_now()['pyramid']['reflection']['current'])
        self.assertEqual(fixture.calls[0]['phase'], 'workflow_fit')
        # Final phase fixtures bind the actual final verification, not intake.
        for phase, decision in (('verify', 'pass'), ('close', 'done')):
            self.r.append_decision(self.mid, {
                'request_id':'final-'+phase, 'step':phase, 'status':'succeeded',
                'actual_model':'fixture-live-shaped', 'inference_succeeded':True,
                'decision_valid':True, 'test_mode':False,
                'result':{'decision':decision, 'needs_review':False}})
        # The mission ends through the record writer, not through a tool action. `ctt_task(action
        # ='close')` and the gate behind it are deleted; what remains is the write, and the host
        # calls it when the goal reports done. A run can still record a partial or blocked ending.
        out = self.r.finish(self.mid, 'done')
        self.assertEqual(out['status'], 'done')
        self.assertIsNone(self.r.resolve(session_id='s'))

    def test_reflection_requires_real_receipt_and_neutral_contract(self):
        self.select_path()
        pages = self.walk()
        self.assertEqual(pages, ['01-contract', '02-json-contract', '03-test',
                                 '03a-review', '04-delivery'])
        self.verify()
        fixture = fake_choice('keep', 'fit-fixture', test_mode=True)
        with patch.object(self.host.helper(), 'choose_options', fixture):
            self.fail_call('reflect', 'receipt|decision|inference')
        evidence = fixture.calls[0]['evidence']
        self.assertTrue(set(evidence) <= ALLOWLIST)
        text = json.dumps(evidence)
        self.assertNotIn('Create a reusable data report script', text)
        self.assertNotIn(self.tmp.name, text)

    def test_proposal_persists_canonical_candidate_and_activation_requires_evidence(self):
        self.select_path()
        pages = self.walk()
        self.verify()
        fixture = fake_choice('create_child', 'fit-child')
        with patch.object(self.host.helper(), 'choose_options', fixture):
            self.call('reflect')
        proposed = self.call('propose', node_sequence=['contract', 'test'],
                             title='Reusable review path')
        self.assertEqual(proposed['class'], 'learned')
        self.assertEqual(len(proposed['candidate_hash']), 64)
        record = json.loads((Path(self.host.root()) / 'missions' / self.mid /
                             'workflow-candidate.json').read_text(encoding='utf-8'))
        self.assertEqual(record['candidate']['node_sequence'], ['contract', 'test'])
        self.fail_call('activate', 'evidence|independent|metric|candidate')
        ch = proposed['candidate_hash']
        review = self.observe_with('review-' + ch[:8],
                                   {'candidate_hash': ch, 'verdict': 'pass'})
        test = self.observe_with('test-' + ch[:8],
                                 {'candidate_hash': ch, 'verdict': 'pass'})
        self.observe_with('independent-' + ch[:8],
                          {'candidate_hash': ch, 'verdict': 'pass', 'reviewer': 'host-observer'})
        evidence = {
            'candidate_hash': ch,
            'checks': [{'id': 'static-check', 'verdict': 'pass',
                        'source_tool_call_id': review, 'candidate_hash': ch},
                       {'id': 'behavior-check', 'verdict': 'pass',
                        'source_tool_call_id': test, 'candidate_hash': ch}],
            'independent_test': {'candidate_hash': ch, 'verdict': 'pass',
                                 'source_tool_call_id': 'independent-' + ch[:8],
                                 'reviewer': 'host-observer'},
        }
        activated = self.call('activate', evidence=evidence)
        self.assertTrue(activated['activated'], activated.get('reasons'))
        self.assertTrue(activated['workflow_id'].startswith('learned-'))
        self.assertEqual(self.call('activate', evidence=evidence)['idempotent'], True)

    def test_core_proposal_is_patch_only_and_never_applied(self):
        self.select_path()
        self.walk()
        self.verify()
        with patch.object(self.host.helper(), 'choose_options', fake_choice('core_proposal', 'fit-core')):
            self.call('reflect')
        out = self.call('propose', node_sequence=['contract', 'test'],
                        title='Reusable core change', target='core')
        self.assertEqual(out['class'], 'core')
        self.assertIn('not applied', out['patch'])
        activated = self.call('activate', evidence={'candidate_hash': out['candidate_hash']})
        self.assertFalse(activated['activated'])
        self.assertIn('independent review', ' '.join(activated['reasons']))

    def test_legacy_task_keeps_old_policy(self):
        legacy = self.r.ensure('legacy', 'Create JSON', 'legacy-key', force_new=True)['mission_id']
        raw = self.tool({'action': 'menu', 'mission_id': legacy}, session_id='s', task_id='host-s')
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertFalse(out['ok'])
        self.assertIn(out['error'], ('Mission belongs to another session',
                                     'No current task'))

    def test_lite_singleton_selection_is_deterministic_without_fake_inference(self):
        mid = self.r.ensure('lite', 'Create a JSON file', 'lite-key',
                            force_new=True)['mission_id']
        self.r.enable_pyramid(mid)
        self.r.append_decision(mid, {
            'request_id': 'lite-gate', 'step': 'gate', 'status': 'succeeded',
            'actual_model': 'gemini-decision-1', 'inference_succeeded': True,
            'decision_valid': True, 'test_mode': False,
            'result': {'decision': 'NEW', 'needs_review': False}})
        self.r.route_task(mid)
        self.assertEqual(self.r.get(mid)['workflow']['tier'], 'lite')
        with patch.object(self.host.helper(), 'choose_options',
                          side_effect=AssertionError('singleton must not call the model')):
            raw = self.tool({'action': 'select'}, session_id='lite',
                            task_id='', mission_id=mid)
        out = json.loads(raw) if isinstance(raw, str) else raw
        self.assertTrue(out['ok'], out.get('error'))
        self.assertTrue(out['deterministic'])
        self.assertFalse(out['inference_counted'])
        self.assertEqual(out['choice_id'], 'general')
        raw = self.tool({'action': 'select'}, session_id='lite',
                        task_id='', mission_id=mid)
        leaf = json.loads(raw) if isinstance(raw, str) else raw
        self.assertTrue(leaf['ok'], leaf.get('error'))
        self.assertEqual(leaf['choice_id'], 'json-data-task')
        self.assertEqual(self.r.get(mid)['tracking']['gemini-decision-1_calls'], 1)

    # ------------------------------------------------------------------- CLI

    def test_bundled_cli_runs_workflow_menu_standalone(self):
        spec = importlib.util.spec_from_file_location(
            'integration_task_cli', B / 'skills/ctt/scripts/task_cli.py')
        cli = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cli
        spec.loader.exec_module(cli)
        argv = ['task_cli.py', 'workflow', '--workflow-action', 'menu', '--mission-id', self.mid]
        with patch.object(sys, 'argv', argv), redirect_stdout(io.StringIO()) as buf:
            code = cli.main()
        self.assertEqual(code, 0)
        out = json.loads(buf.getvalue())
        self.assertTrue(out['ok'])
        self.assertEqual(len(out['menu']['choices']), 10)


if __name__ == '__main__':
    unittest.main()

"""Workflow journal invariants; synthetic receipts are not live inference."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from workflow_graph_fixture import fit_features, fit_menu

BUNDLE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('pyramid_runtime_test', BUNDLE / 'ctt_runtime.py')
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)

class WorkflowRuntime(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        from workflow_graph_fixture import two_page_catalog
        bundle = two_page_catalog(Path(self.tmp.name)/'bundle', BUNDLE)
        self.r = runtime.Registry(Path(self.tmp.name)/'data', bundle_root=bundle)
        self.mid = self.r.ensure('synthetic-session', 'Create JSON', 'one')['mission_id']
        self.r.append_decision(self.mid, {'request_id':'gate','step':'gate','status':'succeeded','inference_succeeded':True,'decision_valid':True,'result':{'decision':'NEW','needs_review':False}})
        self.r.route_task(self.mid, signals=['multi_step'])

    def enable(self):
        self.assertTrue(callable(getattr(self.r, 'enable_pyramid', None)), 'Missing pyramid runtime contract')
        return self.r.enable_pyramid(self.mid)

    def choose(self):
        from workflow_graph_fixture import real_choice
        self.enable()
        return real_choice(self.r, self.mid, self.r._catalog(), 'root', 'general', 'choice-one')

    def finish_selected(self):
        from workflow_graph_fixture import finish_graph
        return finish_graph(self.r, self.mid, self.r._catalog(), 'synthetic-session')

    def test_explicit_enable_is_idempotent_and_legacy_not_forced(self):
        self.assertFalse(self.r.get(self.mid).get('pyramid', {}).get('required', False))
        first = self.enable()
        self.assertTrue(first['pyramid']['required'])
        self.assertEqual(self.enable()['checkpoint_version'], first['checkpoint_version'])

    def test_choice_rejects_missing_or_wrong_receipt(self):
        self.enable()
        with self.assertRaisesRegex(ValueError, 'receipt|decision'):
            self.r.checkpoint(self.mid, 'workflow_choice', {'request_id': 'invented'})
        self.r.append_decision(self.mid, {'request_id': 'choice-one', 'step': 'workflow_gate',
            'status': 'succeeded', 'actual_model': 'fixture-live-shaped',
            'inference_succeeded': True, 'decision_valid': True,
            'input_fingerprint': 'a' * 64,
            'intake_revision': self.r.get(self.mid)['workflow'].get('intake_revision', 0),
            'result': {'decision': 'general', 'needs_review': False}})
        with self.assertRaisesRegex(ValueError, 'fingerprint|decision|receipt'):
            self.r.checkpoint(self.mid, 'workflow_choice', {
                'request_id': 'choice-one', 'menu_fingerprint': 'wrong', 'choice_id': 'general'})

    def test_selected_leaf_is_frozen_and_generic_merge_cannot_change_it(self):
        state = self.choose()
        self.assertEqual(state['pyramid']['selection']['workflow_id'], 'general')
        self.r.checkpoint(self.mid, 'state_update', {'pyramid': {'required': False, 'selection': {}}})
        self.assertEqual(self.r.get(self.mid)['pyramid']['selection']['workflow_id'], 'general')
        with self.assertRaisesRegex(ValueError, 'frozen|selected'):
            self.r.checkpoint(self.mid, 'workflow_choice', {
                'request_id': 'choice-one', 'menu_fingerprint': 'a' * 64, 'choice_id': 'general'})

    def test_advance_requires_read_and_real_observed_source(self):
        self.choose()
        args = {'page_id': '01-contract', 'node_id':'contract', 'next_page': '02-build', 'source_tool_call_ids': ['unknown']}
        with self.assertRaisesRegex(ValueError, '(?i)read|source|observ'):
            self.r.checkpoint(self.mid, 'workflow_advance', args)
        self.r.checkpoint(self.mid, 'workflow_page_read', {'page_id': '01-contract', 'node_id': 'contract'})
        with self.assertRaisesRegex(ValueError, 'source|observ'):
            self.r.checkpoint(self.mid, 'workflow_advance', args)
        self.r.record_tool('synthetic-session', '', 'read_file', {}, {'content': 'synthetic'}, 'real-observation')
        args['source_tool_call_ids'] = ['real-observation']
        state = self.r.checkpoint(self.mid, 'workflow_advance', args)
        self.assertEqual(state['pyramid']['current_page'], '02-build')
        self.assertEqual(len(state['pyramid']['completed_pages']), 1)

    def test_page_advance_cannot_replay_one_observation_across_pages(self):
        self.choose()
        self.r.checkpoint(self.mid, 'workflow_page_read', {'page_id': '01-contract', 'node_id': 'contract'})
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 0}, 'source-one')
        self.r.checkpoint(self.mid, 'workflow_advance', {'page_id': '01-contract', 'node_id':'contract', 'next_page': '02-build', 'source_tool_call_ids': ['source-one']})
        self.r.checkpoint(self.mid, 'workflow_page_read', {'page_id': '02-build', 'node_id': 'build'})
        with self.assertRaisesRegex(ValueError, 'reused|already'):
            self.r.checkpoint(self.mid, 'workflow_advance', {'page_id': '02-build', 'node_id':'build','next_page': None, 'source_tool_call_ids': ['source-one']})

    def test_workflow_bookkeeping_observation_cannot_complete_page(self):
        self.choose()
        self.r.checkpoint(self.mid, 'workflow_page_read', {'page_id':'01-contract','node_id':'contract'})
        self.r.record_tool('synthetic-session','','ctt_workflow',{'action':'page'},{'ok':True},'page-response')
        with self.assertRaisesRegex(ValueError,'bookkeeping|work'):
            self.r.checkpoint(self.mid,'workflow_advance',{'page_id':'01-contract','node_id':'contract','next_page':'02-build','source_tool_call_ids':['page-response']})

    def test_new_verification_cycle_invalidates_previous_fit(self):
        self.choose()
        self.finish_selected()
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 0}, 'first-pass')
        self.r.checkpoint(self.mid, 'verification', {'result':'pass', 'checks':[{'id':'first','verdict':'pass','source_tool_call_id':'first-pass'}], 'gaps':[]})
        self.r.append_decision(self.mid, {'request_id':'first-fit', 'step':'workflow_fit', 'status':'succeeded',
            'inference_succeeded':True, 'decision_valid':True, 'actual_model':'fixture-live-shaped',
            'input_fingerprint':'d'*64, 'feature_contract':fit_features(self.r,self.mid), **fit_menu(self.r), 'result':{'decision':'keep','needs_review':False}})
        self.r.checkpoint(self.mid, 'workflow_reflection', {'request_id':'first-fit','action':'keep','input_fingerprint':'d'*64})
        self.assertTrue(self.r.get(self.mid)['pyramid']['reflection']['current'])
        self.r.checkpoint(self.mid, 'verification', {'result':'fail','checks':[],'gaps':[{'id':'regression','blocking':True}]})
        self.assertFalse(self.r.get(self.mid)['pyramid']['reflection']['current'])
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code':0}, 'second-pass')
        self.r.checkpoint(self.mid, 'verification', {'result':'pass','checks':[{'id':'second','verdict':'pass','source_tool_call_id':'second-pass'}],'gaps':[]})
        self.assertFalse(self.r.get(self.mid)['pyramid']['reflection']['current'])

    def test_nonvalidation_observation_cannot_certify_verification(self):
        self.r.record_tool('synthetic-session', '', 'read_file', {}, {'content': 'instructions'}, 'ordinary-read')
        with self.assertRaisesRegex(ValueError, 'check|validation'):
            self.r.checkpoint(self.mid, 'verification', {'result':'pass', 'checks':[{'id':'x','verdict':'pass','source_tool_call_id':'ordinary-read'}], 'gaps':[]})

    def test_zero_exit_or_actual_validation_verdict_can_certify_check(self):
        for tool, result in [('terminal', {'exit_code': 0}),
                             ('browser_exec', {'output': '{"verdict":"pass","checks":["clicked"]}'}),
                             ('execute_code', {'exit_code': 0, 'output': 'assertions passed'})]:
            self.r.record_tool('synthetic-session', '', tool, {}, result, tool+'-check')
            state = self.r.checkpoint(self.mid, 'verification', {'result':'pass', 'checks':[{'id':'x','verdict':'pass','source_tool_call_id':tool+'-check'}], 'gaps':[]})
            self.assertEqual(state['verification']['result'], 'pass')

    def test_old_and_failed_observations_cannot_advance_current_page(self):
        self.choose()
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 0}, 'before-read')
        self.r.checkpoint(self.mid, 'workflow_page_read', {'page_id': '01-contract', 'node_id': 'contract'})
        for result, source in [({'exit_code': 1}, 'failed-after-read'),
                               ({'ok': False}, 'error-after-read')]:
            self.r.record_tool('synthetic-session', '', 'terminal', {}, result, source)
            with self.assertRaisesRegex(ValueError, 'failed|current|after|read'):
                self.r.checkpoint(self.mid, 'workflow_advance', {'page_id':'01-contract','node_id':'contract','next_page':'02-build','source_tool_call_ids':[source]})
        self.assertEqual(self.r.get(self.mid)['pyramid']['current_page'], '01-contract')

    def test_observation_from_a_previous_page_cannot_advance_the_next_one(self):
        """Cross-page reuse is the stale case; within one page either order is work.

        The window opens when the previous page completed, so evidence recorded before
        this page's read but after the last advance is this page's own work - three
        recorded arms did the work first and read the guide afterwards. Evidence from
        before that boundary still belongs to an earlier page and stays refused.
        """
        self.choose()
        catalog = self.r._catalog()
        page1 = catalog.page(self.r.get(self.mid)['pyramid']['selection']['workflow_id'], '01-contract')
        self.r.checkpoint(self.mid, 'workflow_page_read',
                          {'page_id': page1['page_id'], 'node_id': page1['node_id']})
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 0}, 'page-one-work')
        self.r.checkpoint(self.mid, 'workflow_advance', {
            'page_id': page1['page_id'], 'node_id': page1['node_id'],
            'next_page': page1['next'][0], 'source_tool_call_ids': ['page-one-work']})
        page2 = catalog.page(self.r.get(self.mid)['pyramid']['selection']['workflow_id'], page1['next'][0])
        # read page two, then work it: both orders are this page's own work
        self.r.checkpoint(self.mid, 'workflow_page_read',
                          {'page_id': page2['page_id'], 'node_id': page2['node_id']})
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 0}, 'page-two-work')
        with self.assertRaisesRegex(ValueError, 'previous page|earlier page|started at'):
            self.r.checkpoint(self.mid, 'workflow_advance', {
                'page_id': page2['page_id'], 'node_id': page2['node_id'],
                'next_page': page2['next'][0] if page2['next'] else None,
                'source_tool_call_ids': ['page-one-work']})
        state = self.r.checkpoint(self.mid, 'workflow_advance', {
            'page_id': page2['page_id'], 'node_id': page2['node_id'],
            'next_page': page2['next'][0] if page2['next'] else None,
            'source_tool_call_ids': ['page-two-work']})
        self.assertEqual(state['pyramid']['current_page'], page2['next'][0] if page2['next'] else None)

    def test_failed_actual_check_cannot_certify_verification(self):
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 1, 'output': 'assertion failed'}, 'failed-check')
        with self.assertRaisesRegex(ValueError, 'failed|actual'):
            self.r.checkpoint(self.mid, 'verification', {'result':'pass', 'checks':[{'id':'x','verdict':'pass','source_tool_call_id':'failed-check'}], 'gaps':[]})

    def test_check_before_later_artifact_edit_is_stale(self):
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 0}, 'old-check')
        self.r.record_tool('synthetic-session', '', 'write_file', {}, {'verified':True}, 'new-edit')
        with self.assertRaisesRegex(ValueError, 'stale|edit'):
            self.r.checkpoint(self.mid, 'verification', {'result':'pass', 'checks':[{'id':'x','verdict':'pass','source_tool_call_id':'old-check'}], 'gaps':[]})

    def test_reflection_requires_current_verification_and_bound_decision(self):
        self.choose()
        self.finish_selected()
        with self.assertRaisesRegex(ValueError, 'verification|evidence'):
            self.r.checkpoint(self.mid, 'workflow_reflection', {'request_id': 'fit-one', 'action': 'keep'})
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 0}, 'check')
        self.r.checkpoint(self.mid, 'verification', {'result': 'pass', 'checks': [
            {'id': 'synthetic-check', 'verdict': 'pass', 'source_tool_call_id': 'check'}], 'gaps': []})
        with self.assertRaisesRegex(ValueError, 'receipt|decision'):
            self.r.checkpoint(self.mid, 'workflow_reflection', {'request_id': 'fit-one', 'action': 'keep'})
        self.r.append_decision(self.mid, {'request_id': 'fit-one', 'step': 'workflow_fit',
            'status': 'succeeded', 'inference_succeeded': True, 'decision_valid': True,
            'actual_model': 'fixture-live-shaped', 'input_fingerprint': 'c' * 64,
            'feature_contract': fit_features(self.r,self.mid), **fit_menu(self.r),
            'result': {'decision': 'keep', 'needs_review': False}})
        state = self.r.checkpoint(self.mid, 'workflow_reflection', {
            'request_id': 'fit-one', 'action': 'keep', 'input_fingerprint': 'c' * 64})
        self.assertEqual(state['pyramid']['reflection']['action'], 'keep')
        self.r.record_tool('synthetic-session', '', 'write_file', {}, {'verified': True}, 'late-edit')
        self.assertFalse(self.r.get(self.mid)['pyramid']['reflection']['current'])

    def test_deterministic_choice_requires_single_eligible_catalog_choice(self):
        self.enable()
        menu = self.r._catalog().menu('root', self.r.get(self.mid)['workflow']['tier'])
        base = {'tier':menu['tier'], 'choice_id': 'general', 'kind': 'workflow', 'gate_id': 'root', 'workflow_id':'general',
                'first_page':'01-contract', 'content_hash':self.r._catalog().page('general')['content_hash'],
                'deterministic': True, 'eligible_count': 1, 'intake_revision': self.r.get(self.mid)['workflow'].get('intake_revision', 0),
                'catalog_menu_fingerprint': menu['fingerprint'], 'revision': menu['revision'],
                'no_inference': True}
        with self.assertRaisesRegex(ValueError, 'one eligible'):
            self.r.checkpoint(self.mid, 'workflow_choice', dict(base, eligible_count=2))
        with self.assertRaisesRegex(ValueError, 'frozen catalog revision'):
            self.r.checkpoint(self.mid, 'workflow_choice', dict(base, revision='stale'))
        state = self.r.checkpoint(self.mid, 'workflow_choice', base)
        history = state['pyramid']['gate_history'][-1]
        self.assertTrue(history['no_inference'])
        self.assertFalse(any(d.get('step') == 'workflow_gate' for d in state['decisions']))

    def test_only_one_candidate_per_task_and_reflection_is_invalidated_by_edit(self):
        self.choose()
        state = self.finish_selected()
        self.r.record_tool('synthetic-session', '', 'terminal', {}, {'exit_code': 0}, 'check')
        self.r.checkpoint(self.mid, 'verification', {'result': 'pass', 'checks': [
            {'id': 'check', 'verdict': 'pass', 'source_tool_call_id': 'check'}], 'gaps': []})
        self.r.append_decision(self.mid, {'request_id': 'fit-one', 'step': 'workflow_fit',
            'status': 'succeeded', 'inference_succeeded': True, 'decision_valid': True,
            'actual_model': 'fixture-live-shaped', 'input_fingerprint': 'c' * 64,
            'feature_contract': fit_features(self.r,self.mid), **fit_menu(self.r),
            'result': {'decision': 'improve', 'needs_review': False}})
        self.r.checkpoint(self.mid, 'workflow_reflection', {
            'request_id': 'fit-one', 'action': 'improve', 'input_fingerprint': 'c' * 64})
        first = self.r.checkpoint(self.mid, 'workflow_candidate', {'id': 'candidate-one'})
        self.assertEqual(first['pyramid']['candidate']['id'], 'candidate-one')
        with self.assertRaisesRegex(ValueError, 'one candidate'):
            self.r.checkpoint(self.mid, 'workflow_candidate', {'id': 'candidate-two'})
        self.r.record_tool('synthetic-session', '', 'write_file', {}, {'verified': True}, 'late-edit')
        self.assertFalse(self.r.get(self.mid)['pyramid']['reflection']['current'])


if __name__ == '__main__':
    unittest.main()

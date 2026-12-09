"""Adversarial integration contracts; fake receipts exercise code, not inference."""
import json
import unittest
from unittest.mock import patch
import test_workflow_integration as integration
fake_choice = integration.fake_choice

class IntegrationSecurity(unittest.TestCase):
    def setUp(self):
        self.case = integration.WorkflowIntegration(methodName='test_menu_is_compact_and_root_has_ten_families')
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.c = self.case

    def ready_candidate(self, new_nodes=None):
        c = self.c
        c.select_path()
        c.walk()
        c.verify()
        with patch.object(c.host.helper(), 'choose_options', fake_choice('create_child', 'fit-security')):
            c.call('reflect')
        return c.call('propose', node_sequence=['contract', 'test'], title='Reusable check path', new_nodes=new_nodes or [])

    def evidence(self, candidate_hash, actual_verdict='pass'):
        c = self.c
        ids = [c.observe_with('security-observed-' + str(i), {'candidate_hash': candidate_hash, 'verdict': actual_verdict, 'reviewer': 'independent-tester'}) for i in range(3)]
        return {'candidate_hash': candidate_hash, 'checks': [
            {'id': 'check-' + str(i), 'candidate_hash': candidate_hash, 'verdict': 'pass', 'source_tool_call_id': ids[i]} for i in range(2)],
            'independent_test': {'candidate_hash': candidate_hash, 'verdict': 'pass', 'source_tool_call_id': ids[2], 'reviewer': 'independent-tester'}}

    def test_semantic_options_include_learned_workflow_title_not_only_generic_summary(self):
        c = self.c
        c.select_path()
        c.walk()
        c.verify()
        with patch.object(c.host.helper(), 'choose_options', fake_choice('create_child', 'fit-niche-title')):
            c.call('reflect')
        p = c.call('propose', node_sequence=['contract','test'], title='Focused JSON validation niche')
        active = c.call('activate', evidence=self.evidence(p['candidate_hash']))
        captured = {}
        from types import SimpleNamespace
        class StopAtChoice(Exception):
            pass
        def capture(**kwargs):
            captured.update(kwargs['options'])
            raise StopAtChoice()
        # A fresh authoritative task descends into the same family; an edited
        # projection cannot unfreeze the previous completed selection.
        fresh=c.r.ensure('niche-session','Create a reusable JSON data report script',
                         'niche-intake')['mission_id']
        c.r.record_intake(fresh,'Create a reusable JSON data report script')
        c.r.enable_pyramid(fresh)
        c.r.append_decision(fresh,{'request_id':'niche-gate','step':'gate',
            'status':'succeeded','actual_model':'gemini-decision-1',
            'inference_succeeded':True,'decision_valid':True,'test_mode':False,
            'result':{'decision':'NEW','needs_review':False}})
        c.r.route_task(fresh)
        svc = c.host.service()
        svc.select(c.r.get(fresh), {'choice_id': 'general',
            'rationale': 'Main selects the general family covering the whole task.'})
        svc.helper = SimpleNamespace(choose_options=capture)
        with self.assertRaises(StopAtChoice):
            svc.select(c.r.get(fresh))
        self.assertIn('Focused JSON validation niche', captured[active['workflow_id']])

    def test_read_files_with_claimed_verdict_do_not_count_as_activation_checks(self):
        p = self.ready_candidate()
        ids = []
        for index in range(3):
            sid = 'claimed-read-' + str(index)
            facts = {'candidate_hash': p['candidate_hash'], 'verdict': 'pass', 'reviewer': 'file-author'}
            self.c.r.record_tool('s', 'host-s', 'read_file', {}, {'content': json.dumps(facts)}, sid)
            ids.append(sid)
        e = {'candidate_hash': p['candidate_hash'],
             'checks': [{'id': str(i), 'candidate_hash': p['candidate_hash'], 'verdict': 'pass', 'source_tool_call_id': ids[i]} for i in range(2)],
             'independent_test': {'candidate_hash': p['candidate_hash'], 'verdict': 'pass', 'source_tool_call_id': ids[2], 'reviewer': 'file-author'}}
        self.c.fail_call('activate', 'execution|check|observed|pass', evidence=e)

    def test_failed_actual_observations_cannot_be_claimed_as_passing_activation(self):
        p = self.ready_candidate()
        self.c.fail_call('activate', 'observed|pass|failed', evidence=self.evidence(p['candidate_hash'], 'fail'))

    def test_hash_only_in_tool_args_is_not_passing_candidate_test(self):
        p = self.ready_candidate()
        c = self.c
        ids = []
        for i in range(3):
            sid = 'hash-only-' + str(i)
            c.r.record_tool('s', 'host-s', 'terminal', {'candidate_hash': p['candidate_hash']}, {'exit_code': 1, 'error': 'test failed'}, sid)
            ids.append(sid)
        e = {'candidate_hash': p['candidate_hash'], 'checks': [{'id': str(i), 'candidate_hash': p['candidate_hash'], 'verdict': 'pass', 'source_tool_call_id': ids[i]} for i in range(2)], 'independent_test': {'candidate_hash': p['candidate_hash'], 'verdict': 'pass', 'source_tool_call_id': ids[2], 'reviewer': 'independent'}}
        c.fail_call('activate', 'observed|pass|failed|bound', evidence=e)

    def test_new_passive_node_can_be_measured_before_it_is_on_disk(self):
        p = self.ready_candidate([{'node_id': 'learned-compact-check', 'title': 'Compact check', 'guide': 'Use the established artifact contract and report observed discrepancies.', 'executable': False}])
        result = self.c.call('activate', evidence=self.evidence(p['candidate_hash']))
        self.assertTrue(result['activated'])

    def test_mutation_after_page_read_is_rejected_before_advance(self):
        c = self.c
        c.select_path()
        c.call('page')
        p = c.bundle / 'workflows' / 'general-json-check' / '01-contract.json'
        obj = json.loads(p.read_text())
        obj['title'] = 'Different material'
        p.write_text(json.dumps(obj))
        c.fail_call('next', 'changed|frozen|drift', source_tool_call_ids=[c.observe('mutation-check')])

    # DELETED: test_fit_improvement_cannot_close_without_creating_candidate.
    #
    # It asserted that a close was REFUSED when a fit review acted `create_child` without a
    # candidate. That refusal lived in the close gate, which the user removed by direct
    # instruction, so the test asserted a behaviour the source no longer has.
    #
    # The protection is recorded as dropped, not silently lost: an `improve`/`create_child` review
    # still records its candidate on the review path, but nothing refuses a mission that claims
    # improvement without one. If that property matters again, its home is the review path - where
    # the candidate is (not) created - and not a door that no longer exists.
    def test_page_journal_records_node_identity_for_fit_metrics(self):
        c = self.c
        c.select_path()
        c.walk()
        self.assertTrue(all(p.get('node_id') for p in c.state_now()['pyramid']['completed_pages']))

if __name__ == '__main__':
    unittest.main()

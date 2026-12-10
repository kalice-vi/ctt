"""A Decision suggestion cannot stop safe main-model work.

Main selection is an honestly attributed catalogue choice, never a fabricated
native inference.  User/host authority and artifact verification are separate.
"""
import unittest
from unittest.mock import patch

import test_workflow_integration as integration


class MainOwnedSelection(unittest.TestCase):
    def setUp(self):
        self.case = integration.WorkflowIntegration(methodName='test_menu_is_compact_and_root_has_ten_families')
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.host = self.case.host
        self.r = self.case.r
        self.mid = self.case.mid
        self.call = self.case.call
        self.fail_call = self.case.fail_call
        self.state_now = self.case.state_now

    def test_uncertain_decision_offers_main_model_choice_without_second_call(self):
        rejected = integration.fake_choice('general', 'uncertain-gate', needs_review=True)
        with patch.object(self.host.helper(), 'choose_options', rejected):
            out = self.call('select')
            self.assertTrue(out['needs_review'])
            self.assertFalse(out.get('selected', False))
            self.assertFalse(self.state_now()['pyramid']['selection'])
            self.assertEqual(self.state_now()['pyramid']['gate_id'], 'root')
            self.assertEqual(len(rejected.calls), 1)
            manual = self.call('select', choice_id='general',
                               rationale='Main model chooses a general guide for all requested work.')
        self.assertEqual(manual['kind'], 'gate')
        self.assertEqual(manual['selection_source'], 'main')
        self.assertEqual(len(rejected.calls), 1)
        history = self.state_now()['pyramid']['gate_history'][-1]
        self.assertEqual(history['selection_source'], 'main')
        self.assertFalse(history['request_id'])
        self.assertFalse(history.get('deterministic'))
        self.assertEqual(history['choice_id'], 'general')
        self.assertTrue(any(d.get('request_id','').startswith('uncertain-gate')
                            for d in self.state_now()['decisions']))

    def test_main_choice_can_disagree_with_confident_suggestion(self):
        # Main can decide to use another eligible guide; the decision remains
        # attributed as a recommendation and is never rewritten as acceptance.
        suggestion = integration.fake_choice('research', 'strong-suggestion')
        with patch.object(self.host.helper(), 'choose_options', suggestion):
            offered = self.call('select', advisory=True)
            self.assertEqual(offered['suggested_choice'], 'research')
            self.assertFalse(self.state_now()['pyramid']['selection'])
            out = self.call('select', choice_id='general',
                            rationale='User goal is multi-output and general guidance fits best.')
        self.assertEqual(out['choice_id'], 'general')
        self.assertEqual(out['selection_source'], 'main')
        self.assertEqual(len(suggestion.calls), 1)

    def test_main_choice_requires_current_valid_menu_and_reason(self):
        self.fail_call('select', 'reason|rationale', choice_id='general')
        self.fail_call('select', 'reason|rationale', choice_id='general', rationale=' ')
        self.fail_call('select', 'eligible|menu|choice', choice_id='not-a-workflow',
                       rationale='The user requested a relevant guide.')
        self.fail_call('select', 'current|gate', gate_id='documents', choice_id='general',
                       rationale='This gate was never opened.')
        self.assertEqual(self.state_now()['pyramid']['gate_id'], 'root')
        self.assertFalse(self.state_now()['pyramid']['selection'])

    def test_direct_registry_main_choice_rejects_fake_decision_fields(self):
        menu = self.case.call('menu')['menu']
        choice = 'general'
        selected = self.case.host.service().catalog.choose('root', choice,
                                                            self.state_now()['workflow']['tier'])
        payload = {'selection_source':'main', 'rationale':'Use general guidance.',
                   'request_id':'', 'choice_id':choice, 'kind':selected['kind'],
                   'gate_id':'root','tier':self.state_now()['workflow']['tier'],
                   'intake_revision':self.state_now()['workflow']['intake_revision'],
                   'menu_fingerprint':menu['fingerprint'],
                   'catalog_menu_fingerprint':menu['fingerprint'],
                   'revision':selected['revision'],
                   'content_hash':selected.get('content_hash',''),
                   'workflow_id':selected.get('workflow_id',''),
                   'first_page':selected.get('page_id','')}
        for injected in ({'request_id':'fake-decision'},
                         {'input_fingerprint':'a'*64},
                         {'rationale':' '},
                         {'catalog_menu_fingerprint':'b'*64},
                         {'deterministic':True},
                         {'eligible_count':1}):
            with self.subTest(injected=injected), self.assertRaises(ValueError):
                self.r.checkpoint(self.mid, 'workflow_choice', {**payload, **injected})
        self.assertEqual(self.state_now()['pyramid']['gate_id'], 'root')

    def test_unresolved_intent_can_use_neutral_main_guidance(self):
        self.r.record_intake(self.mid, 'Create a WebP image.')
        # Fresh Gate and tier still matter to the old runtime; this test only
        # exercises the main-owned procedure choice once that routing exists.
        self.r.append_decision(self.mid, {
            'request_id': 'fresh-intake-gate', 'step': 'gate',
            'status': 'succeeded', 'inference_succeeded': True,
            'decision_valid': True, 'result': {'decision': 'NEW', 'needs_review': False}})
        self.r.route_task(self.mid)
        out = self.call('select', choice_id='general',
                        rationale='General guide can assist this unfamiliar output format.')
        self.assertEqual(out['selection_source'], 'main')
        self.assertEqual(out['kind'], 'gate')
        self.assertFalse(out.get('inference_counted', False))


if __name__ == '__main__':
    unittest.main()

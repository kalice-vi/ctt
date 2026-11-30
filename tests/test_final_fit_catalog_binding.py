"""Final fit ordering and catalogue-selection consistency regressions."""
import unittest
from unittest.mock import patch
import test_workflow_service_concurrency as fixtures
from test_workflow_integration import fake_choice


class FinalFitAndSelection(unittest.TestCase):
    setUp = fixtures.ServiceConcurrencyIntegration.setUp
    state = fixtures.ServiceConcurrencyIntegration.state
    choose = fixtures.ServiceConcurrencyIntegration.choose
    select_path = fixtures.ServiceConcurrencyIntegration.select_path
    observe = fixtures.ServiceConcurrencyIntegration.observe
    walk = fixtures.ServiceConcurrencyIntegration.walk
    verified = fixtures.ServiceConcurrencyIntegration.verified

    def test_partial_workflow_reflection_refuses_before_inference(self):
        state = self.select_path()
        page = self.service.page(state)
        source = self.observe({'label':'first-page-work'})
        state = self.service.next(page['state'], {'source_tool_call_ids':[source]})['state']
        self.assertIsNotNone(state['pyramid']['current_page'])
        state = self.verified(state)
        calls = []
        fixture = fake_choice('keep', 'early-fit')
        def inference(**kwargs):
            calls.append(kwargs)
            return fixture(**kwargs)
        with patch.object(self.helper, 'choose_options', inference):
            with self.assertRaisesRegex(ValueError, 'complete|final'):
                self.service.reflect(state)
        self.assertEqual(calls, [])
        self.assertFalse(self.state()['pyramid']['reflection'].get('current'))

    def test_direct_reflection_checkpoint_rejects_partial_workflow(self):
        state = self.verified(self.select_path())
        selection = state['pyramid']['selection']
        features = self.service._features(state, gate_id=selection['gate_id'],
            workflow_id=selection['workflow_id'], fit=True,
            metrics=self.service._metrics(state, selection), revision=selection['revision'])
        fixture = fake_choice('keep', 'direct-early-fit')
        result = fixture(options={'keep':'Keep the workflow'}, evidence=features,
                         phase='workflow_fit', mission_id=self.mid)
        self.r.append_decision(self.mid, result['receipt'])
        with self.assertRaisesRegex(ValueError, 'complete|final'):
            self.r.checkpoint(self.mid, 'workflow_reflection', {
                'request_id':result['request_id'], 'action':'keep',
                'input_fingerprint':result['input_fingerprint']})
        self.assertFalse(self.state()['pyramid']['reflection'].get('current'))

    def test_catalog_growth_during_selection_cannot_bind_new_revision_to_old_menu(self):
        before = self.state()
        old_revision = self.service._revision()
        menu = self.service.catalog.menu('root', self.service._tier(before))
        candidate = self.service.catalog.materialize(['contract','test','delivery'],
            'Concurrent catalogue branch', 'general')
        proposed = self.service.catalog.propose(candidate)
        result = self.service.catalog.activate(proposed['proposal_hash'],
            fixtures.engine_evidence(proposed['candidate_hash']))
        self.assertTrue(result['activated'], result)
        self.assertNotEqual(self.service._revision(), old_revision)
        # A main choice bound to the menu read before growth must be refused.
        with self.assertRaisesRegex(ValueError, 'catalog|menu|revision'):
            self.service.select(self.state(), {'choice_id': 'general',
                'rationale': 'Main selects the general family.', 'revision': menu['revision']})
        self.assertEqual(self.state()['pyramid']['gate_id'], 'root')
        self.assertFalse(self.state()['pyramid']['selection'])


if __name__ == '__main__':
    unittest.main()

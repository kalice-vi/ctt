"""Closure cannot certify caller flags or fit inferred before completion."""
import unittest
from unittest.mock import patch
import test_workflow_service_concurrency as fixtures
from test_workflow_integration import fake_choice


class ActivationAndFitAuthority(unittest.TestCase):
    setUp = fixtures.ServiceConcurrencyIntegration.setUp
    state = fixtures.ServiceConcurrencyIntegration.state
    choose = fixtures.ServiceConcurrencyIntegration.choose
    select_path = fixtures.ServiceConcurrencyIntegration.select_path
    observe = fixtures.ServiceConcurrencyIntegration.observe
    walk = fixtures.ServiceConcurrencyIntegration.walk
    verified = fixtures.ServiceConcurrencyIntegration.verified

    def test_public_candidate_checkpoint_cannot_assert_activation(self):
        state = self.verified(self.walk(self.select_path()))
        fit, _ = self.choose('create_child', 'fit-auth', 'reflect')
        proposed = self.service.propose(fit['state'], {
            'node_sequence':['contract','test'], 'title':'Candidate authority'})
        before = self.state()
        candidate = before['pyramid']['candidate']
        with self.assertRaisesRegex(ValueError, 'activation|activated|commit'):
            self.r.checkpoint(self.mid, 'workflow_candidate', dict(candidate, activated=True))
        after = self.state()
        self.assertEqual(after['checkpoint_version'], before['checkpoint_version'])
        self.assertFalse(after['pyramid']['candidate'].get('activated'))
        self.assertEqual(list((self.bundle/'workflows').glob('learned-*')), [])

    def test_early_fit_receipt_cannot_become_final_after_later_page_work(self):
        state = self.verified(self.select_path())
        selection = state['pyramid']['selection']
        features = self.service._features(state, gate_id=selection['gate_id'],
            workflow_id=selection['workflow_id'],fit=True,
            metrics=self.service._metrics(state,selection), revision=selection['revision'])
        fixture = fake_choice('keep','early-external-fit')
        result = fixture(options={'keep':'Keep unchanged'},evidence=features,
            phase='workflow_fit',mission_id=self.mid)
        self.r.append_decision(self.mid,result['receipt'])
        state = self.walk(self.state())
        self.assertIsNone(state['pyramid']['current_page'])
        with self.assertRaisesRegex(ValueError, 'completion|workflow|final|page'):
            self.r.checkpoint(self.mid,'workflow_reflection',{
                'request_id':result['request_id'],'action':'keep',
                'input_fingerprint':result['input_fingerprint']})
        self.assertFalse(self.state()['pyramid']['reflection'].get('current'))

    def test_fit_receipt_for_different_workflow_rejected(self):
        state = self.verified(self.walk(self.select_path()))
        selection = state['pyramid']['selection']
        features = self.service._features(state, gate_id=selection['gate_id'],
            workflow_id='fix-app',fit=True,metrics=self.service._metrics(state,selection),
            revision=selection['revision'])
        fixture = fake_choice('keep','wrong-workflow-fit')
        result = fixture(options={'keep':'Keep unchanged'},evidence=features,
            phase='workflow_fit',mission_id=self.mid)
        self.r.append_decision(self.mid,result['receipt'])
        with self.assertRaisesRegex(ValueError, 'selection|workflow'):
            self.r.checkpoint(self.mid,'workflow_reflection',{
                'request_id':result['request_id'],'action':'keep',
                'input_fingerprint':result['input_fingerprint']})
        self.assertFalse(self.state()['pyramid']['reflection'].get('current'))


if __name__ == '__main__':
    unittest.main()

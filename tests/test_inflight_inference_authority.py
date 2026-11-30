"""In-flight inference must commit only the authority it evaluated."""
import unittest
from unittest.mock import patch
import test_workflow_service_concurrency as fixtures
from test_workflow_integration import fake_choice


class InferenceAuthority(unittest.TestCase):
    setUp = fixtures.ServiceConcurrencyIntegration.setUp
    state = fixtures.ServiceConcurrencyIntegration.state
    choose = fixtures.ServiceConcurrencyIntegration.choose
    select_path = fixtures.ServiceConcurrencyIntegration.select_path
    observe = fixtures.ServiceConcurrencyIntegration.observe
    walk = fixtures.ServiceConcurrencyIntegration.walk
    verified = fixtures.ServiceConcurrencyIntegration.verified

    def test_same_tier_intake_change_during_selection_refuses_old_receipt(self):
        before = self.state()
        old_intake = before['workflow']['intake_revision']
        self.r.record_intake(self.mid, 'Create a reusable data report script with a second output field')
        # A main choice inspected before the intake change must be refused.
        with self.assertRaisesRegex(ValueError, 'intake|revision'):
            self.service.select(self.state(), {'choice_id': 'general',
                'rationale': 'Main selects the general family.',
                'intake_revision': old_intake})
        current = self.state()
        self.assertEqual(current['workflow']['tier'], before['workflow']['tier'])
        self.assertGreater(current['workflow']['intake_revision'], before['workflow']['intake_revision'])
        self.assertEqual(current['pyramid']['gate_id'], 'root')
        self.assertFalse(current['pyramid']['selection'])

    def test_pass_to_pass_check_change_during_fit_refuses_old_evidence(self):
        state = self.select_path()
        state = self.walk(state)
        state = self.verified(state)
        fixture = fake_choice('create_child', 'check-cycle-race')
        checked = []

        def changed_verification(**kwargs):
            checked.append(kwargs)
            source = self.observe({'label':'new-final-check'})
            self.r.checkpoint(self.mid, 'verification', {
                'result':'pass', 'checks':[{'id':'new-final', 'verdict':'pass',
                                          'source_tool_call_id':source}], 'gaps':[]})
            return fixture(**kwargs)

        with patch.object(self.helper, 'choose_options', changed_verification):
            with self.assertRaisesRegex(ValueError, 'verification|fingerprint|cycle'):
                self.service.reflect(state)
        current = self.state()
        self.assertEqual(len(checked), 1)
        self.assertEqual(current['verification']['result'], 'pass')
        self.assertFalse(current['pyramid']['reflection'].get('current'))
        self.assertFalse(current['pyramid']['candidate'])


if __name__ == '__main__':
    unittest.main()

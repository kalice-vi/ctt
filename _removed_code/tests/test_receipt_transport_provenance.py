"""A typed decision may only bind when its receipt proves native transport."""
import unittest

import test_workflow_integration as integration


class ReceiptTransportProvenance(unittest.TestCase):
    def setUp(self):
        self.case = integration.WorkflowIntegration()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.svc = self.case.host.service()

    @staticmethod
    def result(**receipt):
        body = {
            'ok': True, 'decision': 'keep', 'test_mode': False,
            'native_decisions': True, 'needs_review': False,
            'input_fingerprint': 'f' * 64,
            'receipt': {
                'step': 'workflow_fit', 'phase': 'workflow_fit',
                'inference_succeeded': True, 'decision_valid': True,
                'test_mode': False, 'native_decisions': True,
                'network_called': True, 'http_status': 200,
                'actual_model': 'gemini-decision-1',
                'input_fingerprint': 'f' * 64,
            },
        }
        body['receipt'].update(receipt)
        return body

    def test_native_receipt_binds(self):
        receipt, fingerprint = self.svc._check_choice(
            self.result(), 'workflow_fit', 'keep')
        self.assertEqual(fingerprint, 'f' * 64)
        self.assertEqual(receipt['http_status'], 200)

    def test_receipt_without_http_status_cannot_bind(self):
        body = self.result()
        body['receipt'].pop('http_status')
        with self.assertRaisesRegex(ValueError, 'provenance'):
            self.svc._check_choice(body, 'workflow_fit', 'keep')

    def test_receipt_without_network_or_model_cannot_bind(self):
        for missing in ('network_called', 'actual_model'):
            body = self.result()
            body['receipt'][missing] = None
            with self.assertRaisesRegex(ValueError, 'provenance'):
                self.svc._check_choice(body, 'workflow_fit', 'keep')

    def test_fixture_receipt_cannot_bind(self):
        with self.assertRaisesRegex(ValueError, 'test-mode|Fixture'):
            self.svc._check_choice(self.result(test_mode=True), 'workflow_fit', 'keep')

    def test_forged_fingerprint_cannot_bind(self):
        body = self.result(input_fingerprint='a' * 64)
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            self.svc._check_choice(body, 'workflow_fit', 'keep')


if __name__ == '__main__':
    unittest.main()
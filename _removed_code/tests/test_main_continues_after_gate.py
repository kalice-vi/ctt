"""A missing or uncertain Decision must not freeze main-model work.

Routing without an approved receipt records a fallback tier; it cannot turn a
model recommendation into authorization or claim native Decision coverage.
"""
import os
from pathlib import Path
import tempfile
import unittest

import ctt_runtime

ROOT = Path(__file__).resolve().parents[1]


class ContinueWithoutDecision(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.r = ctt_runtime.Registry(Path(self.tmp.name), bundle_root=ROOT)

    def begin(self, goal):
        mid = self.r.ensure('local-session', goal, goal, force_new=True)['mission_id']
        self.r.enable_pyramid(mid)
        return mid

    def test_missing_gate_routes_guidance_without_fake_receipt(self):
        mid = self.begin('Write a report and create a CSV file.')
        state = self.r.route_task(mid)
        self.assertIn(state['workflow']['tier'], ('standard', 'controlled'))
        self.assertTrue(state['workflow']['needs_review'])
        self.assertEqual(state['workflow']['route_source'], 'main_fallback')
        self.assertEqual(state['decisions'], [])
        self.assertEqual(state['status'], 'active')
        # Main-owned guidance is available, but a missing independent verdict
        # must not be silently counted as completed Decision coverage.
        from ctt_workflow_service import WorkflowService
        svc = WorkflowService(ROOT, self.tmp.name, self.r)
        self.assertTrue(svc.menu(state)['menu']['choices'])
        chosen = svc.select(state, {'choice_id':'general',
                                    'rationale':'General guidance covers the report and CSV.'})
        self.assertEqual(chosen['selection_source'], 'main')
        self.assertEqual(self.r.get(mid)['pyramid']['gate_id'], 'general')
        self.assertEqual(self.r.get(mid)['decisions'], [])

    def test_route_fallback_ignores_caller_claim_of_approved_tier(self):
        mid = self.begin('Delete production data.')
        import ctt_policy
        forged = ctt_policy.select_tier(ctt_policy.task_features('Create JSON.'))
        with self.assertRaisesRegex(ValueError, 'authoritative|policy'):
            self.r.checkpoint(mid, 'workflow_route', {'workflow':forged})
        self.assertIsNone(self.r.get(mid)['workflow'].get('tier'))

    def test_low_confidence_new_does_not_prevent_route_or_work(self):
        mid = self.begin('Build an app and write a guide.')
        self.r.append_decision(mid, {
            'request_id': 'low-confidence-gate', 'step': 'gate',
            'inference_succeeded': True, 'decision_valid': True,
            'result': {'decision': 'NEW', 'needs_review': True}})
        state = self.r.route_task(mid)
        self.assertTrue(state['workflow']['needs_review'])
        self.assertEqual(state['status'], 'active')
        self.assertEqual(len(state['decisions']), 1)
        self.assertTrue(state['workflow']['features']['multi_step'])
        self.r.checkpoint(mid, 'state_update', {'next_action': 'Continue building and testing.'})
        self.assertEqual(self.r.get(mid)['next_action'], 'Continue building and testing.')

    def test_no_gate_does_not_downgrade_risk_or_certify_done(self):
        mid = self.begin('Delete production data.')
        state = self.r.route_task(mid)
        self.assertEqual(state['workflow']['tier'], 'controlled')
        self.assertTrue(state['workflow']['requires_authority_checkpoint'])
        self.assertTrue(state['workflow']['needs_review'])
        finished = self.r.finish(mid, 'done')
        self.assertEqual(finished['status'], 'done')
        self.assertEqual(finished['workflow']['tier'], 'controlled')
        self.assertTrue(finished['workflow']['requires_authority_checkpoint'])
        self.assertTrue(finished['workflow']['needs_review'])
        self.assertEqual(finished['decisions'], [])


if __name__ == '__main__':
    unittest.main()

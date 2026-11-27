"""Main review must survive real validation through an explicit fresh rebind.
Synthetic tool payloads below test the execution classifier, not live checks.
"""
import unittest
import test_main_owned_learning as main_review


class MainReviewExecutionLifecycle(unittest.TestCase):
    def setUp(self):
        self.fx=main_review.MainOwnedReview(methodName='test_review_is_authoritative_without_native_fit_inference')
        self.fx.setUp();self.addCleanup(self.fx.doCleanups)

    def test_real_execution_invalidates_but_same_review_can_rebind_after_fresh_verify(self):
        payload=main_review.review_payload('improve',rationale='Observed guide omits a strict type boundary.',
            findings=[{'weakness':'Strict type boundary absent','change':'Add exact type comparison',
                'source_tool_call_ids':['review-guide-read']}])
        self.fx.call('review',payload=payload)
        proposal=self.fx.call('propose',node_sequence=['contract','test'],title='Strict type guide')
        before=self.fx.state_now()['pyramid']['reflection']['content_hash']
        self.fx.r.record_tool('s','host-s','terminal',{'command':'python3 candidate_checks.py'},
            {'exit_code':0,'output':'candidate validation completed'},'real-command-validation')
        self.assertFalse(self.fx.state_now()['pyramid']['reflection']['current'])
        self.fx.fail_call('review','verification|passing',payload=payload)
        self.fx.fx.verify(source_id='fresh-artifact-validation')
        rebound=self.fx.call('review',payload=payload)
        self.assertEqual(rebound['action'],'improve')
        self.assertNotEqual(rebound['content_hash'],before)
        self.assertTrue(self.fx.state_now()['pyramid']['reflection']['current'])
        self.assertEqual(self.fx.state_now()['pyramid']['candidate']['id'],proposal['candidate_hash'])
        changed=dict(payload,rationale='Replace the original justification')
        self.fx.fail_call('review','frozen|same|replace',payload=changed)

    def test_improvement_requires_a_concrete_observed_finding(self):
        self.fx.fail_call('review','finding',payload=main_review.review_payload('improve'))


if __name__=='__main__':unittest.main()

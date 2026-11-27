"""Public main-review checkpoints cannot smuggle counters or flip authority."""
import unittest
import test_main_owned_learning as fixture


class MainReviewAuthority(unittest.TestCase):
    def setUp(self):
        self.fx=fixture.MainOwnedReview(methodName='test_review_is_authoritative_without_native_fit_inference')
        self.fx.setUp();self.addCleanup(self.fx.doCleanups)

    def test_direct_review_cannot_supply_fake_metric_or_approval_fields(self):
        self.fx.reviewed('keep')
        clean=dict(self.fx.state_now()['pyramid']['review']);clean.pop('current',None)
        for field,value in [('metrics',{'instruction_bytes_before':9999,'instruction_bytes_after':1}),
                            ('approval_ok',True),('reviewer','not-an-actor'),
                            ('quality_facts',{'coverage_before':1,'coverage_after':99,'regression_count':0})]:
            with self.subTest(field=field):
                payload={**clean,field:value}
                with self.assertRaisesRegex(ValueError,'Unknown|authority|metric'):
                    self.fx.r.checkpoint(self.fx.mid,'workflow_review',payload)

    def test_identical_review_is_idempotent_but_same_cycle_change_is_refused(self):
        first=self.fx.reviewed('keep');seq=self.fx.r.journal_count(self.fx.mid)
        self.fx.reviewed('keep')
        self.assertEqual(self.fx.r.journal_count(self.fx.mid),seq)
        self.fx.fail_call('review','review|current|cycle',payload=fixture.review_payload('improve',
            rationale='Change the authority without new evidence',findings=[{
                'weakness':'Changed conclusion','change':'Create guide',
                'source_tool_call_ids':['review-guide-read']}]))
        self.assertEqual(self.fx.state_now()['pyramid']['reflection']['request_id'],first['request_id'])

    def test_finding_requires_nonempty_unique_observed_sources(self):
        for ids in ([], ['review-guide-read','review-guide-read']):
            self.fx.fail_call('review','finding|provenance',payload=fixture.review_payload('improve',findings=[{
                'weakness':'A boundary is missing','change':'Add boundary checks','source_tool_call_ids':ids}]))


if __name__=='__main__':unittest.main()

"""Candidate metrics measure actual material, not mutable review counters."""
import unittest
import test_main_owned_learning as main_review


class CandidateMetrics(unittest.TestCase):
    def setUp(self):
        self.fx=main_review.MainOwnedReview(methodName='test_review_is_authoritative_without_native_fit_inference')
        self.fx.setUp();self.addCleanup(self.fx.doCleanups)

    def test_proposal_returns_real_before_after_and_labels_completion_metrics(self):
        self.fx.reviewed('improve',findings=[{'weakness':'Boundary instruction absent',
            'change':'Add a small guide', 'source_tool_call_ids':['review-guide-read']}])
        out=self.fx.call('propose',node_sequence=['contract','test'],title='Boundary candidate',new_nodes=[{
            'node_id':'learned-boundary-metrics','title':'Boundary check','guide':'Check the exact key set.','executable':False}])
        svc=self.fx.host.service();state=self.fx.state_now();record=svc._load_candidate(self.fx.mid,state)
        metrics=out['metrics']
        before_nodes=[x['node_id'] for x in svc._workflow_pages(state['pyramid']['selection']['workflow_id'],state['pyramid']['selection']['first_page'])]
        self.assertEqual(metrics['instruction_bytes_before'],svc._guide_bytes(before_nodes))
        self.assertEqual(metrics['instruction_bytes_after'],svc._guide_bytes(['contract','test'])+len('Check the exact key set.'.encode()))
        self.assertEqual(metrics['steps_after'],3)
        self.assertEqual(metrics['metric_kind'],'candidate_material_comparison')
        self.assertEqual(svc._metrics(state)['metric_kind'],'workflow_completion')
        self.assertEqual(record['metrics'],metrics)


if __name__=='__main__':unittest.main()

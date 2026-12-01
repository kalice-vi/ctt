"""Quality learning must support real guide growth, never hidden regressions.
All observations here are explicit unit fixtures, not live execution evidence.
"""
import unittest
import test_main_owned_learning as main_review


class LearningGrowthRegression(unittest.TestCase):
    def setUp(self):
        self.fx = main_review.MainOwnedReview(methodName='test_review_is_authoritative_without_native_fit_inference')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def evidence(self, candidate_hash, regression=0):
        checks=[]
        facts={'candidate_hash':candidate_hash, 'verdict':'pass', 'reviewer':'unit-builder',
               'coverage_before':2, 'coverage_after':4, 'regression_count':regression}
        for name in ('unit-structure','unit-coverage'):
            sid=self.fx.observe_with(name, facts)
            checks.append({'id':name,'verdict':'pass','source_tool_call_id':sid,'candidate_hash':candidate_hash})
        sid=self.fx.observe_with('unit-independent',dict(facts,reviewer='unit-reviewer'))
        return {'candidate_hash':candidate_hash,'checks':checks,'independent_test':{
            'candidate_hash':candidate_hash,'verdict':'pass','source_tool_call_id':sid,'reviewer':'unit-reviewer'}}

    def test_observed_quality_gain_accepts_larger_guide_without_step_reduction(self):
        self.fx.reviewed('improve', findings=[{'weakness':'Strict type boundary is absent',
            'change':'Add exact type and key instructions', 'source_tool_call_ids':['review-guide-read']}])
        sequence=['contract','data-transform','test','review','delivery']
        proposed=self.fx.call('propose',node_sequence=sequence,title='Strict JSON guidance',new_nodes=[{
            'node_id':'learned-strict-json','title':'Strict JSON validation','executable':False,
            'guide':'Check exact key sets and compare each field using strict runtime types. Reject bool as integer. '*12}])
        svc=self.fx.host.service();s=self.fx.state_now();record=svc._load_candidate(self.fx.mid,s)
        before=record['metrics'];candidate=record['candidate']
        after=svc._guide_bytes(candidate['node_sequence'])+sum(len(x['guide'].encode('utf-8')) for x in candidate['new_nodes'])
        self.assertGreater(after,before['instruction_bytes_before'])
        activated=self.fx.call('activate',evidence=self.evidence(proposed['candidate_hash']))
        self.assertTrue(activated['activated'])

    def test_observed_regression_refuses_even_when_candidate_is_shorter(self):
        self.fx.reviewed('improve', findings=[{'weakness':'Repeated guide work',
            'change':'Shorten after checking boundaries', 'source_tool_call_ids':['review-guide-read']}])
        proposed=self.fx.call('propose',node_sequence=['contract','test'],title='Shorter guidance')
        self.fx.fail_call('activate','regression',evidence=self.evidence(proposed['candidate_hash'],regression=1))


if __name__=='__main__':unittest.main()

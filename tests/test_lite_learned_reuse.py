"""A passive refinement of an eligible Lite workflow must remain reusable there."""
import unittest
import test_workflow_integration as integration


class LiteLearnedEligibility(unittest.TestCase):
    def test_passive_lite_proposal_keeps_eligibility_without_executable_promotion(self):
        fx=integration.WorkflowIntegration(methodName='test_menu_is_compact_and_root_has_ten_families')
        fx.setUp();self.addCleanup(fx.doCleanups)
        # This is an explicit unit fixture, never claimed as real inference.
        state=fx.r.ensure('lite-json','Create a JSON file with name Mira and age 31.','lite-start',force_new=True)
        mid=state['mission_id'];fx.r.enable_pyramid(mid);fx.r.record_intake(mid,state['goal'])
        fx.r.append_decision(mid,{'request_id':'unit-lite-gate','step':'gate','status':'succeeded',
            'actual_model':'fixture-live-shaped','inference_succeeded':True,'decision_valid':True,
            'test_mode':False,'result':{'decision':'NEW','needs_review':False}})
        fx.r.route_task(mid);self.assertEqual(fx.r.get(mid)['workflow']['tier'],'lite')
        svc=fx.host.service()
        svc.select(fx.r.get(mid));svc.select(fx.r.get(mid))
        while fx.r.get(mid)['pyramid']['current_page'] is not None:
            pg=svc.page(fx.r.get(mid))['page'];sid='unit-work-'+pg['page_id']
            fx.r.record_tool('lite-json','','read_file',{'path':'fixture'}, {'content':'fixture observed'},sid)
            svc.next(fx.r.get(mid),{'source_tool_call_ids':[sid]})
        fx.r.record_tool('lite-json','','terminal',{'label':'unit-check'}, {'exit_code':0,'verdict':'pass'},'lite-check')
        fx.r.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'unit-check','verdict':'pass','source_tool_call_id':'lite-check'}],'gaps':[]})
        payload={'action':'improve','rationale':'Strict boundary absent in observed guide.',
            'findings':[{'weakness':'Missing strict type boundary','change':'Add boundary check','source_tool_call_ids':['lite-check']}],
            'source_tool_call_ids':['lite-check']}
        svc.review(fx.r.get(mid),payload)
        out=svc.propose(fx.r.get(mid),{'node_sequence':['contract','json-data','test','delivery'],
            'title':'Strict JSON validation','new_nodes':[{'node_id':'learned-lite-types','title':'Strict types',
                'guide':'Check exact keys and strict runtime types.','executable':False}]})
        record=svc._load_candidate(mid,fx.r.get(mid))
        self.assertIn('lite',record['candidate']['tiers'])
        self.assertFalse(any(x.get('executable') for x in record['candidate']['new_nodes']))


if __name__=='__main__':unittest.main()

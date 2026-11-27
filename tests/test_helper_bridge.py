import importlib.util,pathlib,sys,tempfile,unittest,json,os
STAGE=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(STAGE));from ctt_runtime import Registry
spec=importlib.util.spec_from_file_location('helper_bridge',STAGE/'skills/ctt/decisions/decision_call.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
class Bridge(unittest.TestCase):
    def test_helper_receipt_persists_in_authoritative_db(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            r=Registry(pathlib.Path(tmp));s=r.ensure('s','goal','k');helper.record_state(s['state_path'],{'request_id':'r1','timestamp':'t','alias':'gemini-decision-1','actual_model':'gemini-decision-1','step':'gate','status':'succeeded','inference_succeeded':True,'decision_valid':True})
            self.assertEqual(r.get(s['mission_id'])['tracking']['gemini-decision-1_calls'],1)
    def test_runtime_event_policy_does_not_force_obvious_phase_calls(self):
        phases=['gate','verify','close']
        rows=[{'verification_fingerprint':helper.verification_fingerprint({}),'request_id':p,'step':p,'status':'succeeded','inference_succeeded':True,'decision_valid':True} for p in phases]
        audit=helper.audit_state({'checkpoint_version':5,'workflow':{'decision_policy':'event_driven'},'decisions':rows})
        self.assertTrue(audit['workflow_decisions_complete']);self.assertEqual(audit['required_decision_phases'],phases)
    def test_private_runtime_packet_has_no_raw_goal_or_evidence(self):
        state={'goal':'Private accounting company salary','privacy':'private','checkpoint_version':1,'evidence':[{'source':'private bank','claim':'secret employee'}],'verification':{'result':'pending'}}
        text=json.dumps(helper.phase_packet('gate',state));self.assertNotIn('Private accounting',text);self.assertNotIn('secret employee',text)
if __name__=='__main__':unittest.main(verbosity=2)

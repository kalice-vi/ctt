import importlib.util,pathlib,sys,unittest
HERE=pathlib.Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location('ctt_self_reference',HERE/'skills/ctt/decisions/decision_call.py');helper=importlib.util.module_from_spec(sp);sp.loader.exec_module(helper)
class PhaseSelfReference(unittest.TestCase):
    def state(self):
        return {'goal':'private objective','privacy':'private','checkpoint_version':5,'workflow':{'decision_policy':'event_driven'},'status':'verifying','verification':{'result':'pass','checks':[{'id':'behavior','verdict':'pass'}],'gaps':[]},'decisions':[{'request_id':p,'step':p,'status':'succeeded','actual_model':'gemini-decision-1','inference_succeeded':True,'decision_valid':True} for p in ['gate','verify']]}
    def test_close_packet_asks_about_prior_phases_not_its_own_absent_receipt(self):
        state=self.state()
        for d in state['decisions']: d['verification_fingerprint']=helper.verification_fingerprint(state)
        packet=helper.phase_packet('close',state)
        self.assertIn('prior_phase_coverage',packet)
        self.assertEqual(packet['prior_phase_coverage']['missing_prior_decision_phases'],[])
        self.assertEqual(packet['prior_phase_coverage']['currently_evaluated_phase'],'close')
        self.assertEqual(helper.audit_state(state)['missing_required_decision_phases'],['close'])
    def test_missing_verify_not_hidden_from_close_packet(self):
        state=self.state();state['decisions']=state['decisions'][:1]
        packet=helper.phase_packet('close',state)
        self.assertIn('prior_phase_coverage',packet)
        self.assertIn('verify',packet['prior_phase_coverage']['missing_prior_decision_phases'])
if __name__=='__main__':unittest.main()

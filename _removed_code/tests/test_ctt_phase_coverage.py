import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1] / 'skills/ctt'
spec=importlib.util.spec_from_file_location('phase_ctt',ROOT/'decisions/decision_call.py')
dec=importlib.util.module_from_spec(spec); spec.loader.exec_module(dec)

class PhaseContract(unittest.TestCase):
    def test_each_executed_step_has_explicit_decision_call(self):
        for name in ['01-gate','02-research','03-strategy','04-design','05-execute','06-verify','07-close']:
            with self.subTest(name=name):
                text=(ROOT/'references'/f'{name}.md').read_text(encoding='utf-8')
                self.assertIn('decision_call.py',text)
                self.assertIn('--phase',text)
                self.assertIn('--state',text)
    def test_default_templates_cover_every_phase(self):
        state={'privacy':'public','goal':'Build a small clock app','evidence':[{'source':'test','claim':'browser exists'}]}
        for phase in ['gate','research','strategy','design','execute','verify','close']:
            with self.subTest(phase=phase):
                packet=dec.phase_packet(phase,state)
                self.assertEqual(packet['step'],phase)
                self.assertGreaterEqual(len(packet['criteria']),2)
                self.assertIn('question',packet)
                self.assertEqual(packet['goal'],state['goal'])
    def test_two_calls_cannot_pass_phase_coverage(self):
        with tempfile.TemporaryDirectory(dir=__import__('os').environ.get('TMPDIR')) as tmp:
            path=Path(tmp)/'state.json'; path.write_text('{"decisions":[],"tracking":{}}')
            for phase in ['gate','close']:
                dec.record_state(path,{'verification_fingerprint':dec.verification_fingerprint({}),'request_id':phase,'step':phase,'status':'succeeded','inference_succeeded':True,'decision_valid':True,'actual_model':'gemini-decision-1'})
            state=json.loads(path.read_text())
            self.assertEqual(state['tracking']['missing_required_decision_phases'],['research','execute','verify'])
            self.assertFalse(dec.audit_state(state)['workflow_decisions_complete'])
    def test_optional_phases_only_required_when_executed(self):
        state={'workflow':{'executed_phases':['strategy','design']},'decisions':[{'request_id':p,'step':p,'inference_succeeded':True,'decision_valid':True,'actual_model':'gemini-decision-1'} for p in ['gate','research','execute','verify','close']]}

        for d in state['decisions']: d['verification_fingerprint']=dec.verification_fingerprint(state)
        report=dec.audit_state(state)
        self.assertEqual(report['missing_required_decision_phases'],['strategy','design'])
        self.assertFalse(report['workflow_decisions_complete'])
    def test_successful_coverage_is_phase_based_not_a_count_target(self):
        state={'decisions':[{'request_id':str(i),'step':'gate','inference_succeeded':True,'decision_valid':True,'actual_model':'gemini-decision-1'} for i in range(10)]}
        self.assertFalse(dec.audit_state(state)['workflow_decisions_complete'])
        state['decisions']=[{'request_id':p,'step':p,'inference_succeeded':True,'decision_valid':True,'actual_model':'gemini-decision-1'} for p in ['gate','research','execute','verify','close']]

        for d in state['decisions']: d['verification_fingerprint']=dec.verification_fingerprint(state)
        self.assertTrue(dec.audit_state(state)['workflow_decisions_complete'])

    def test_optional_receipt_does_not_change_policy_required_phases(self):
        state={'workflow':{'decision_policy':'adaptive','tier':'standard'},
               'decisions':[{'request_id':p,'step':p,'inference_succeeded':True,
                             'decision_valid':True,'actual_model':'gemini-decision-1'}
                            for p in ['gate','research','execute','verify','close']]}
        for d in state['decisions']:
            d['verification_fingerprint']=dec.verification_fingerprint(state)
        report=dec.audit_state(state)
        self.assertEqual(report['required_decision_phases'],['gate','verify','close'])
        self.assertEqual(report['missing_required_decision_phases'],[])

if __name__=='__main__': unittest.main(verbosity=2)

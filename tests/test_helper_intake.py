import importlib.util, json, os, pathlib, subprocess, tempfile, unittest
from unittest.mock import patch

import os
tempfile.tempdir = os.environ.get("TMPDIR") or str(pathlib.Path(__file__).resolve().parents[2])
STAGE=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('ctt_helper_v4_fixture',STAGE/'skills/ctt/decisions/decision_call.py');dec=importlib.util.module_from_spec(spec);spec.loader.exec_module(dec)
class HelperIntake(unittest.TestCase):
    def test_missing_goal_rejected_before_receipt_and_network(self):
        with patch.object(dec,'load_env',return_value={'GEMINI_API_KEY':'fixture-only'}),patch.object(dec,'save_receipt') as save,patch.object(dec.urllib.request,'build_opener') as net:
            result=dec.decide({'step':'gate','goal':'','criteria':{'NEW':'New','SKIP':'Skip'}})
            self.assertFalse(result['ok']);self.assertIn('goal',result['error'].lower());net.assert_not_called();save.assert_not_called()
    def test_phase_cli_missing_state_fails_without_creating_phantom_task(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as temp:
            p=pathlib.Path(temp)/'absent.json'
            cp=subprocess.run([__import__('sys').executable,str(STAGE/'skills/ctt/decisions/decision_call.py'),'--state',str(p),'--phase','gate'],capture_output=True,text=True,env={**os.environ,'HERMES_HOME':temp,'GEMINI_API_KEY':'','GOOGLE_API_KEY':''})
            self.assertNotEqual(cp.returncode,0);self.assertFalse(p.exists());self.assertIn('goal',cp.stdout.lower())
    def test_explicit_private_payload_blocked_before_any_network(self):
        with patch.object(dec,'load_env',return_value={'GEMINI_API_KEY':'fixture-only'}),patch.object(dec,'save_receipt'),patch.object(dec.urllib.request,'build_opener') as net:
            result=dec.decide({'step':'gate','goal':'Payroll reconciliation','privacy':'private','criteria':{'NEW':'New','SKIP':'Skip'}})
            self.assertFalse(result['ok']);self.assertIn('private',result['error'].lower());net.assert_not_called()
    def test_boolean_probabilities_and_confidence_are_invalid(self):
        for confidence,probs in [(True,{'NEW':.9,'SKIP':.1}),(.9,{'NEW':True,'SKIP':False})]:
            with self.assertRaises(ValueError):dec.normalize_choice({'type':'choice','choice':'NEW','confidence':confidence,'probabilities':probs},{'goal':'public test'},{'NEW':'New','SKIP':'Skip'})
if __name__=='__main__':unittest.main(verbosity=2)

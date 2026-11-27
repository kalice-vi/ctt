"""Regression tests for real blind-test failures. Fixtures are not inference evidence."""
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1] / 'skills/ctt'
spec=importlib.util.spec_from_file_location('regression_ctt',ROOT/'decisions/decision_call.py')
dec=importlib.util.module_from_spec(spec); spec.loader.exec_module(dec)

class RegressionTests(unittest.TestCase):
    def test_note_references_do_not_inflate_attempts_or_failures(self):
        with tempfile.TemporaryDirectory(dir=__import__('os').environ.get('TMPDIR')) as folder:
            p=Path(folder)/'state.json'
            successful={'request_id':'same','step':'research','status':'succeeded','inference_succeeded':True,'decision_valid':True,'actual_model':'gemini-decision-1'}
            state={'decisions':[successful,{'request_id':'same','step':'02','choice':'execute','why':'note only'},dict(successful)],'tracking':{}}
            p.write_text(json.dumps(state),encoding='utf-8')
            dec.record_state(p,{'request_id':'bad','step':'research','status':'failed','inference_succeeded':True,'decision_valid':False,'actual_model':'gemini-decision-1'})
            actual=json.loads(p.read_text())['tracking']
            self.assertEqual(actual['decision_requests'],2)
            self.assertEqual(actual['decision_calls'],2)
            self.assertEqual(actual['decision_successes'],1)
            self.assertEqual(actual['decision_failures'],1)
            self.assertEqual(actual['decision_phase_counts']['research'],1)
    def test_custom_route_mismatch_is_rejected_before_network(self):
        packet={'privacy':'public','step':'material_choice','goal':'clock','criteria':{'EXECUTE_DIRECT':'simple app','DESIGN':'needs plan'},'route_map':{'EXECUTE_DIRECT':'references/05-execute.md','DESIGN':'references/04-design.md'},'allowed_next_steps':['EXECUTE_DIRECT','DESIGN']}
        cfg={'default_alias':'gemini-decision-1','timeout':1,'aliases':{'gemini-decision-1':{'model':'gemini-decision-1','api_mode':'decisions'}}}
        recorded=[]
        with patch.object(dec,'load_env',return_value={'GEMINI_API_KEY':'unit-test-secret'}),patch.object(dec,'save_receipt',side_effect=lambda r,s:recorded.append(dict(r)) or 'fixture'),patch.object(dec.urllib.request,'build_opener') as network:
            actual=dec.decide(packet,config=cfg)
        self.assertFalse(actual['ok'])
        self.assertIn('allowed_next_steps',actual['error'])
        network.assert_not_called()
        self.assertFalse(recorded[-1]['inference_succeeded'])
    def test_packet_does_not_assert_done_before_close_decision(self):
        state={'goal':'deliver app','status':'done','evidence':[{'source':'browser','claim':'tests passed'}]}
        packet=dec.phase_packet('close',state)
        self.assertNotEqual(packet['state_summary']['status'],'done')
        self.assertEqual(packet['state_summary']['status'],'verifying')

if __name__=='__main__':unittest.main(verbosity=2)

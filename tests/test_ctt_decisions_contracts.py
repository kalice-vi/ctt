"""Additional contract tests against the installed canonical bundle.
HTTP doubles below are unit-test fixtures, never evidence of real inference.
Real-network proof is kept separately under plugin-data/ctt/decision-receipts.
"""
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('canonical_ctt_decisions', ROOT / 'skills/ctt/decisions/decision_call.py')
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)
CONFIG = {'default_alias':'gemini-decision-1','timeout':1,'allow_host_fallback':True,'aliases':{'gemini-decision-1':{'api_mode':'decisions','model':'gemini-decision-1','api_key_env':'GEMINI_API_KEY','base_url':'https://generativelanguage.googleapis.com/v1beta'}}}
INPUT = {'privacy':'public','step':'material_choice','question':'Which route?', 'goal':'Build a clock', 'criteria':{'NEW':'New actionable task', 'SKIP':'Trivial answer only'}, 'route_map':{'NEW':'references/02-research.md','SKIP':'close'}}

class Response(io.BytesIO):
    status = 200
    headers = {}
    def __enter__(self): return self
    def __exit__(self,*args): self.close()

class Contracts(unittest.TestCase):
    def test_dry_run_does_not_contact_network_or_write_receipts(self):
        with patch.object(dec,'load_env',return_value={'GEMINI_API_KEY':'unit-test-secret'}), patch.object(dec,'save_receipt') as save, patch.object(dec.urllib.request,'build_opener') as network:
            result=dec.decide(INPUT, config=CONFIG, dry_run=True)
            self.assertTrue(result['dry_run'])
            self.assertEqual(result['actual_model'],'gemini-decision-1')
            save.assert_not_called(); network.assert_not_called()
    def test_real_request_contract_uses_decisions_not_generate_content(self):
        captured=[]
        class Opener:
            def open(self,request,timeout):
                captured.append(request)
                return Response(json.dumps({'answers':{'route':{'type':'choice','choice':'NEW','confidence':.9,'probabilities':{'NEW':.9,'SKIP':.1}}},'usage':{'total_output_tokens':0}}).encode())
        receipts=[]
        with patch.object(dec,'load_env',return_value={'GEMINI_API_KEY':'unit-test-secret'}), patch.object(dec,'safe_json',side_effect=lambda x:json.dumps(x)), patch.object(dec,'save_receipt',side_effect=lambda r,s: receipts.append(dict(r)) or 'unit-fixture'), patch.object(dec.urllib.request,'build_opener',return_value=Opener()):
            result=dec.decide(INPUT,config=CONFIG)
        request=captured[0]; body=json.loads(request.data)
        self.assertEqual(request.full_url,'https://generativelanguage.googleapis.com/v1beta/decisions')
        self.assertEqual(request.get_method(),'POST')
        self.assertEqual(body['model'],'gemini-decision-1')
        self.assertEqual(body['questions']['route']['type'],'choice')
        self.assertEqual(result['next_step'],'references/02-research.md')
        self.assertEqual(receipts[-1]['usage']['total_output_tokens'],0)
    def test_http_failure_is_recorded_and_never_silently_replaced(self):
        class Opener:
            def open(self,request,timeout):
                raise dec.urllib.error.HTTPError(request.full_url,429,'rate limit',{},io.BytesIO(b'{"error":"quota"}'))
        receipts=[]
        with patch.object(dec,'load_env',return_value={'GEMINI_API_KEY':'unit-test-secret'}), patch.object(dec,'safe_json',side_effect=lambda x:json.dumps(x)), patch.object(dec,'save_receipt',side_effect=lambda r,s: receipts.append(dict(r)) or 'unit-fixture'), patch.object(dec.urllib.request,'build_opener',return_value=Opener()):
            result=dec.decide(INPUT,config=CONFIG)
        self.assertFalse(result['ok']); self.assertEqual(result['http_status'],429)
        self.assertFalse(receipts[-1]['inference_succeeded'])
        self.assertEqual(receipts[-1]['actual_model'],'gemini-decision-1')
    def test_low_confidence_is_flagged_for_review(self):
        result=dec.normalize_choice({'type':'choice','choice':'NEW','confidence':.51,'probabilities':{'NEW':.51,'SKIP':.49}},INPUT,INPUT['criteria'])
        self.assertTrue(result['needs_review'])
    def test_rejects_nonfinite_confidence_and_probability(self):
        for confidence,probs in [(math.nan,{'NEW':.9,'SKIP':.1}),(.9,{'NEW':math.nan,'SKIP':.1}), (1.1,{'NEW':.9,'SKIP':.1})]:
            with self.assertRaises(ValueError): dec.normalize_choice({'type':'choice','choice':'NEW','confidence':confidence,'probabilities':probs},INPUT,INPUT['criteria'])
    def test_endpoint_rejects_credentials_and_wrong_protocol(self):
        for url in ['http://example.com/v1beta','https://example.com/v1','https://a:b' + "@" + 'example.com/v1beta','https://example.com/v1beta?key=secret']:
            with self.assertRaises(ValueError): dec.decisions_endpoint(url)
    def test_no_google_key_is_attributed_to_host_model_not_gemini(self):
        class HostResult:
            provider='test-host'; model='test-actual-host-model'; text='{"choice":"NEW","confidence":0.9}'
        class Host:
            def complete(self,**kwargs): return HostResult()
        receipts=[]
        with patch.object(dec,'load_env',return_value={}),patch.object(dec,'safe_json',side_effect=lambda x:json.dumps(x)),patch.object(dec,'save_receipt',side_effect=lambda r,s:receipts.append(dict(r)) or 'unit-fixture'):
            result=dec.decide(INPUT,config=CONFIG,host_llm=Host())
        self.assertTrue(result['ok']); self.assertEqual(result['alias'],'host-auto')
        self.assertEqual(result['actual_model'],'test-actual-host-model')
        self.assertTrue(result['needs_review'])

if __name__=='__main__': unittest.main(verbosity=2)

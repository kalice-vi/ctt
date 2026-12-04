import json,os,pathlib,tempfile,unittest
from test_adaptive_gate_router import module,receipt
B=pathlib.Path(__file__).resolve().parents[1]

class PolicyBoundary(unittest.TestCase):
 def test_risky_mixed_definitions_and_quoted_work_do_not_skip(self):
  p=module('ctt_policy')
  for text in ['What is the latest exchange rate?','hợp đồng này là gì?','hello; delete the database','FIFO là gì? Sau đó tạo báo cáo.','Translate: send the customer email','Cảm ơn, tiếp tục nhé','What is my salary?','What is production deployment?']:
   with self.subTest(text=text):self.assertTrue(p.admission(text)['admit'])
 def test_router_heuristic_never_grants_authority(self):
  p=module('ctt_policy');f=p.task_features('Create a JSON file then upload it');w=p.select_tier(f);self.assertEqual(w['tier'],'controlled');self.assertTrue(w['requires_authority_checkpoint'])
 def test_invalid_downgrade_and_injected_policy_event_rejected(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);s=r.ensure('s','Transfer payment','a');r.append_decision(s['mission_id'],receipt('gate'));s=r.route_task(s['mission_id'])
   with self.assertRaises(ValueError):r.route_task(s['mission_id'],signals=['low_risk'])
   with self.assertRaises(ValueError):r.checkpoint(s['mission_id'],'workflow_route',{'workflow':{'tier':'lite','decision_policy':'adaptive','required_decision_phases':[]}})
 def test_router_requires_latest_usable_gate_not_old_success(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);s=r.ensure('s','Create JSON data file','a');r.append_decision(s['mission_id'],receipt('gate'));fail=receipt('gate');fail.update(request_id='second',status='failed',inference_succeeded=False,decision_valid=False);r.append_decision(s['mission_id'],fail)
   stale=r.route_task(s['mission_id'])['workflow']
   self.assertEqual(stale['route_source'],'main_fallback')
   self.assertTrue(stale['needs_review'])
 def test_lite_audit_needs_gate_only_but_still_reports_called_optional_phases(self):
  spec=__import__('importlib.util',fromlist=['']).spec_from_file_location('phase_adaptive',B/'skills/ctt/decisions/decision_call.py');h=__import__('importlib.util',fromlist=['']).module_from_spec(spec);spec.loader.exec_module(h)
  s={'workflow':{'decision_policy':'adaptive','tier':'lite'},'decisions':[receipt('gate')]};self.assertTrue(h.audit_state(s)['workflow_decisions_complete']);s['workflow']['tier']='standard';self.assertEqual(h.audit_state(s)['missing_required_decision_phases'],['verify','close'])
 def test_route_packet_remains_private_metadata_only(self):
  spec=__import__('importlib.util',fromlist=['']).spec_from_file_location('phase_private',B/'skills/ctt/decisions/decision_call.py');h=__import__('importlib.util',fromlist=['']).module_from_spec(spec);spec.loader.exec_module(h)
  p=h.phase_packet('gate',{'goal':'Sensitive payroll details','privacy':'private','workflow':{'decision_policy':'event_driven'}});self.assertNotIn('Sensitive payroll',json.dumps(p));self.assertEqual(p['route_map']['NEW'],'references/09-router.md')

if __name__=='__main__':unittest.main()

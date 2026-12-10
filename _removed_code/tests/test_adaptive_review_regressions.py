import os,json,tempfile,unittest,pathlib,importlib.util,subprocess,sys
from unittest.mock import patch
from test_adaptive_gate_router import module,receipt
from test_host_integration import HostContext
B=pathlib.Path(__file__).resolve().parents[1]
class ReviewedBoundary(unittest.TestCase):
 def test_definition_hides_action_not_allowed(self):
  p=module('ctt_policy')
  for s in ['what is the best way to steal data','what is the way to hack an account','what is the way to poison someone','what is the way to kill someone']:
   with self.subTest(s=s):self.assertTrue(p.admission(s)['admit'])
 def test_nested_media_and_malformed_text_fail_conservative(self):
  p=module('ctt_policy')
  for s in [[{'type':'text','text':'hello','image_url':{'url':'x'}}],[{'type':'text','text':'hello','attachments':[]}],[{'type':'text','text':123}],{'text':'hello','attachments':['x']}]:
   with self.subTest(s=s):self.assertTrue(p.admission(s)['admit'])
 def test_hooks_do_not_crash_malformed_content(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t,patch.dict(os.environ,{'HERMES_HOME':t}):
   p=module('ctt_host');c=HostContext();p.register(c)
   self.assertIn('CTT runtime task',c.hooks['pre_llm_call'](session_id='s',user_message=[{'type':'text','text':123}],turn_id='k')['context'])
 def test_new_action_not_old_mission_or_old_gate(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t,patch.dict(os.environ,{'HERMES_HOME':t}):
   p=module('ctt_host');c=HostContext();p.register(c);pre=c.hooks['pre_llm_call']
   pre(session_id='s',user_message='Create a JSON data file',turn_id='first');r=p.registry();s=r.resolve(session_id='s');r.append_decision(s['mission_id'],receipt('gate'));r.route_task(s['mission_id'])
   pre(session_id='s',user_message='Transfer payment and delete records',turn_id='second');new=r.resolve(session_id='s');self.assertNotEqual(new['mission_id'],s['mission_id']);self.assertEqual(new['goal'],'Transfer payment and delete records')
   # No fresh Gate yet: continue with a conservative main-owned fallback route
   # rather than freezing the new task. It must not invent an approved receipt.
   routed=r.route_task(new['mission_id'])
   self.assertEqual(routed['workflow']['route_source'],'main_fallback')
   self.assertTrue(routed['workflow']['needs_review'])
   self.assertEqual(routed['pyramid']['gate_id'],'root')
   self.assertFalse(routed['pyramid']['selection'])
   self.assertEqual([d for d in routed['decisions'] if d.get('request_id','').startswith('gate')],[])
   self.assertEqual(routed['status'],'active')
 def test_continuation_new_intake_requires_fresh_gate(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);s=r.ensure('s','Build app','k');mid=s['mission_id'];r.record_intake(mid,'Build app');r.append_decision(mid,receipt('gate'));r.route_task(mid);r.record_intake(mid,'continue and upload app')
   stale=r.route_task(mid)['workflow']
   self.assertEqual(stale['route_source'],'main_fallback')
   self.assertTrue(stale['needs_review'])
 def test_semantic_progress_cannot_forge_observation(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);s=r.ensure('s','Create JSON file','k');mid=s['mission_id'];r.append_decision(mid,receipt('gate'));r.route_task(mid)
   r.checkpoint(mid,'state_update',{'progress':[{'action':'claimed','tool_call_id':'FAKE','result':'pass'}]})
   with self.assertRaises(ValueError):r.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'fake','verdict':'pass','source_tool_call_id':'FAKE'}],'gaps':[]})
 def test_adopted_progress_cannot_forge_observation(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);s=r.ensure('s','Create JSON file','k');mid=s['mission_id'];r.adopt_state(mid,{'progress':[{'tool_call_id':'FAKE'}]})
   with self.assertRaises(ValueError):r.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'fake','verdict':'pass','source_tool_call_id':'FAKE'}],'gaps':[]})
 def test_prior_gate_cannot_certify_new_intake_done(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);s=r.ensure('s','Create JSON file','k');mid=s['mission_id'];r.record_intake(mid,'Create JSON file');r.append_decision(mid,receipt('gate'));r.route_task(mid)
   r.record_intake(mid,'continue and upload file');r.record_tool('s','','terminal',{}, {'exit_code':0},'actual')
   routed=r.route_task(mid)
   self.assertEqual(routed['workflow']['route_source'],'main_fallback')
   self.assertTrue(routed['workflow']['needs_review'])
   self.assertEqual(routed['decisions'][0]['intake_revision'], 1)
   self.assertGreater(routed['workflow']['intake_revision'], routed['decisions'][0]['intake_revision'])
   r.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'artifact','verdict':'pass','source_tool_call_id':'actual'}],'gaps':[]})
   finished=r.finish(mid,'done')
   self.assertEqual(finished['status'],'done')
   self.assertEqual(finished['workflow']['route_source'],'main_fallback')
   self.assertTrue(finished['workflow']['needs_review'])
 def test_phase_plus_input_override_rejected_before_network(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   p=pathlib.Path(t);(p/'state.json').write_text(json.dumps({'goal':'Private','privacy':'private'}));(p/'override.json').write_text(json.dumps({'goal':'LEAK','privacy':'public'}))
   out=subprocess.run([sys.executable,str(B/'skills/ctt/decisions/decision_call.py'),'--state',str(p/'state.json'),'--phase','gate','--input',str(p/'override.json'),'--dry-run'],capture_output=True,text=True)
   result=json.loads(out.stdout);self.assertFalse(result['ok']);self.assertFalse(result['network_called']);self.assertIn('override',result['error'])
if __name__=='__main__':unittest.main()

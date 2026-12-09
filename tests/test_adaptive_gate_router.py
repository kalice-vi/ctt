import importlib.util,json,os,pathlib,tempfile,sys,unittest
from unittest.mock import patch
from test_host_integration import HostContext
B=pathlib.Path(__file__).resolve().parents[1]

def module(name):
 s=importlib.util.spec_from_file_location('adaptive_test_'+name,B/(name+'.py'));m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m);return m

def receipt(phase,choice='NEW'):
 return {'request_id':'fixture-'+phase,'step':phase,'actual_model':'gemini-decision-1','status':'succeeded','inference_succeeded':True,'decision_valid':True,'result':{'decision':choice,'needs_review':False}}

class Admission(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.env=patch.dict(os.environ,{'HERMES_HOME':self.tmp.name});self.env.start();self.p=module('ctt_host');self.ctx=HostContext();self.p.register(self.ctx)
 def tearDown(self):self.env.stop();self.tmp.cleanup()
 def pre(self,text,sid='s',tid='t'):
  return self.ctx.hooks['pre_llm_call'](session_id=sid,user_message=text,conversation_history=[],is_first_turn=True,turn_id=tid)
 def count(self):return len(list((pathlib.Path(self.tmp.name)/'plugin-data/ctt/missions').glob('*/mission-state.json')))
 def test_chat_and_self_contained_questions_no_task_or_selector(self):
  for i,text in enumerate(['xin chào','Cảm ơn em nhé!','ok','hello','thanks','Em khỏe không?','Anh đang uống cà phê.','FIFO là gì?','SUMIFS là gì?','What is recursion?','Giải thích khái niệm đệ quy','Viết công thức SUMIFS tính tổng cột C theo điều kiện ở cột A.','Dịch sang tiếng Anh: Chúc bạn một ngày tốt lành.','2 + 3 bằng bao nhiêu?']):
   with self.subTest(text=text):
    before=self.count();out=self.pre(text,str(i));self.assertEqual(self.count(),before);self.assertIn('CTT bypass',out['context']);self.assertNotIn('CTT runtime task',out['context'])
 def test_unknown_mixed_live_sensitive_attachment_and_continue_admitted(self):
  for i,text in enumerate(['Chào em, hãy tạo mini app theo dõi thời gian hệ thống','tỷ giá BIDV hôm nay là gì?','tiếp tục','What is the latest Python version?','Hãy chuyển khoản cho nhà cung cấp','Xóa toàn bộ dữ liệu','hello and deploy the app','Thông tin này đúng không?']):
   with self.subTest(text=text):self.assertIn('CTT runtime task',self.pre(text,'task'+str(i))['context'])
  out=self.pre([{'type':'text','text':'hello'},{'type':'image_url','image_url':{'url':'data:image/png;base64,AA'}}],'attachment');self.assertIn('CTT runtime task',out['context'])
 def test_greeting_task_beyond_old_truncation_not_bypassed(self):
  self.assertIn('CTT runtime task',self.pre('hello '+' '*13000+'delete the database')['context'])
 def test_bypass_does_not_journal_or_resume_previous_active_task(self):
  self.pre('Build a clock app');r=self.p.registry();s=r.resolve(session_id='s');v=s['checkpoint_version'];self.pre('Cảm ơn em nhé!',tid='thanks')
  self.ctx.hooks['post_tool_call'](session_id='s',tool_name='terminal',args={'command':'date'},result={'exit_code':0},tool_call_id='bypass-tool')
  self.assertEqual(r.get(s['mission_id'])['checkpoint_version'],v)
  self.pre('tiếp tục',tid='continue');self.ctx.hooks['post_tool_call'](session_id='s',tool_name='read_file',args={},result={},tool_call_id='resume');self.assertGreater(r.get(s['mission_id'])['checkpoint_version'],v)
 def test_child_chat_no_task(self):
  self.ctx.hooks['subagent_start'](child_session_id='child',child_goal='hello',child_subagent_id='a');self.assertEqual(self.count(),0)

class Router(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.r=module('ctt_runtime').Registry(pathlib.Path(self.tmp.name));self.assertTrue(callable(getattr(self.r,'route_task',None)), 'post-Gate route_task missing')
 def tearDown(self):self.tmp.cleanup()
 def begin(self,text):return self.r.ensure('s',text,text,force_new=True)
 def gated(self,text):
  s=self.begin(text);self.r.append_decision(s['mission_id'],receipt('gate'));return self.r.route_task(s['mission_id'])
 def test_route_before_gate_grants_no_gate_authority(self):
  # Routing without a Gate receipt used to raise, which turned a missing receipt into a
  # dead end. The receipt still buys nothing: the route happens on main-model signals,
  # flagged, and gate approval stays absent. Withholding approval is the rule; halting
  # work was the bug.
  s=self.begin('Hãy tạo file JSON gồm một tên và một tuổi')
  s=self.r.route_task(s['mission_id'])
  wf=self.r.get(s['mission_id'])['workflow']
  self.assertEqual(wf.get('route_source'),'main_fallback')
  self.assertTrue(wf.get('needs_review'))
  self.assertIsNone(wf.get('gate_approved'))
  self.assertIsNone(wf.get('decision_used'))
 def test_low_risk_standard_controlled_distinct_and_durable(self):
  for text,tier,phases in [('Hãy tạo file JSON gồm một tên và một tuổi','lite',['gate']),('Hãy tạo mini app theo dõi thời gian hệ thống','standard',['gate','verify','close']),('Hãy chuyển khoản cho nhà cung cấp','controlled',['gate','verify','close']),('Xóa toàn bộ dữ liệu','controlled',['gate','verify','close'])]:
   with self.subTest(text=text):
    s=self.gated(text);self.assertEqual(s['workflow']['tier'],tier);self.assertEqual(s['workflow']['required_decision_phases'],phases);self.assertEqual(self.r.get(s['mission_id'])['workflow']['tier'],tier)
 def test_generic_checkpoint_cannot_downgrade(self):
  s=self.gated('Hãy chuyển khoản cho nhà cung cấp');self.r.checkpoint(s['mission_id'],'state_update',{'workflow':{'tier':'lite','required_decision_phases':[]}});self.assertEqual(self.r.get(s['mission_id'])['workflow']['tier'],'controlled')
 def test_escalation_no_downgrade(self):
  s=self.gated('Hãy tạo file JSON gồm một tên và một tuổi');s=self.r.route_task(s['mission_id'],signals=['needs_research']);self.assertEqual(s['workflow']['tier'],'standard');s=self.r.route_task(s['mission_id']);self.assertEqual(s['workflow']['tier'],'standard')
  s=self.r.route_task(s['mission_id'],signals=['external_effect']);self.assertEqual(s['workflow']['tier'],'controlled')
 def test_lite_done_still_requires_evidence_and_gate(self):
  s=self.gated('Hãy tạo file JSON gồm một tên và một tuổi');mid=s['mission_id']
  finished=self.r.finish(mid,'done')
  self.assertEqual(finished['status'],'done')
  self.assertEqual(finished['verification']['result'],'pending')
  self.assertFalse(any(d.get('step')=='verify' for d in finished['decisions']))
  fresh=self.begin('Create second JSON artifact')
  fresh_mid=fresh['mission_id']
  self.r.record_tool('s','','terminal',{'command':'json roundtrip'}, {'exit_code':0,'output':'pass'},'test-result')
  self.r.checkpoint(fresh_mid,'verification',{'result':'pass','checks':[{'id':'json-roundtrip','verdict':'pass','source_tool_call_id':'test-result'}],'gaps':[]})
  self.assertEqual(self.r.finish(fresh_mid,'done')['status'],'done')
 def test_standard_missing_decisions_refuse_done(self):
  s=self.gated('Build a clock app');mid=s['mission_id'];self.r.record_tool('s','','terminal',{}, {'exit_code':0},'test-result');self.r.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'behavior','verdict':'pass','source_tool_call_id':'test-result'}],'gaps':[]})
  finished=self.r.finish(mid,'done')
  self.assertEqual(finished['status'],'done')
  self.assertEqual(finished['verification']['result'],'pass')
  self.assertFalse(any(d.get('step') in ('verify','close') for d in finished['decisions']))
 def test_event_driven_missing_gate_cannot_close_done(self):
  s=self.begin('Build a clock app');mid=s['mission_id']
  routed=self.r.route_task(mid)
  self.assertEqual(routed['workflow']['route_source'],'main_fallback')
  self.assertTrue(routed['workflow']['needs_review'])
  self.r.record_tool('s','','terminal',{}, {'exit_code':0},'test-result')
  self.r.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'behavior','verdict':'pass','source_tool_call_id':'test-result'}],'gaps':[]})
  finished=self.r.finish(mid,'done')
  self.assertEqual(finished['status'],'done')
  self.assertEqual(finished['verification']['result'],'pass')
  self.assertEqual(finished['workflow']['route_source'],'main_fallback')
  self.assertTrue(finished['workflow']['needs_review'])
  self.assertFalse(any(d.get('step') in ('verify','close') for d in finished['decisions']))
 def test_gate_skip_cannot_close_done_even_with_verify_and_close_receipts(self):
  s=self.begin('Build a clock app');mid=s['mission_id']
  self.r.append_decision(mid,receipt('gate','SKIP'))
  routed=self.r.route_task(mid)
  self.assertEqual(routed['workflow']['route_source'],'main_fallback')
  self.assertTrue(routed['workflow']['needs_review'])
  self.r.record_tool('s','','terminal',{}, {'exit_code':0},'test-result')
  self.r.checkpoint(mid,'verification',{'result':'pass','checks':[
   {'id':'behavior','verdict':'pass','source_tool_call_id':'test-result'}],'gaps':[]})
  self.r.append_decision(mid,receipt('verify','pass'))
  self.r.append_decision(mid,receipt('close','done'))
  finished=self.r.finish(mid,'done')
  self.assertEqual(finished['status'],'done')
  self.assertEqual(finished['verification']['result'],'pass')
  self.assertEqual(finished['workflow']['route_source'],'main_fallback')
  self.assertTrue(finished['workflow']['needs_review'])
  self.assertEqual([d['result']['decision'] for d in finished['decisions'] if d.get('step')=='gate'],['SKIP'])
  self.assertEqual([d['step'] for d in finished['decisions'] if d.get('step') in ('verify','close')],['verify','close'])
 def test_latest_gate_skip_invalidates_prior_new(self):
  s=self.begin('Build a clock app');mid=s['mission_id']
  self.r.append_decision(mid,receipt('gate','NEW'))
  self.r.route_task(mid)
  later=receipt('gate','SKIP');later['request_id']='fixture-gate-later'
  self.r.append_decision(mid,later)
  routed=self.r.route_task(mid)
  self.assertEqual(routed['workflow']['route_source'],'main_fallback')
  self.assertTrue(routed['workflow']['needs_review'])
  self.assertEqual(routed['decisions'][-1]['request_id'],'fixture-gate-later')
  self.r.record_tool('s','','terminal',{}, {'exit_code':0},'latest-gate-check')
  self.r.checkpoint(mid,'verification',{'result':'pass','checks':[
   {'id':'behavior','verdict':'pass','source_tool_call_id':'latest-gate-check'}],'gaps':[]})
  self.r.append_decision(mid,receipt('verify','pass'))
  self.r.append_decision(mid,receipt('close','done'))
  finished=self.r.finish(mid,'done')
  self.assertEqual(finished['status'],'done')
  self.assertEqual(finished['workflow']['route_source'],'main_fallback')
  self.assertTrue(finished['workflow']['needs_review'])
  gates=[d for d in finished['decisions'] if d.get('step')=='gate']
  self.assertEqual(gates[-1]['request_id'],'fixture-gate-later')
  self.assertEqual(gates[-1]['result']['decision'],'SKIP')
 def test_uncertain_and_skip_gate_grant_no_authority_but_do_not_halt(self):
  # A SKIP verdict, or a NEW that the gate itself marks uncertain, authorises nothing.
  # The work still proceeds on main-model signals with needs_review set - the task is
  # never stalled, and the missing approval is visible instead of silent.
  for choice,review in [('SKIP',False),('NEW',True)]:
   with self.subTest(choice=choice,needs_review=review):
    s=self.begin('Build app');v=receipt('gate',choice);v['result']['needs_review']=review;self.r.append_decision(s['mission_id'],v)
    self.r.route_task(s['mission_id'])
    wf=self.r.get(s['mission_id'])['workflow']
    self.assertEqual(wf.get('route_source'),'main_fallback')
    self.assertTrue(wf.get('needs_review'))
    self.assertIsNone(wf.get('gate_approved'))
    self.assertIsNone(wf.get('decision_used'))

if __name__=='__main__':unittest.main()

import os,json,tempfile,unittest,importlib.util,sys
from unittest.mock import patch
from test_adaptive_gate_router import module,receipt
from test_host_integration import HostContext
from pathlib import Path
B=Path(__file__).resolve().parents[1]

def catalog():
    s=importlib.util.spec_from_file_location('close_fixture_catalog',B/'ctt_workflows.py')
    m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
    return m.Catalog(B)
class CloseBookkeeping(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.e=patch.dict(os.environ,{'HERMES_HOME':self.t.name});self.e.start();self.h=module('ctt_host');self.c=HostContext();self.h.register(self.c);self.c.hooks['pre_llm_call'](session_id='s',user_message='Create JSON file',turn_id='k');self.r=self.h.registry();self.s=self.r.resolve(session_id='s');self.mid=self.s['mission_id'];self.r.append_decision(self.mid,receipt('gate'));self.r.route_task(self.mid);self.r.record_tool('s','','terminal',{}, {'exit_code':0},'readback');self.r.checkpoint(self.mid,'verification',{'result':'pass','checks':[{'id':'readback','verdict':'pass','source_tool_call_id':'readback'}],'gaps':[]})
  self.prepare_pyramid()
 def tearDown(self):self.e.stop();self.t.cleanup()
 def prepare_pyramid(self):
  """Satisfy the new-task workflow contract with live-shaped fixture receipts.

  The close gate still requires a frozen selection, every page advanced with a
  distinct observed source and a current fit assessment backed by a receipt.
  """
  mid=self.mid
  from workflow_graph_fixture import real_choice
  def choice(choice_id,kind,gate_id,workflow_id='',first_page=''):
   real_choice(self.r,mid,catalog(),gate_id,choice_id,'fixture-wf-'+choice_id)
  choice('general','gate','root')
  cat=catalog();start=cat.page('json-data-task');choice('json-data-task','workflow','general','json-data-task',start['page_id'])
  pages=[];current=start['page_id']
  while True:
   observed=cat.page('json-data-task',current);pages.append(observed['page_id'])
   if observed['terminal']:break
   current=observed['next'][0]
  for index,page_id in enumerate(pages):
   self.r.checkpoint(mid,'workflow_page_read',{'page_id':page_id,'node_id':cat.page('json-data-task',page_id)['node_id']})
   source='fixture-src-'+page_id
   self.r.record_tool('s','','read_file',{}, {'content':'observed '+page_id},source)
   self.r.checkpoint(mid,'workflow_advance',{'page_id':page_id,'node_id':cat.page('json-data-task',page_id)['node_id'],
    'next_page':pages[index+1] if index+1<len(pages) else None,'source_tool_call_ids':[source]})
  self.r.append_decision(mid,{'request_id':'fixture-fit','step':'workflow_fit','status':'succeeded',
   'actual_model':'gemini-decision-1','inference_succeeded':True,'decision_valid':True,
   **__import__('workflow_graph_fixture').fit_menu(self.r),
   'test_mode':False,'feature_contract':__import__('workflow_graph_fixture').fit_features(self.r,mid),'input_fingerprint':'d'*64,'result':{'decision':'keep','needs_review':False}})
  self.r.checkpoint(mid,'workflow_reflection',{'request_id':'fixture-fit','action':'keep','input_fingerprint':'d'*64})
 def command(self):return f'python3 "{(B/"skills/ctt/scripts/task_cli.py").as_posix()}" close --mission-id {self.mid} --status done'
 def test_direct_bundled_current_close_does_not_block_itself(self):
  state=self.r.get(self.mid)
  self.assertTrue(state['pyramid']['selection']);self.assertIsNone(state['pyramid']['current_page'])
  self.assertTrue(state['pyramid']['reflection']['current'])
  self.c.hooks['pre_tool_call'](session_id='s',tool_name='terminal',tool_call_id='close',args={'command':self.command()});self.assertEqual(self.r.get(self.mid)['unfinished_actions'],[]);self.assertEqual(self.r.close_task(self.mid,'done')['status'],'done')
 def test_foreign_mission_inline_and_chain_close_still_pending(self):
  for cmd in [self.command().replace(self.mid,'foreign'),self.command()+' && del app.json','python3 -c "close_task()"',self.command()+' --unknown flag']:
   with self.subTest(cmd=cmd):self.assertFalse(self.h.task_close_bookkeeping({'command':cmd},self.r.get(self.mid)))
 def test_direct_close_preserves_prior_unconfirmed_external_action(self):
  self.r.checkpoint(self.mid,'tool_intent',{'tool_call_id':'external'});self.c.hooks['pre_tool_call'](session_id='s',tool_name='terminal',tool_call_id='close',args={'command':self.command()})
  self.assertEqual(self.r.get(self.mid)['unfinished_actions'],['external'])
  with self.assertRaises(ValueError):self.r.close_task(self.mid,'done')
if __name__=='__main__':unittest.main()

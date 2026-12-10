import json,os,tempfile,unittest
from test_adaptive_gate_router import module,receipt
from test_host_integration import HostContext
from unittest.mock import patch

class BypassPromotion(unittest.TestCase):
 def test_false_simple_classification_promotes_on_research_not_old_task(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t,patch.dict(os.environ,{'HERMES_HOME':t}):
   h=module('ctt_host');c=HostContext();h.register(c)
   c.hooks['pre_llm_call'](session_id='s',user_message='Build app',turn_id='old');old=h.registry().resolve(session_id='s')['mission_id']
   c.hooks['pre_llm_call'](session_id='s',user_message='What is recursion?',turn_id='new')
   c.hooks['pre_tool_call'](session_id='s',tool_name='web_search',args={'query':'recursion'},tool_call_id='research')
   cur=h.registry().resolve(session_id='s');self.assertNotEqual(cur['mission_id'],old);self.assertEqual(cur['goal'],'What is recursion?')
 def test_bypass_begin_explicitly_reactivates_observation(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t,patch.dict(os.environ,{'HERMES_HOME':t}):
   h=module('ctt_host');c=HostContext();h.register(c);c.hooks['pre_llm_call'](session_id='s',user_message='What is recursion?',turn_id='new')
   v=json.loads(c.tools['ctt_task']({'action':'begin','goal':'Research recursion','intake_key':'manual'},session_id='s'));mid=v['state']['mission_id']
   c.hooks['post_tool_call'](session_id='s',tool_name='read_file',args={},result={},tool_call_id='read');self.assertTrue(h.registry().get(mid)['progress'])

if __name__=='__main__':unittest.main()

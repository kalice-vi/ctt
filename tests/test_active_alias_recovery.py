import os,tempfile,unittest
from test_adaptive_gate_router import module
class ActiveAliasRecovery(unittest.TestCase):
 def test_completed_newer_alias_does_not_steal_active_task_observation(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);a=r.ensure('s','Build app','first',host_task_id='host');b=r.ensure('s','Internal receipt','second',host_task_id='host',force_new=True);r.close_task(b['mission_id'],'partial')
   observed=r.record_tool('s','host','read_file',{}, {'ok':True},'actual-check')
   self.assertEqual(observed['mission_id'],a['mission_id']);self.assertFalse(r.get(b['mission_id'])['progress'])
 def test_resume_rebinds_current_alias_to_active_task(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);a=r.ensure('s','Build app','first',host_task_id='host');b=r.ensure('s','Other task','second',host_task_id='host',force_new=True);r.close_task(b['mission_id'],'partial');r.ensure('s','continue','third',host_task_id='host')
   self.assertEqual(r.resolve(session_id='s',host_task_id='host')['mission_id'],a['mission_id'])
if __name__=='__main__':unittest.main()

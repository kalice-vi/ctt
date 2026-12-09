import pathlib,sys,os,tempfile,unittest
STAGE=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(STAGE))
from ctt_runtime import Registry
class Boundary(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.addCleanup(self.tmp.cleanup);self.r=Registry(pathlib.Path(self.tmp.name))
    def test_completed_host_alias_does_not_resume_for_new_turn(self):
        a=self.r.ensure('s','First','1',host_task_id='h');self.r.checkpoint(a['mission_id'],'close',{'status':'partial'})
        b=self.r.ensure('s','Second','2',host_task_id='h');self.assertNotEqual(a['mission_id'],b['mission_id'])
    def test_host_alias_never_merges_child_session(self):
        a=self.r.ensure('parent','Parent','p',host_task_id='shared');b=self.r.ensure('child','Child','c',host_task_id='shared',parent_session_id='parent')
        self.assertNotEqual(a['mission_id'],b['mission_id']);self.assertEqual(b['session_id'],'child')
    def test_force_new_same_intake_retries_are_idempotent(self):
        a=self.r.ensure('s','First','1');b=self.r.ensure('s','Second','2',force_new=True);c=self.r.ensure('s','Second','2',force_new=True)
        self.assertEqual(b['mission_id'],c['mission_id']);self.assertNotEqual(a['mission_id'],b['mission_id'])
if __name__=='__main__':unittest.main(verbosity=2)

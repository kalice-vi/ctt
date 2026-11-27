import pathlib,sys,os,tempfile,unittest,importlib.util
HERE=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(HERE));from ctt_runtime import Registry
sp=importlib.util.spec_from_file_location('freshness_helper',HERE/'skills/ctt/decisions/decision_call.py');helper=importlib.util.module_from_spec(sp);sp.loader.exec_module(helper)
class VerificationFreshness(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.addCleanup(self.tmp.cleanup);self.r=Registry(pathlib.Path(self.tmp.name));self.s=self.r.ensure('s','Build an offline app','k')
 def verified(self):
  self.r.record_tool('s','','browser_exec',{}, {'verdict':'pass','checks':{'behavior':True}},'test-run')
  return self.r.checkpoint(self.s['mission_id'],'verification',{'result':'pass','checks':[{'id':'behavior','verdict':'pass','source_tool_call_id':'test-run'}],'gaps':[]})
 def test_direct_artifact_write_invalidates_prior_verification(self):
  self.verified();self.r.record_tool('s','','patch',{'path':'app.html'}, {'success':True},'edit')
  self.assertEqual(self.r.get(self.s['mission_id'])['verification']['result'],'pending')
 def test_read_only_inspection_preserves_verification(self):
  self.verified();self.r.record_tool('s','','read_file',{'path':'app.html'}, {'content':'app'},'read')
  self.assertEqual(self.r.get(self.s['mission_id'])['verification']['result'],'pass')
 def test_nonblocking_limitation_not_expressed_as_unfinished_requirement(self):
  state=self.verified();state['verification']['gaps']=[{'id':'hidden_tab_render','blocking':False,'source':'Out of scope browser throttling'}]
  packet=helper.phase_packet('close',state)
  self.assertEqual(packet['verification']['blocking_gap_count'],0)
  self.assertIn('disclosed_limitation_count',packet['verification'])
  self.assertEqual(packet['verification']['disclosed_limitation_count'],1)
  self.assertIn('nonblocking limitations',packet['question'])
if __name__=='__main__':unittest.main()

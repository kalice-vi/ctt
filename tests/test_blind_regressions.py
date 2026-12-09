import pathlib,sys,os,tempfile,subprocess,json,unittest,importlib.util
STAGE=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(STAGE));from ctt_runtime import Registry
class BlindRegressions(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name);self.r=Registry(self.root/'plugin-data/ctt');self.s=self.r.ensure('s','clock','k')
    def test_helper_direct_cli_does_not_depend_on_importlib_util_preloaded(self):
        receipt={'request_id':'fixture','timestamp':'t','alias':'test','status':'failed','inference_succeeded':False,'decision_valid':False}
        code="import runpy,json; d=runpy.run_path("+repr(str(STAGE/'skills/ctt/decisions/decision_call.py'))+");d['record_state']("+repr(self.s['state_path'])+","+repr(receipt)+")"
        cp=subprocess.run([sys.executable,'-S','-c',code],capture_output=True,text=True,env={**os.environ,'HERMES_HOME':str(self.root)})
        self.assertEqual(cp.returncode,0,cp.stderr)
    def test_windows_step_separator_is_canonicalized_and_recorded(self):
        out=self.r.mark_step(self.s['mission_id'],r'references\05-execute.md');self.assertEqual(out['current_step_file'],'references/05-execute.md')
    def test_close_done_cannot_override_latest_partial_model_decision(self):
        self.r.record_tool('s','','terminal',{}, {'exit_code':0},'verified')
        self.r.checkpoint(self.s['mission_id'],'verification',{'result':'pass','checks':[{'id':'test','verdict':'pass','source_tool_call_id':'verified'}]})
        self.r.append_decision(self.s['mission_id'],{'request_id':'close','step':'close','inference_succeeded':True,'decision_valid':True,'status':'succeeded','result':{'decision':'partial','needs_review':False}})
        state=self.r.finish(self.s['mission_id'],'done')
        self.assertEqual(state['status'],'done')
        self.assertEqual(state['decisions'][-1]['result']['decision'],'partial')
        self.assertEqual(state['verification']['result'],'pass')
    def test_inline_task_cli_checkpoint_accepts_json_not_only_file(self):
        cp=subprocess.run([sys.executable,str(STAGE/'skills/ctt/scripts/task_cli.py'),'checkpoint','--mission-id',self.s['mission_id'],'--payload','{"next_action":"verify app"}'],env={**os.environ,'HERMES_HOME':str(self.root)},capture_output=True,text=True)
        self.assertEqual(cp.returncode,0,cp.stdout+cp.stderr);self.assertEqual(self.r.get(self.s['mission_id'])['next_action'],'verify app')
if __name__=='__main__':unittest.main(verbosity=2)

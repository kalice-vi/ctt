import importlib.util,json,os,pathlib,tempfile,unittest
from unittest.mock import patch
HERE=pathlib.Path(__file__).resolve().parents[1]
class Host:
    def __init__(self):self.hooks={}
    def register_hook(self,name,fn,**kw):self.hooks[name]=fn
    def turn_origin(self):return None  # explicit synthetic host-API fixture
    def register_skill(self,*a,**kw):pass
    def register_system_prompt_section(self,*a,**kw):pass
    def register_auxiliary_task(self,*a,**kw):pass
    def register_tool(self,*a,**kw):pass
    def get_config(self,k,default=None):return False if k=='context.skill_prefilter' else default
class BookkeepingBoundary(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.addCleanup(self.tmp.cleanup)
        self.env=patch.dict(os.environ,{'HERMES_HOME':self.tmp.name});self.env.start();self.addCleanup(self.env.stop)
        sp=importlib.util.spec_from_file_location('ctt_bookkeeping_host',HERE/'ctt_host.py');self.h=importlib.util.module_from_spec(sp);sp.loader.exec_module(self.h)
        self.ctx=Host();self.h.register(self.ctx);self.s=self.h.registry().ensure('test','Create a clock','k')
        self.command='python3 "'+(HERE/'skills/ctt/decisions/decision_call.py').as_posix()+'" --state "'+self.s['state_path']+'" --phase close'
    def intent(self,cmd,call='i'):
        self.ctx.hooks['pre_tool_call'](session_id='test',tool_name='terminal',args={'command':cmd},tool_call_id=call)
        return self.h.registry().get(self.s['mission_id'])['unfinished_actions']
    def test_exact_bundled_decision_receipt_bookkeeping_not_external_pending(self):
        self.assertEqual(self.intent(self.command),[])
    def test_chained_artifact_command_still_external_pending(self):
        self.assertEqual(self.intent(self.command+' && python3 build_app.py'),['i'])
    def test_same_basename_outside_bundle_still_external_pending(self):
        self.assertEqual(self.intent('python3 "C:/untrusted/decision_call.py" --phase close'),['i'])
    def test_embedded_python_code_still_external_pending(self):
        self.assertEqual(self.intent('python3 -c "print(1)"'),['i'])
    def test_current_helper_does_not_hide_an_earlier_unconfirmed_write(self):
        self.intent('python3 build_app.py','write');self.intent(self.command,'judge')
        self.assertEqual(self.h.registry().get(self.s['mission_id'])['unfinished_actions'],['write'])
    def test_unknown_flag_still_external_pending(self):
        self.assertEqual(self.intent(self.command+' --arbitrary-code "x"'),['i'])
class BundledVerifyRecipe(unittest.TestCase):
    def test_self_contained_browser_recipe_and_explicit_verify_round_trip(self):
        text=(HERE/'skills/ctt/references/06-verify.md').read_text(encoding='utf-8')
        for term in ['new_tab(', 'js(', 'page_info()', 'browser object', 'response["state"]', 'source_tool_call_id', '--mission-id', 'task_cli.py', '--payload']:
            self.assertIn(term,text)
if __name__=='__main__':unittest.main()

import importlib.util, json, os, pathlib, tempfile, unittest
from unittest.mock import patch

import os
tempfile.tempdir = os.environ.get("TMPDIR") or str(pathlib.Path(__file__).resolve().parents[2])
STAGE=pathlib.Path(__file__).resolve().parents[1]

class HostContext:
    def __init__(self):self.hooks={};self.tools={};self.sections={};self.skills={}
    def register_hook(self,name,callback,**kw):self.hooks[name]=callback
    def turn_origin(self):return None  # explicit synthetic host-API fixture
    def register_skill(self,name,path,**kw):self.skills[name]=path
    def register_system_prompt_section(self,name,text,**kw):self.sections[name]=text
    def register_auxiliary_task(self,*a,**kw):pass
    def register_tool(self,name,toolset,schema,handler,**kw):self.tools[name]=handler
    def get_config(self,key,default=None):return default

class HostIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.env=patch.dict(os.environ,{'HERMES_HOME':self.tmp.name});self.env.start()
        spec=importlib.util.spec_from_file_location('ctt_integration_fixture',STAGE/'__init__.py')
        self.plugin=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.plugin)
        self.ctx=HostContext();self.plugin.register(self.ctx)
    def tearDown(self):self.env.stop();self.tmp.cleanup()
    def run_hook(self,**kw):return self.ctx.hooks['pre_llm_call'](session_id='s',user_message='Build a public clock app',conversation_history=[],is_first_turn=True,turn_id='t',task_id='host-s',**kw)
    def test_new_runtime_creates_valid_task_without_agent_file_write(self):
        output=self.run_hook();paths=list((pathlib.Path(self.tmp.name)/'plugin-data/ctt/missions').glob('*/mission-state.json'))
        self.assertEqual(len(paths),1)
        state=json.loads(paths[0].read_text());self.assertTrue(state['goal']);self.assertGreaterEqual(state['checkpoint_version'],1)
        self.assertIn(state['mission_id'],output['context'])
    def test_same_turn_retries_do_not_duplicate_task(self):
        self.run_hook();self.run_hook()
        paths=list((pathlib.Path(self.tmp.name)/'plugin-data/ctt/missions').glob('*/mission-state.json'));self.assertEqual(len(paths),1)
    def test_child_goal_creates_isolated_runtime_task_before_first_turn(self):
        self.run_hook();self.ctx.hooks['subagent_start'](parent_session_id='s',child_session_id='child',child_goal='Build a stopwatch',child_subagent_id='child-a')
        paths=list((pathlib.Path(self.tmp.name)/'plugin-data/ctt/missions').glob('*/mission-state.json'));self.assertEqual(len(paths),2)
        states=[json.loads(p.read_text()) for p in paths];self.assertEqual({s['session_id'] for s in states},{'s','child'})
    def test_delegate_reader_flag_survives_a_fresh_registry_read(self):
        # The child is a separate process: only the journal reaches it. A flag held in the
        # parent's memory is invisible there, so a spawned reviewer re-ran selection and held a
        # page of its own instead of answering.
        self.run_hook()
        self.ctx.hooks['subagent_start'](parent_session_id='s',child_session_id='child',child_goal='Review this plan',child_subagent_id='child-a')
        raw=self.ctx.tools['ctt_task']({'action':'status'},session_id='child',task_id='host-child')
        state=(json.loads(raw) if isinstance(raw,str) else raw)['state']
        self.assertTrue((state.get('delegate_reader') or {}).get('reader'))
    def test_delegated_child_is_told_its_boundary_not_the_parents_page(self):
        # A reviewer spawned with delegate_task inherits this plugin. If it is handed the parent's
        # open page it answers with workflow status instead of a review - the abstention that
        # failed three pelican input reviews. It must also still get a mission of its own.
        # The wording asks for the review text and forbids only writing it into CTT state: an
        # earlier version said "do not grade anything", and round 56's reviewer abstained on
        # exactly that, leaving the parent to grade its own artifact.
        self.run_hook()
        self.ctx.hooks['subagent_start'](parent_session_id='s',child_session_id='child',child_goal='Review this plan',child_subagent_id='child-a')
        out=self.ctx.hooks['pre_llm_call'](session_id='child',user_message='Review the plan',conversation_history=[],is_first_turn=True,turn_id='t2',task_id='host-child')
        text=out['context']
        self.assertIn('independent reader',text)
        self.assertIn('ctt_workflow',text)
        self.assertIn('Return the review itself',text)
        self.assertNotIn('is open at page',text)
        self.assertNotIn('Still to read',text)
    def test_the_reader_boundary_permits_judging_and_forbids_only_recording(self):
        # Round 64's pelican reviewer abstained with "identifies this session as an independent
        # reader and disallows advancing or grading a workflow" - a paraphrase of the boundary's
        # "do not record grades in CTT state". Reading "do not record" as "may not grade" cost the
        # run its output review and, with the delegation cap, its whole goal. The boundary must
        # say what the reader is for before it says what it may not do.
        self.run_hook()
        self.ctx.hooks['subagent_start'](parent_session_id='s',child_session_id='child',child_goal='Grade these criteria',child_subagent_id='child-a')
        text=self.ctx.hooks['pre_llm_call'](session_id='child',user_message='Grade these criteria',conversation_history=[],is_first_turn=True,turn_id='t2',task_id='host-child')['context']
        self.assertIn('judging the material you were handed is expected',text)
        self.assertIn('The boundary is about writing, not about judging',text)
        self.assertIn('nothing here forbids concluding, only recording',text)
        self.assertNotIn('do not record grades in CTT state. Return the review itself as your reply text - the findings',text)
    def test_post_tool_observer_checkpoints_automatically(self):
        self.run_hook();paths=list((pathlib.Path(self.tmp.name)/'plugin-data/ctt/missions').glob('*/mission-state.json'));self.assertEqual(len(paths),1);before=json.loads(paths[0].read_text())
        self.ctx.hooks['post_tool_call'](session_id='s',task_id='host-s',tool_name='write_file',args={'path':'app.py'},result={'verified':True},tool_call_id='call-1',status='ok')
        after=json.loads(paths[0].read_text());self.assertGreater(after['checkpoint_version'],before['checkpoint_version']);self.assertTrue(after['progress'])
    def test_task_tool_is_registered_with_executable_status_action(self):
        self.run_hook();self.assertIn('ctt_task',self.ctx.tools);raw=self.ctx.tools['ctt_task']({'action':'status'},session_id='s',task_id='host-s')
        result=json.loads(raw) if isinstance(raw,str) else raw;self.assertTrue(result['ok']);self.assertTrue(result['state']['mission_id'])
    def test_unknown_private_memory_result_not_uploaded_or_rewritten(self):
        self.run_hook();raw=json.dumps({'results':[{'memory':'Private company salary details','id':'m1'}]})
        hook=self.ctx.hooks.get('transform_tool_result');self.assertIsNotNone(hook)
        result=hook(session_id='s',task_id='host-s',tool_name='mem0_search',args={'query':'salary'},result=raw)
        self.assertTrue(result is None or result==raw)

if __name__=='__main__':unittest.main(verbosity=2)

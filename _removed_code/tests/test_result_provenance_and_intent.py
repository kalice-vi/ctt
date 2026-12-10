"""Raw result verdicts and write-ahead intent survive every tool surface."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_adaptive_gate_router import module
from test_host_integration import HostContext
import test_workflow_integration as integration
from test_workflow_integration import fake_choice


class CompleteResultProvenance(unittest.TestCase):
    def test_failure_after_long_result_padding_cannot_certify_pass(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            runtime=module('ctt_runtime');reg=runtime.Registry(Path(home))
            mid=reg.ensure('s','Verify an artifact','one')['mission_id']
            raw={'exit_code':0,'output':json.dumps({'padding':'x'*1500,'verdict':'fail'})}
            reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},raw,'failed-output')
            event=json.loads(reg.journal(mid)[-1]['payload_json'])
            self.assertTrue(event['observed_failed'])
            self.assertFalse(event['observed_check'])
            with self.assertRaisesRegex(ValueError,'failed'):
                reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                    {'id':'failed','verdict':'pass','source_tool_call_id':'failed-output'}],'gaps':[]})

    def test_long_passing_verdict_is_classified_without_retaining_private_text(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            runtime=module('ctt_runtime');reg=runtime.Registry(Path(home))
            mid=reg.ensure('s','Verify an artifact','one')['mission_id']
            raw={'output':json.dumps({'padding':'x'*1500,'verdict':'pass'})}
            reg.record_tool('s','','execute_code',{'code':'print(2+2)'},raw,'passing-output')
            event=json.loads(reg.journal(mid)[-1]['payload_json'])
            self.assertTrue(event['observed_check'])
            self.assertFalse(event['observed_failed'])
            state=reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                {'id':'actual','verdict':'pass','source_tool_call_id':'passing-output'}],'gaps':[]})
            self.assertEqual(state['verification']['result'],'pass')
            self.assertNotIn('x'*1500,json.dumps(reg.journal(mid)))


class OutstandingExecutionIntent(unittest.TestCase):
    setUp=integration.WorkflowIntegration.setUp
    call=integration.WorkflowIntegration.call
    select_path=integration.WorkflowIntegration.select_path
    walk=integration.WorkflowIntegration.walk
    verify=integration.WorkflowIntegration.verify
    observe=integration.WorkflowIntegration.observe
    observe_with=integration.WorkflowIntegration.observe_with
    state_now=integration.WorkflowIntegration.state_now

    def test_outstanding_execute_code_mutation_prevents_done_close(self):
        self.select_path();self.walk();self.verify()
        with patch.object(self.host.helper(),'choose_options',fake_choice('keep','fit-pending')):
            self.call('reflect')
        for phase,decision in (('verify','pass'),('close','done')):
            self.r.append_decision(self.mid,{'request_id':'ready-'+phase,'step':phase,
                'status':'succeeded','inference_succeeded':True,'decision_valid':True,
                'actual_model':'fixture-only','result':{'decision':decision,'needs_review':False}})
        self.ctx.hooks['pre_tool_call'](session_id='s',task_id='host-s',
            tool_name='execute_code',args={'code':"from pathlib import Path;Path('artifact.txt').write_text('changed')"},
            tool_call_id='pending-code-write')
        state=self.state_now()
        self.assertIn('pending-code-write',state['unfinished_actions'])
        self.assertFalse(any(row.get('tool_call_id')=='pending-code-write' for row in state['progress']))
        self.assertEqual(state['verification']['result'], 'pass')
        finished=self.r.finish(self.mid,'done')
        self.assertEqual(finished['status'],'done')
        self.assertIn('pending-code-write',finished['unfinished_actions'])
        self.assertFalse(any(row.get('tool_call_id')=='pending-code-write' for row in finished['progress']))


class DirectMutationPromotion(unittest.TestCase):
    def test_direct_desktop_and_process_actions_promote_and_track(self):
        for tool,args in (('computer_use',{'action':'type','text':'changed'}),
                          ('process_manage',{'action':'submit','session_id':'synthetic','data':'run'})):
            with self.subTest(tool=tool), tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home, \
                    patch.dict(os.environ,{'HERMES_HOME':home}):
                host=module('ctt_host');ctx=HostContext();host.register(ctx)
                ctx.hooks['pre_llm_call'](session_id='s',user_message='Thanks!',turn_id='social')
                ctx.hooks['pre_tool_call'](session_id='s',tool_name=tool,args=args,tool_call_id='direct-action')
                state=host.registry().resolve(session_id='s')
                self.assertIsNotNone(state)
                self.assertIn('direct-action',state['unfinished_actions'])
                self.assertEqual(state['route'],'NEW')
                self.assertNotIn('tier',state['workflow'])
                ctx.hooks['post_tool_call'](session_id='s',tool_name=tool,args=args,
                    result={'ok':True},tool_call_id='direct-action')
                state=host.registry().get(state['mission_id'])
                self.assertTrue(any(row.get('tool_call_id')=='direct-action' for row in state['progress']))
                self.assertEqual(state['verification']['result'],'pending')


if __name__=='__main__':
    unittest.main()

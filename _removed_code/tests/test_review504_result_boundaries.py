"""Result envelopes, pending operations and privacy share exact boundaries."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from test_adaptive_gate_router import module


class ResultBoundaryRegression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(Path(self.tmp.name))
        self.mid=self.reg.ensure('s','Verify local artifact','one')['mission_id']

    def test_json_string_background_ack_remains_pending(self):
        self.reg.checkpoint(self.mid,'tool_intent',{'tool_call_id':'launch','tool_name':'terminal'})
        result=json.dumps({'output':'Background process started','session_id':'proc-owned','exit_code':0})
        self.reg.record_tool('s','','terminal',{'command':'tail -f artifact.txt','background':True},result,'launch')
        self.assertIn('launch',self.reg.get(self.mid)['unfinished_actions'])

    def test_process_submit_running_retains_launch_and_submit_until_exit(self):
        self.reg.checkpoint(self.mid,'tool_intent',{'tool_call_id':'launch','tool_name':'terminal'})
        self.reg.record_tool('s','','terminal',{'command':'tail -f artifact.txt','background':True},
            {'output':'Background process started','session_id':'proc-owned','exit_code':0},'launch')
        self.reg.checkpoint(self.mid,'tool_intent',{'tool_call_id':'submit','tool_name':'process_manage'})
        self.reg.record_tool('s','','process_manage',{'action':'submit','session_id':'proc-owned'},
            {'status':'running','session_id':'proc-owned'},'submit')
        state=self.reg.get(self.mid)
        self.assertIn('launch',state['unfinished_actions']);self.assertIn('submit',state['unfinished_actions'])
        self.reg.record_tool('s','','process_manage',{'action':'poll','session_id':'proc-owned'},
            {'status':'exited','exit_code':0,'session_id':'proc-owned'},'exit')
        self.assertNotIn('launch',self.reg.get(self.mid)['unfinished_actions'])
        self.assertNotIn('submit',self.reg.get(self.mid)['unfinished_actions'])

    def test_omitted_gaps_cannot_clear_preexisting_blocking_gap(self):
        self.reg.checkpoint(self.mid,'verification',{'result':'pending','gaps':[{'id':'missing','blocking':True}]})
        self.reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'check')
        with self.assertRaisesRegex(ValueError,'Blocking|gaps'):
            self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[
                {'id':'check','verdict':'pass','source_tool_call_id':'check'}]})
        self.assertNotEqual(self.reg.get(self.mid)['verification']['result'],'pass')
        # Explicit resolution is a real replacement, not omitted delta magic.
        state=self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[
                {'id':'check','verdict':'pass','source_tool_call_id':'check'}],'gaps':[]})
        self.assertEqual(state['verification']['result'],'pass')

    def test_structured_checks_failure_defeats_outer_zero_exit(self):
        result={'exit_code':0,'output':json.dumps({'checks':[{'id':'required','verdict':'fail'}]})}
        self.reg.record_tool('s','','terminal',{'command':'cat result.json'},result,'failed-check')
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertTrue(event['observed_failed']);self.assertFalse(event['observed_check'])
        with self.assertRaisesRegex(ValueError,'failed'):
            self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[
                {'id':'failed','verdict':'pass','source_tool_call_id':'failed-check'}],'gaps':[]})

    def test_result_secret_is_removed_from_earlier_args_and_projection(self):
        value='synthetic-sibling-private-value'
        self.reg.record_tool('s','','execute_code',{'code':'print('+repr(value)+')'},
            {'secret':value,'output':value},'private-observation')
        self.assertNotIn(value,json.dumps(self.reg.journal(self.mid)))
        self.assertNotIn(value,json.dumps(self.reg.get(self.mid)))


if __name__=='__main__':
    unittest.main()

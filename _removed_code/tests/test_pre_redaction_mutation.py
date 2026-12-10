"""Privacy compaction must not erase action semantics or freshness boundaries."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_adaptive_gate_router import module
from shell_fixture import native_bash


class PreRedactionMutation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime=module('ctt_runtime')
        self.root=Path(self.tmp.name)
        self.reg=self.runtime.Registry(self.root/'data')
        self.mid=self.reg.ensure('s','Create and verify an artifact','one')['mission_id']
        self.artifact=self.root/'artifact.txt'
        self.artifact.write_text('v1')
        self.reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'old-check')
        self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[{'id':'old','verdict':'pass','source_tool_call_id':'old-check'}],'gaps':[]})

    def assert_stale(self):
        self.assertEqual(self.reg.get(self.mid)['verification']['result'],'pending')
        with self.assertRaisesRegex(ValueError,'stale'):
            self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[{'id':'old','verdict':'pass','source_tool_call_id':'old-check'}],'gaps':[]})

    def test_real_long_shell_action_is_classified_before_command_truncation(self):
        command='pwd '+(' '*1400)+'; printf changed > artifact.txt'
        result=subprocess.run([native_bash(),'-c',command],cwd=self.root,capture_output=True,text=True,check=True)
        self.assertEqual(self.artifact.read_text(),'changed')
        self.reg.record_tool('s','','terminal',{'command':command},{'exit_code':result.returncode,'output':result.stdout},'long-action')
        self.assert_stale()
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertNotIn('printf changed',event['args']['command'])
        self.assertTrue(event.get('observation_may_mutate'), 'Complete-action classification must survive privacy compaction')

    def test_secret_redaction_cannot_hide_mutating_suffix(self):
        suffix='; python3 artifact_builder.py'
        self.reg.record_tool('s','','terminal',{'command':'pwd '+suffix,'password':suffix},
            {'exit_code':0},'redacted-suffix')
        self.assert_stale()

    def test_public_observation_checkpoint_cannot_assert_read_only(self):
        self.reg.checkpoint(self.mid,'tool_observed',{'tool_name':'terminal','tool_call_id':'public-action',
            'args':{'command':'pwd\npython3 artifact_builder.py'},'summary':'{"exit_code":0}',
            'observation_may_mutate':False,'observed_check':True})
        self.assert_stale()

    def test_full_pure_arithmetic_remains_read_only_after_redaction(self):
        self.reg.record_tool('s','','execute_code',{'code':'print(2+3)'},{'exit_code':0,'output':'5'},'arithmetic')
        self.assertEqual(self.reg.get(self.mid)['verification']['result'],'pass')
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertIs(event.get('observation_may_mutate'),False, 'Explicit derived read-only classification must persist')


if __name__=='__main__':
    unittest.main()

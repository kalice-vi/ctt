"""Every execution surface and shell line participates in task freshness."""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from test_adaptive_gate_router import module
from test_host_integration import HostContext
from shell_fixture import native_bash


class ExecutionSurfaceBoundaries(unittest.TestCase):
    def test_multiline_shell_mutation_invalidates_verified_artifact(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            runtime=module('ctt_runtime');reg=runtime.Registry(Path(home)/'data')
            mid=reg.ensure('s','Create and verify an artifact','one')['mission_id']
            artifact=Path(home)/'artifact.txt';artifact.write_text('v1')
            builder=Path(home)/'artifact_builder.py'
            builder.write_text("from pathlib import Path\nPath('artifact.txt').write_text('v2')\n")
            reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'old-check')
            reg.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'check','verdict':'pass','source_tool_call_id':'old-check'}],'gaps':[]})
            command='pwd\n'+shlex.quote(Path(sys.executable).as_posix())+' artifact_builder.py'
            result=subprocess.run([native_bash(),'-c',command],cwd=home,capture_output=True,text=True,check=True)
            self.assertEqual(artifact.read_text(),'v2')
            reg.record_tool('s','','terminal',{'command':command},{'exit_code':result.returncode,'output':result.stdout},'multiline-write')
            self.assertEqual(reg.get(mid)['verification']['result'],'pending')
            with self.assertRaisesRegex(ValueError,'stale'):
                reg.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'old','verdict':'pass','source_tool_call_id':'old-check'}],'gaps':[]})

    def test_carriage_return_and_multiline_commands_are_not_read_only(self):
        runtime=module('ctt_runtime')
        for command in ('pwd\npython3 builder.py','pwd\rpython3 builder.py','cat input.txt\npython3 builder.py'):
            with self.subTest(command=command):
                self.assertTrue(runtime.tool_observation_may_mutate({'tool_name':'terminal','args':{'command':command}}))

    def test_execute_code_mutation_promotes_bypass_and_tracks_real_observation(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home, patch.dict(os.environ,{'HERMES_HOME':home}):
            host=module('ctt_host');ctx=HostContext();host.register(ctx)
            ctx.hooks['pre_llm_call'](session_id='s',user_message='2 + 3 bằng bao nhiêu?',turn_id='math')
            artifact=Path(home)/'artifact.txt';code="from pathlib import Path;Path(%r).write_text('real data')" % str(artifact)
            ctx.hooks['pre_tool_call'](session_id='s',tool_name='execute_code',args={'code':code},tool_call_id='code-write')
            state=host.registry().resolve(session_id='s');self.assertIsNotNone(state)
            self.assertTrue(state['pyramid']['required']);self.assertNotIn('tier',state['workflow'])
            result=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,check=True)
            self.assertEqual(artifact.read_text(),'real data')
            ctx.hooks['post_tool_call'](session_id='s',tool_name='execute_code',args={'code':code},result={'exit_code':result.returncode,'output':result.stdout},tool_call_id='code-write')
            state=host.registry().get(state['mission_id'])
            self.assertTrue(any(p['tool_call_id']=='code-write' for p in state['progress']))
            self.assertEqual(state['verification']['result'],'pending')

    def test_execute_code_pure_arithmetic_preserves_bypass(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home, patch.dict(os.environ,{'HERMES_HOME':home}):
            host=module('ctt_host');ctx=HostContext();host.register(ctx)
            ctx.hooks['pre_llm_call'](session_id='s',user_message='2 + 3 bằng bao nhiêu?',turn_id='math')
            ctx.hooks['pre_tool_call'](session_id='s',tool_name='execute_code',args={'code':'print(2+3)'},tool_call_id='math-check')
            ctx.hooks['post_tool_call'](session_id='s',tool_name='execute_code',args={'code':'print(2+3)'},result={'exit_code':0,'output':'5'},tool_call_id='math-check')
            self.assertIsNone(host.registry().resolve(session_id='s'))


if __name__=='__main__':
    unittest.main()

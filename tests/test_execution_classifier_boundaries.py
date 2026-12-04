"""Read-only exemptions must validate the full action, not its prefix."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BUNDLE=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('classifier_boundaries_runtime',BUNDLE/'ctt_runtime.py')
runtime=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


class ExecutionClassifierBoundaries(unittest.TestCase):
    def observed(self,tool,text):
        key='command' if tool=='terminal' else 'code'
        return {'tool_name':tool,'args':{key:text},'summary':'{"exit_code": 0}'}

    def test_mutating_git_and_date_options_are_not_read_only(self):
        for command in ('git branch -D sample','git remote add probe https://example.org/repo','date -s now'):
            with self.subTest(command=command):
                self.assertTrue(runtime.tool_observation_may_mutate(self.observed('terminal',command)))

    def test_read_commands_with_output_or_execution_options_are_not_read_only(self):
        for command in ('sort -o result.txt source.txt','find . -exec python3 task.py +',
                        'grep --pre=./processor.sh value input.txt','jq --raw-output value input.txt > out.txt'):
            with self.subTest(command=command):
                self.assertTrue(runtime.tool_observation_may_mutate(self.observed('terminal',command)))

    def test_print_prefix_cannot_hide_execution(self):
        for tool,code in (('terminal','python3 -c "print(__import__(\'subprocess\').run([\'python3\',\'-c\',\'print(1)\']))"'),
                          ('execute_code','print(__import__("subprocess").run(["python3","-c","print(1)"]))')):
            with self.subTest(tool=tool):
                self.assertTrue(runtime.tool_observation_may_mutate(self.observed(tool,code)))

    def test_real_mutation_wrapped_in_print_invalidates_verified_artifact(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            reg=runtime.Registry(Path(home)/'data')
            mid=reg.ensure('s','Verify a local artifact','one')['mission_id']
            artifact=Path(home)/'artifact.txt';artifact.write_text('v1')
            reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'check')
            reg.checkpoint(mid,'verification',{'result':'pass','checks':[{'id':'check','verdict':'pass','source_tool_call_id':'check'}],'gaps':[]})
            code="print(getattr(__import__('pathlib').Path(%r), 'write' + '_text')('v2'))" % str(artifact)
            result=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,check=True)
            self.assertEqual(artifact.read_text(),'v2')
            reg.record_tool('s','','terminal',{'command':'python3 -c '+repr(code)},
                {'exit_code':result.returncode,'output':result.stdout},'print-write')
            self.assertEqual(reg.get(mid)['verification']['result'],'pending')

    def test_bounded_inspection_and_arithmetic_remain_read_only(self):
        for command in ('date -u +%F','cat artifact.txt','python3 -c "print(2+2)"'):
            with self.subTest(command=command):
                self.assertFalse(runtime.tool_observation_may_mutate(self.observed('terminal',command)))
        self.assertFalse(runtime.tool_observation_may_mutate(self.observed('execute_code','print(2+2)')))

    def test_unbound_native_gate_cannot_be_stamped_current_at_arrival(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            reg=runtime.Registry(Path(home));mid=reg.ensure('s','Create local artifact','one')['mission_id']
            reg.record_intake(mid,'Create local artifact')
            reg.append_decision(mid,{'request_id':'unbound-native-gate','step':'gate',
                'status':'succeeded','inference_succeeded':True,'decision_valid':True,
                'test_mode':False,'native_decisions':True,'actual_model':'gemini-decision-1',
                'result':{'decision':'NEW','needs_review':False}})
            stale=reg.route_task(mid)['workflow']
            self.assertEqual(stale['route_source'],'main_fallback')
            self.assertTrue(stale['needs_review'])


if __name__=='__main__':
    unittest.main()

"""Late check verdicts and file compilation are freshness boundaries."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from test_adaptive_gate_router import module


class CompleteCheckScan(unittest.TestCase):
    def test_failure_after_twelve_non_json_lines_cannot_certify_pass(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            runtime=module('ctt_runtime');reg=runtime.Registry(Path(home))
            mid=reg.ensure('s','Verify an artifact','one')['mission_id']
            output=('ordinary log\n'*12)+'{"verdict":"fail"}'
            reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},
                {'exit_code':0,'output':output},'late-failure')
            event=json.loads(reg.journal(mid)[-1]['payload_json'])
            self.assertTrue(event['observed_failed'])
            self.assertFalse(event['observed_check'])
            with self.assertRaisesRegex(ValueError,'failed'):
                reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                    {'id':'old','verdict':'pass','source_tool_call_id':'late-failure'}],'gaps':[]})

    def test_failure_not_lost_after_many_structured_result_lines(self):
        runtime=module('ctt_runtime')
        # A late pass must not hide an earlier failure when queued LIFO.
        output='\n'.join([json.dumps({'verdict':'pass'}) for _ in range(30)]+
                         [json.dumps({'verdict':'fail'})]+
                         [json.dumps({'verdict':'pass'}) for _ in range(30)])
        facts=runtime.Registry._observed_check_facts('terminal',{'exit_code':0,'output':output})
        self.assertEqual(facts,{'failed':True,'checked':False})

    def test_check_scan_budget_exhaustion_fails_closed(self):
        runtime=module('ctt_runtime')
        facts=runtime.Registry._observed_check_facts('terminal',
            {'exit_code':0,'output':'ordinary log\n'*5000+'{"verdict":"fail"}'})
        self.assertEqual(facts,{'failed':True,'checked':False})

    def test_late_passing_verdict_can_certify_without_retaining_logs(self):
        runtime=module('ctt_runtime')
        facts=runtime.Registry._observed_check_facts('execute_code',
            {'output':'ordinary log\n'*40+'{"verdict":"pass"}'})
        self.assertEqual(facts,{'failed':False,'checked':True})


class FileCompileFreshness(unittest.TestCase):
    def test_compile_options_are_not_read_only(self):
        runtime=module('ctt_runtime')
        for command in ('file -C -m rules.magic','file --compile --magic-file=rules.magic',
                        'file -bC -m rules.magic'):
            with self.subTest(command=command):
                self.assertTrue(runtime.tool_observation_may_mutate(
                    {'tool_name':'terminal','args':{'command':command}}))

    def test_actual_file_compilation_invalidates_verified_compiled_bytes(self):
        binary=shutil.which('file')
        if not binary:
            self.skipTest('file executable unavailable; static option test still runs')
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            root=Path(home);magic=root/'rules.magic';compiled=root/'rules.magic.mgc'
            magic.write_text('0 string FIRST first-artifact\n')
            first=subprocess.run([binary,'-C','-m','rules.magic'],cwd=root,capture_output=True,text=True,check=True)
            self.assertTrue(compiled.is_file(),first.stderr)
            before=compiled.read_bytes()
            runtime=module('ctt_runtime');reg=runtime.Registry(root/'data')
            mid=reg.ensure('s','Verify compiled artifact','one')['mission_id']
            reg.record_tool('s','','terminal',{'command':'sha256sum rules.magic.mgc'},
                            {'exit_code':0},'compiled-check')
            reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                {'id':'bytes','verdict':'pass','source_tool_call_id':'compiled-check'}],'gaps':[]})
            magic.write_text('0 string SECOND second-artifact\n')
            result=subprocess.run([binary,'-C','-m','rules.magic'],cwd=root,capture_output=True,text=True,check=True)
            self.assertNotEqual(compiled.read_bytes(),before)
            reg.record_tool('s','','terminal',{'command':'file -C -m rules.magic'},
                {'exit_code':result.returncode,'output':result.stdout,'stderr':result.stderr},'compile')
            self.assertEqual(reg.get(mid)['verification']['result'],'pending')
            with self.assertRaisesRegex(ValueError,'stale'):
                reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                    {'id':'old','verdict':'pass','source_tool_call_id':'compiled-check'}],'gaps':[]})


if __name__=='__main__':
    unittest.main()

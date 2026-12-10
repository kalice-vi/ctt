"""Complete observation facts and external Git helpers own freshness."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from test_adaptive_gate_router import module
from workflow_graph_fixture import real_choice

BUNDLE=Path(__file__).resolve().parents[1]


class ExternalGitFreshness(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.repo=self.root/'git-repo';self.repo.mkdir()
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(self.root/'data')
        self.mid=self.reg.ensure('s','Verify local artifact','one')['mission_id']
        self.artifact=self.root/'artifact.txt';self.artifact.write_text('ORIGINAL\n')
        self.helper=self.root/'helper.sh'
        self.helper.write_text('#!/bin/sh\nprintf "MUTATED\\n" > "$CTT_TEST_ARTIFACT"\nexit 0\n',encoding='utf-8')
        # Git executes configured helpers directly on POSIX, unlike Git for Windows.
        self.helper.chmod(0o755)
        self.env=dict(os.environ,CTT_TEST_ARTIFACT=self.artifact.as_posix())
        self.git('init','-q');self.git('config','user.name','Fixture')
        self.git('config','user.email','fixture@example.invalid')
        self.git('config','commit.gpgsign','false')
        (self.repo/'data.txt').write_text('v1\n');self.git('add','data.txt');self.git('commit','-qm','fixture')
        (self.repo/'data.txt').write_text('v2\n')
        self.reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'old-check')
        self.reg.checkpoint(self.mid,'verification',self.verification('old-check'))

    def git(self,*args):
        return subprocess.run(['git',*args],cwd=self.repo,env=self.env,capture_output=True,text=True,timeout=20,check=True)

    def verification(self,cid):
        return {'result':'pass','checks':[{'id':'artifact','verdict':'pass','source_tool_call_id':cid}],'gaps':[]}

    def assert_invalidates(self,args,cid):
        actual=self.git(*args);self.assertEqual(self.artifact.read_text(),'MUTATED\n')
        self.reg.record_tool('s','','terminal',{'command':'git '+' '.join(args)},
                             {'exit_code':actual.returncode,'output':actual.stdout},cid)
        self.assertEqual(self.reg.get(self.mid)['verification']['result'],'pending')
        with self.assertRaisesRegex(ValueError,'stale'):
            self.reg.checkpoint(self.mid,'verification',self.verification('old-check'))
        self.reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'fresh-check')
        self.assertEqual(self.reg.checkpoint(self.mid,'verification',self.verification('fresh-check'))['verification']['result'],'pass')

    def test_real_configured_external_diff_invalidates_old_check(self):
        self.git('config','diff.external',self.helper.as_posix())
        self.assert_invalidates(('diff',),'external-diff')

    def test_no_diff_flags_do_not_disable_real_fsmonitor_helper(self):
        self.git('config','core.fsmonitor',self.helper.as_posix())
        self.assert_invalidates(('diff','--no-ext-diff','--no-textconv'),'fsmonitor-diff')

    def test_git_inspection_is_conservative_without_environment_authority(self):
        for cmd in ('git diff','git status --short','git show HEAD','git log -p -1',
                    'git diff --no-ext-diff --no-textconv'):
            with self.subTest(cmd=cmd):
                self.assertTrue(self.runtime.tool_observation_may_mutate(
                    {'tool_name':'terminal','args':{'command':cmd},'summary':'{"exit_code":0}'}))


class ObservationFacts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(Path(self.tmp.name)/'data')
        self.mid=self.reg.ensure('s','Verify artifact','one')['mission_id']

    def test_public_checkpoint_cannot_forge_check_booleans(self):
        self.reg.checkpoint(self.mid,'tool_observed',{'tool_name':'terminal','tool_call_id':'x',
            'args':{'command':'cat result.json'},'summary':'{"exit_code":1,"verdict":"fail"}',
            'observed_check':True,'observed_failed':False})
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertTrue(event['observed_failed']);self.assertFalse(event['observed_check'])
        with self.assertRaisesRegex(ValueError,'failed'):
            self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[
                {'id':'check','verdict':'pass','source_tool_call_id':'x'}],'gaps':[]})

    def test_public_successful_observation_uses_derived_not_caller_false(self):
        self.reg.checkpoint(self.mid,'tool_observed',{'tool_name':'terminal','tool_call_id':'x',
            'args':{'command':'cat result.json'},'summary':'{"exit_code":0}',
            'observed_check':False,'observed_failed':True})
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertFalse(event['observed_failed']);self.assertTrue(event['observed_check'])
        state=self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[
            {'id':'check','verdict':'pass','source_tool_call_id':'x'}],'gaps':[]})
        self.assertEqual(state['verification']['result'],'pass')


class PageBookkeepingEvidence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(Path(self.tmp.name)/'data',bundle_root=BUNDLE)
        self.service=module('ctt_workflow_service').WorkflowService(BUNDLE,Path(self.tmp.name)/'data',self.reg,module('ctt_host').helper())
        self.mid=self.reg.ensure('s','Create and verify a JSON artifact','one')['mission_id']
        self.reg.record_intake(self.mid,'Create and verify a JSON artifact');state=self.reg.enable_pyramid(self.mid)
        # Explicit schema-less protocol fixture for graph tests, not native inference.
        self.reg.append_decision(self.mid,{'request_id':'fixture-gate','step':'gate','status':'succeeded',
            'actual_model':'fixture-only','inference_succeeded':True,'decision_valid':True,
            'intake_revision':state['workflow']['intake_revision'],
            'result':{'decision':'NEW','needs_review':False}})
        self.reg.route_task(self.mid)
        for i in range(4):
            state=self.reg.get(self.mid);cat=self.reg._catalog();gate=state['pyramid']['gate_id']
            menu=cat.menu(gate,state['workflow']['tier']);choice=next(c for c in menu['choices'] if c['eligible'])
            state=real_choice(self.reg,self.mid,cat,gate,choice['id'],'fixture-choice-'+str(i))
            if state['pyramid'].get('selection'):break
        self.service.page(state)

    def command(self):
        state=self.reg.get(self.mid)
        return 'python3 "%s" --state "%s" --phase gate' % (BUNDLE/'skills/ctt/decisions/decision_call.py',state['state_path'])

    def test_exact_phase_bookkeeping_is_not_page_work(self):
        cmd=self.command();self.reg.record_tool('s','','terminal',{'command':cmd},
            {'exit_code':0,'output':'synthetic helper protocol, no live inference'},'helper')
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertTrue(event.get('observed_bookkeeping'))
        self.assertFalse(event['observation_may_mutate'])
        with self.assertRaisesRegex(ValueError,'bookkeeping'):
            self.service.next(self.reg.get(self.mid),{'source_tool_call_ids':['helper']})

    def test_real_page_work_remains_usable(self):
        self.reg.record_tool('s','','terminal',{'command':'cat result.json'},{'exit_code':0},'work')
        res=self.service.next(self.reg.get(self.mid),{'source_tool_call_ids':['work']})
        self.assertEqual(res['state']['pyramid']['completed_pages'][-1]['source_tool_call_ids'],['work'])

    def test_ctt_tool_guard_survives_but_deleted_close_cli_is_not_exempt(self):
        self.reg.record_tool('s','','ctt_task',{'action':'checkpoint'},{'exit_code':0},'bookkeeping')
        with self.assertRaisesRegex(ValueError,'bookkeeping'):
            self.service.next(self.reg.get(self.mid),{'source_tool_call_ids':['bookkeeping']})
        cmd='python3 "%s" close --mission-id "%s" --status partial' % (BUNDLE/'skills/ctt/scripts/task_cli.py',self.mid)
        self.assertTrue(self.runtime.tool_observation_may_mutate(
            {'tool_name':'terminal','args':{'command':cmd},'summary':'{"exit_code":0}'},self.reg.get(self.mid),BUNDLE))
        self.reg.record_tool('s', '', 'terminal', {'command': cmd},
                            {'exit_code': 0}, 'obsolete-close-cli')
        self.assertFalse(json.loads(self.reg.journal(self.mid)[-1]['payload_json']).get('observed_bookkeeping'))


if __name__=='__main__':unittest.main()

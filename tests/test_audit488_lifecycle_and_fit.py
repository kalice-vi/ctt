"""Real operations cannot outlive certified completion unnoticed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from test_adaptive_gate_router import module
import test_workflow_service_concurrency as integration
from test_workflow_integration import fake_choice


class PendingBackgroundOperation(unittest.TestCase):
    def test_start_ack_keeps_pending_until_bound_process_exit(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            runtime=module('ctt_runtime');reg=runtime.Registry(Path(home)/'data')
            mid=reg.ensure('s','Verify local task','one')['mission_id']
            reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'check')
            reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                {'id':'check','verdict':'pass','source_tool_call_id':'check'}],'gaps':[]})
            proc=subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'],
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                reg.checkpoint(mid,'tool_intent',{'tool_name':'terminal','tool_call_id':'launch'})
                ack={'output':'Background process started','session_id':'proc-fixture',
                     'pid':proc.pid,'exit_code':0,'error':None}
                reg.record_tool('s','','terminal',{'command':'tail -f artifact.txt','background':True},ack,'launch')
                self.assertIsNone(proc.poll())
                self.assertIn('launch',reg.get(mid)['unfinished_actions'])
                # The deleted close refusal is replaced by the actual goal wait transition.
                from ctt_goal import Goal, GoalState
                goal = Goal(GoalState(goal=reg.get(mid)['goal'], work=home))
                host = module('ctt_host')
                goal.park('live subprocess', handles=host._live_handles(reg.get(mid)))
                def must_not_judge(_state):
                    self.fail('live work must park before completion can be judged')
                decision = goal.evaluate_after_turn(must_not_judge,
                    active_handles=host._live_handles(reg.get(mid)))
                self.assertEqual(decision['verdict'], 'waiting')
                self.assertFalse(decision['should_continue'])
                self.assertEqual(goal.state.turns_used, 0)
                # A foreign process completion cannot resolve this launch.
                reg.record_tool('s','','process_manage',{'action':'poll','session_id':'other'},
                                {'status':'exited','exit_code':0,'session_id':'other'},'foreign-poll')
                self.assertIn('launch',reg.get(mid)['unfinished_actions'])
                # A running acknowledgement for the right process is not exit.
                reg.record_tool('s','','process_manage',{'action':'poll','session_id':'proc-fixture'},
                                {'status':'running','session_id':'proc-fixture'},'running-poll')
                self.assertIn('launch',reg.get(mid)['unfinished_actions'])
                proc.terminate();proc.wait(timeout=5)
                reg.record_tool('s','','process_manage',{'action':'poll','session_id':'proc-fixture'},
                    {'status':'exited','exit_code':proc.returncode,'session_id':'proc-fixture'},'exit-poll')
                self.assertNotIn('launch',reg.get(mid)['unfinished_actions'])
                self.assertFalse(goal.is_waiting(active_handles=host._live_handles(reg.get(mid))))
            finally:
                if proc.poll() is None:
                    proc.kill();proc.wait(timeout=5)

    def test_start_ack_is_not_a_successful_check(self):
        runtime=module('ctt_runtime')
        facts=runtime.Registry._observed_check_facts('terminal',{'output':'Background process started',
            'session_id':'proc-fixture','exit_code':0,'pid':123})
        self.assertFalse(facts['checked'])


class SuiteMutationFreshness(unittest.TestCase):
    def test_real_unittest_mutation_invalidates_old_check_but_certifies_new_revision(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home:
            root=Path(home);artifact=root/'artifact.txt';artifact.write_text('ORIGINAL')
            (root/'test_artifact.py').write_text("import pathlib, unittest\nclass T(unittest.TestCase):\n def test_write(self): pathlib.Path('artifact.txt').write_text('CHANGED')\n")
            runtime=module('ctt_runtime');reg=runtime.Registry(root/'data')
            mid=reg.ensure('s','Verify artifact','one')['mission_id']
            reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'old-check')
            reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                {'id':'old','verdict':'pass','source_tool_call_id':'old-check'}],'gaps':[]})
            out=subprocess.run([sys.executable,'-B','-m','unittest','test_artifact'],cwd=root,
                               capture_output=True,text=True,check=True)
            self.assertEqual(artifact.read_text(),'CHANGED')
            reg.record_tool('s','','terminal',{'command':'python3 -m unittest test_artifact'},
                            {'exit_code':out.returncode,'output':out.stdout+out.stderr},'suite')
            self.assertEqual(reg.get(mid)['verification']['result'],'pending')
            with self.assertRaisesRegex(ValueError,'stale'):
                reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                    {'id':'old','verdict':'pass','source_tool_call_id':'old-check'}],'gaps':[]})
            state=reg.checkpoint(mid,'verification',{'result':'pass','checks':[
                {'id':'new','verdict':'pass','source_tool_call_id':'suite'}],'gaps':[]})
            self.assertEqual(state['verification']['result'],'pass')

    def test_unittest_and_pytest_are_not_blanket_read_only(self):
        runtime=module('ctt_runtime')
        for command in ('python3 -m unittest discover','python -m pytest tests'):
            with self.subTest(command=command):
                self.assertTrue(runtime.tool_observation_may_mutate({'tool_name':'terminal',
                    'args':{'command':command},'summary':'{"exit_code":0}'}))


class InsufficientFitClosure(unittest.TestCase):
    def setUp(self):
        self.case=integration.ServiceConcurrencyIntegration('runTest');self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def test_insufficient_fit_never_guides_or_authorizes_done(self):
        case=self.case;state=case.verified(case.walk(case.select_path()))
        with patch.object(case.helper,'choose_options',fake_choice('insufficient_evidence','fit-insufficient')):
            out=case.service.reflect(state)
        self.assertNotIn('status="done"',out['next'])
        self.assertEqual(out['action'], 'insufficient_evidence')
        stored = case.r.get(case.mid)
        reflection = stored['pyramid']['reflection']
        self.assertEqual(reflection['action'], 'insufficient_evidence')
        # `current` means the receipt matches today's source/check cycle, not that it approves.
        self.assertTrue(reflection['current'])
        self.assertNotEqual(stored['status'], 'done')
        self.assertIn('do not claim done', out['next'])
        # Candidate promotion still needs affirmative fit evidence, not a close-time veto.
        with self.assertRaisesRegex(ValueError, 'current|fit|assessment'):
            case.service.propose(stored)
        state=case.r.finish(case.mid,'partial')
        self.assertEqual(state['status'],'partial')


if __name__=='__main__':
    unittest.main()

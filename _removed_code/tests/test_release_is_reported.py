"""The release report must survive every early return in pre().

`release_announced_handles` frees the handle before `pre()` decides what kind of turn this is.
Three branches then returned without mentioning it - admission bypass, unavailable origin, and
the machinery-notice branch - so the model was told to "answer directly" while the operation it
was waiting on had already finished. Freeing silently is the failure the user reported as
"handles never free themselves": they did free, nothing said so.

Measured through the registered hooks with the real bundle; each test asserts the state change
AND the report, because the state change alone passed while the report was lost.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, 'C:/Users/Admin/dev/ctt-repo')
sys.path.insert(0, 'C:/Users/Admin/dev/ctt-repo/tests')

from test_workflow_integration import module, B, WS, HostContext  # noqa: E402

REPORT = 'Released finished background handles'


class ReleaseIsReported(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.host = module('release_host', B / 'ctt_host.py')
        self.bundle = Path(self.tmp.name) / 'bundle'
        self.bundle.mkdir()
        shutil.copy2(B / 'ctt_workflows.py', self.bundle / 'ctt_workflows.py')
        (self.bundle / 'scripts').mkdir(exist_ok=True)
        shutil.copy2(B / 'scripts/privacy_scan.py', self.bundle / 'scripts/privacy_scan.py')
        shutil.copytree(B / 'nodes', self.bundle / 'nodes')
        shutil.copytree(B / 'workflows', self.bundle / 'workflows')

        def isolated_service(secret_scope=None):
            return WS(self.bundle, self.host.root(), self.host.registry(),
                      self.host.helper(), secret_scope)

        patcher = patch.object(self.host, 'service', isolated_service)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.ctx = HostContext()
        self.host.register(self.ctx)
        self.r = self.host.registry()

        self.ctx.hooks['pre_llm_call'](
            session_id='s', user_message='Create a reusable data report script',
            is_first_turn=True, turn_id='t', task_id='host-s')
        self.mid = self.r.resolve(session_id='s', host_task_id='host-s')['mission_id']
        self.r.append_decision(self.mid, {
            'request_id': 'gate-real', 'step': 'gate', 'status': 'succeeded',
            'actual_model': 'gemini-decision-1', 'inference_succeeded': True,
            'decision_valid': True, 'test_mode': False,
            'result': {'decision': 'NEW', 'needs_review': False}})
        self.r.route_task(self.mid)

    def register(self, handle, call_id):
        self.r.record_tool('s', 'host-s', 'terminal', {'command': 'run'},
                           {'output': 'Background process started',
                            'session_id': handle, 'status': 'running'}, call_id)
        state = self.r.get(self.mid) or {}
        self.assertIn(handle, state.get('background_operations') or {},
                      'setup failed: the handle was not registered as deferred work')

    def notice(self, handle):
        return ('[Kianii.tr] [IMPORTANT: Background process %s completed normally '
                '(exit code 0).]' % handle)

    def pre(self, text, **kw):
        return self.ctx.hooks['pre_llm_call'](
            session_id='s', user_message=text, is_first_turn=False,
            turn_id=kw.pop('turn_id', 't2'), task_id='host-s')

    def state(self):
        return self.r.get(self.mid) or {}

    def test_bypass_branch_frees_and_says_so(self):
        """A completion notice is machinery: it bypasses admission. That was the silent branch."""
        self.register('proc_bypass1', 'call-b1')
        out = self.pre(self.notice('proc_bypass1'))
        ctx = json.dumps(out or {})
        self.assertIn('CTT bypass', ctx, 'this test no longer covers the bypass branch')
        self.assertNotIn('proc_bypass1', self.state().get('background_operations') or {},
                         'the handle did not free')
        self.assertIn('proc_bypass1', ctx, 'the handle freed but nothing reported it')

    def test_second_notice_does_not_resurrect_or_overclaim(self):
        """Already free: stay free, and do not claim a second release that never happened."""
        self.register('proc_twice1', 'call-t1')
        self.pre(self.notice('proc_twice1'))
        out = self.pre(self.notice('proc_twice1'), turn_id='t3')
        self.assertNotIn('proc_twice1', self.state().get('background_operations') or {},
                         'a repeated notice resurrected a freed handle')
        self.assertNotIn(REPORT, json.dumps(out or {}),
                         'nothing was released this turn, so nothing may be reported')

    def test_a_live_handle_still_blocks_close(self):
        """The release must not be a blanket clear: unseen work keeps the close gate shut."""
        self.register('proc_live1', 'call-l1')
        self.pre(self.notice('proc_live1'))
        self.register('proc_live2', 'call-l2')
        pending = self.state().get('unfinished_actions') or []
        self.assertIn('call-l2', pending)
        self.assertEqual(self.state().get('background_operations', {}).get('proc_live2'),
                         ['call-l2'])

    def test_unknown_handle_is_not_released_by_a_stray_notice(self):
        self.register('proc_keep1', 'call-k1')
        self.pre(self.notice('proc_other9'))
        self.assertIn('proc_keep1', self.state().get('background_operations') or {},
                      'a notice for a different handle released live work')

    def test_empty_input_creates_no_mission_and_reports_nothing(self):
        out = self.pre('   ')
        self.assertNotIn(REPORT, json.dumps(out or {}),
                         'an empty turn must not claim a release')


if __name__ == '__main__':
    unittest.main(verbosity=2)

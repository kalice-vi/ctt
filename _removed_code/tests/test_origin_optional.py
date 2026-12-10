"""Optional metadata must never disable the core hook contract.
Fixtures test behavior; real PluginManager integration is tested separately.
"""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from test_host_integration import HostContext

ROOT = Path(__file__).resolve().parents[1]


class OptionalOrigin(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, {'HERMES_HOME': tmp.name})
        env.start(); self.addCleanup(env.stop)
        sp = importlib.util.spec_from_file_location('optional_origin_test_host', ROOT/'ctt_host.py')
        self.host = importlib.util.module_from_spec(sp)
        sys.modules[sp.name] = self.host; sp.loader.exec_module(self.host)
        self.ctx = HostContext()
        self.ctx.turn_origin = None
        self.ctx.get_config = lambda key, default=None: False if key == 'context.skill_prefilter' else default
        self.host.register(self.ctx)

    def pre(self, text='Create a local JSON report', session='s', turn='one', **kwargs):
        out = self.ctx.hooks['pre_llm_call'](session_id=session, task_id=session,
            user_message=text, turn_id=turn, is_first_turn=True, **kwargs)
        self.assertFalse(out and out.get('action') == 'block', 'Optional API must not block intake')
        return out

    def state(self, session='s'):
        return self.host.registry().resolve(session_id=session, host_task_id=session)

    def test_absent_api_all_core_hooks_and_tools_remain_registered(self):
        out = self.pre()
        self.assertNotEqual(out.get('action'), 'block')
        self.assertIn('CTT runtime task', out['context'])
        # six hooks, not five: `pre_verify` is the stop-time continuation that keeps an
        # approved walk moving instead of waiting for a nudge, and it is a real Hermes hook
        # (agent/shell_hooks.py parses it). The count assertion lagged behind that addition.
        self.assertEqual(len(self.ctx.hooks), 6)
        self.assertIn('pre_verify', self.ctx.hooks)
        self.assertEqual(set(self.ctx.tools), {'ctt_task', 'ctt_context', 'ctt_workflow'})

    def test_missing_api_tracks_mutation_and_observed_result(self):
        self.pre()
        self.ctx.hooks['pre_tool_call'](session_id='s', task_id='s', tool_name='write_file',
            args={'path':'artifact.json', 'content':'{}'}, tool_call_id='write-one')
        self.assertIn('write-one', self.state()['unfinished_actions'])
        self.ctx.hooks['post_tool_call'](session_id='s', task_id='s', tool_name='write_file',
            args={'path':'artifact.json', 'content':'{}'}, result={'verified':True}, tool_call_id='write-one')
        self.assertNotIn('write-one', self.state()['unfinished_actions'])
        self.assertTrue(any(p.get('tool_call_id') == 'write-one' for p in self.state()['progress']))

    def test_status_exposes_unknown_provenance_not_fake_user_origin(self):
        self.pre()
        out = json.loads(self.ctx.tools['ctt_task']({'action':'status'}, session_id='s', task_id='s'))
        self.assertTrue(out['ok'])
        self.assertFalse(out['capabilities']['turn_origin']['available'])
        self.assertEqual(out['capabilities']['turn_origin']['fallback'], 'preserve_active_task_explicit_new')
        self.assertNotIn('user', out['capabilities']['turn_origin'])

    def test_unknown_source_does_not_replace_active_task_from_notice_or_new_text(self):
        self.pre(); before = self.state()
        for turn, text in enumerate(('[INTERNAL NOTIFICATION] Create a different report',
                'Child finished with an error', 'Build a new clock app')):
            out = self.pre(text, turn='later-'+str(turn))
            self.assertIn(before['mission_id'], out['context'])
            self.assertEqual(self.state()['mission_id'], before['mission_id'])
            self.assertEqual(self.state()['checkpoint_version'], before['checkpoint_version'])
        self.assertIn('force_new', out['context'])

    def test_explicit_begin_starts_separate_task_without_origin(self):
        self.pre(); before = self.state()
        out = json.loads(self.ctx.tools['ctt_task']({'action':'begin', 'goal':'Build a clock app',
            'force_new':True}, session_id='s', task_id='s'))
        self.assertTrue(out['ok'], out.get('error'))
        self.assertNotEqual(self.state()['mission_id'], before['mission_id'])

    def test_marker_or_kwargs_do_not_bypass_intake(self):
        out = self.pre('[INTERNAL NOTIFICATION] Create a JSON report',
            notification_origin='process_notification', is_machinery_turn=True)
        self.assertIn('CTT runtime task', out['context'])
        self.assertIsNotNone(self.state())

    def test_unknown_empty_turn_clears_old_social_promotion(self):
        self.assertIn('CTT bypass', self.pre('Thanks!')['context'])
        self.pre('', turn='empty')
        self.ctx.hooks['pre_tool_call'](session_id='s', task_id='s', tool_name='write_file',
            args={'path':'artifact.json', 'content':'{}'}, tool_call_id='no-phantom')
        self.assertIsNone(self.state())

    def test_social_expansion_on_old_host_preserves_existing_task(self):
        self.pre(); before = self.state()
        self.assertIn('CTT bypass', self.pre('Thanks!', turn='social')['context'])
        self.ctx.hooks['pre_tool_call'](session_id='s', task_id='s', tool_name='write_file',
            args={'path':'artifact.json', 'content':'{}'}, tool_call_id='same-task-write')
        self.assertEqual(self.state()['mission_id'], before['mission_id'])
        self.assertEqual(self.state()['goal'], before['goal'])
        self.assertIn('same-task-write', self.state()['unfinished_actions'])

    def test_missing_api_still_creates_isolated_child(self):
        self.ctx.hooks['subagent_start'](parent_session_id='parent', child_session_id='child',
            child_goal='Create a local JSON report', child_subagent_id='child-one')
        state = self.host.registry().resolve(session_id='child')
        self.assertIsNotNone(state)
        self.assertEqual(state['parent_session_id'], 'parent')

    def test_failing_accessor_degrades_to_unknown_without_suppressing_observers(self):
        def broken(): raise RuntimeError('accessor unavailable')
        self.ctx.turn_origin = broken
        self.pre()
        self.ctx.hooks['post_tool_call'](session_id='s', task_id='s', tool_name='read_file',
            args={'path':'artifact.json'}, result={'content':'{}'}, tool_call_id='still-observed')
        self.assertTrue(any(p.get('tool_call_id') == 'still-observed' for p in self.state()['progress']))


if __name__ == '__main__':
    unittest.main()

"""The goal's lifecycle must survive the process that computed it.

Found by an independent audit of the replacement goal: `_goal_for` built a fresh Goal on every
restart, so `turns_used` reset and `paused` was erased while the mission record said nothing had
happened. This drives the real host hook and the real registry - a restart is simulated the way it
actually happens, by the process losing its module-level cache.
"""
import importlib.util
import json
import os
import pathlib
import sys
import tempfile
import unittest

tempfile.tempdir = os.environ.get("TMPDIR") or str(pathlib.Path(__file__).resolve().parents[2])
REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import ctt_host  # noqa: E402


class HostContext:
    def __init__(self): self.hooks = {}; self.tools = {}; self.sections = {}; self.skills = {}
    def register_hook(self, name, callback, **kw): self.hooks[name] = callback
    def turn_origin(self): return None
    def register_skill(self, name, path, **kw): self.skills[name] = path
    def register_system_prompt_section(self, name, text, **kw): self.sections[name] = text
    def register_auxiliary_task(self, *a, **kw): pass
    def register_tool(self, name, toolset, schema, handler, **kw): self.tools[name] = handler
    def get_config(self, key, default=None): return default


class GoalLifecycleRestart(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        ctt_host._GOALS.clear()
        ctt_host._GOAL_SEEN.clear()
        self.addCleanup(ctt_host._GOALS.clear)
        spec = importlib.util.spec_from_file_location('ctt_restart_fixture', REPO / '__init__.py')
        self.plugin = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.plugin)
        self.ctx = HostContext()
        self.plugin.register(self.ctx)

    def _start_mission(self):
        out = self.ctx.hooks['pre_llm_call'](session_id='s', user_message='Build a clock app',
                                             conversation_history=[], is_first_turn=True,
                                             turn_id='t', task_id='host-s')
        self.assertIn('CTT runtime task', out['context'])
        return ctt_host.registry().resolve(session_id='s')

    def test_a_restart_resumes_the_budget_instead_of_resetting_it(self):
        state = self._start_mission()
        mid = state['mission_id']

        goal = ctt_host._goal_for(state)
        goal.state.max_turns = 2
        goal.evaluate_after_turn(lambda s: {'verdict': 'continue', 'reason': 'more to do'})
        decision = goal.evaluate_after_turn(lambda s: {'verdict': 'continue', 'reason': 'more to do'})
        self.assertEqual(decision['status'], 'paused')
        ctt_host._note_goal_state(ctt_host.registry().get(mid), decision)

        stored = ctt_host.registry().get(mid)
        self.assertEqual(stored['goal_lifecycle']['status'], 'paused')
        self.assertEqual(stored['goal_lifecycle']['turns_used'], 2)

        # A restart: the process loses its cache and rebuilds from what was written down.
        ctt_host._GOALS.clear()
        rebuilt = ctt_host._goal_for(ctt_host.registry().get(mid))
        self.assertEqual(rebuilt.state.status, 'paused',
                         'a restarted process must not un-pause a goal that had stopped')
        self.assertEqual(rebuilt.state.turns_used, 2)
        self.assertIn('budget', rebuilt.state.paused_reason)
        again = rebuilt.evaluate_after_turn(lambda s: {'verdict': 'continue'})
        self.assertEqual(again['status'], 'paused')
        self.assertEqual(rebuilt.state.turns_used, 2)

    def test_a_continuing_turn_still_persists_the_budget(self):
        """The snapshot used to be written only when the goal stopped, so a run that kept going
        never persisted the turns it spent - and a restart handed it the whole budget back."""
        state = self._start_mission()
        mid = state['mission_id']
        out = self.ctx.hooks['pre_verify'](session_id='s', task_id='host-s')
        self.assertEqual((out or {}).get('action'), 'continue')
        stored = ctt_host.registry().get(mid)
        self.assertEqual(stored['goal_lifecycle']['turns_used'], 1)
        self.assertEqual(stored['goal_lifecycle']['status'], 'active')

        # and the spend survives the process that made it
        ctt_host._GOALS.clear()
        rebuilt = ctt_host._goal_for(ctt_host.registry().get(mid))
        self.assertEqual(rebuilt.state.turns_used, 1)

    def test_a_goal_that_never_ran_restores_nothing_and_starts_clean(self):
        state = self._start_mission()
        self.assertNotIn('goal_lifecycle', state)
        goal = ctt_host._goal_for(state)
        self.assertEqual(goal.state.status, 'active')
        self.assertEqual(goal.state.turns_used, 0)

    def test_the_snapshot_is_written_only_when_the_lifecycle_moves(self):
        state = self._start_mission()
        mid = state['mission_id']
        goal = ctt_host._goal_for(state)
        decision = goal.evaluate_after_turn(lambda s: {'verdict': 'continue', 'reason': 'go'})
        ctt_host._note_goal_state(ctt_host.registry().get(mid), decision)
        first = len(ctt_host.registry().journal(mid))
        # The same decision again: the lifecycle did not move, so no second record is written.
        ctt_host._note_goal_state(ctt_host.registry().get(mid), decision)
        self.assertEqual(len(ctt_host.registry().journal(mid)), first)
        # A turn spent does move it.
        ctt_host._note_goal_state(ctt_host.registry().get(mid),
                                  goal.evaluate_after_turn(lambda s: {'verdict': 'continue'}))
        self.assertGreater(len(ctt_host.registry().journal(mid)), first)


if __name__ == '__main__':
    unittest.main()

"""Lost intents remain history; only live handles park the continuation goal.

The close-refusal helper was deleted. The surviving production readers are
_live_origins (actual origin ids) and _live_handles (the count used by pre_verify).
The goal's real wait transition replaces a refusal, without rewriting old intents.
"""
import os
from pathlib import Path
import tempfile
import unittest
from test_adaptive_gate_router import module
from ctt_goal import Goal, GoalState


class UnresolvedActions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime = module('ctt_runtime')
        self.host = module('ctt_host')
        self.reg = self.runtime.Registry(Path(self.tmp.name))
        self.mid = self.reg.ensure('s', 'Verify artifact', 'one')['mission_id']

    def test_orphans_are_not_live_origins(self):
        state = {'unfinished_actions': ['orphan-a', 'orphan-b'],
                 'background_operations': {}}
        self.assertEqual(self.runtime._live_origins(state), set())
        self.assertEqual(self.host._live_handles(state), 0)

    def test_live_handle_stays_live_without_crediting_an_orphan(self):
        state = {'unfinished_actions': ['orphan', 'live'],
                 'background_operations': {'proc-1': ['live']}}
        self.assertEqual(self.runtime._live_origins(state), {'live'})
        self.assertEqual(self.host._live_handles(state), 1)

    def test_multiple_origins_of_one_handle_count_as_one_barrier(self):
        state = {'unfinished_actions': ['a', 'b', 'c'],
                 'background_operations': {'proc-1': ['a', 'c']}}
        self.assertEqual(self.runtime._live_origins(state), {'a', 'c'})
        self.assertEqual(self.host._live_handles(state), 1)

    def test_missing_or_empty_lists_are_not_live_work(self):
        for state in ({}, {'unfinished_actions': []}):
            self.assertEqual(self.runtime._live_origins(state), set())
            self.assertEqual(self.host._live_handles(state), 0)

    def test_orphan_remains_history_without_parking_goal_or_certifying_checks(self):
        self.reg.checkpoint(self.mid, 'tool_intent',
                            {'tool_call_id': 'call-lost', 'tool_name': 'terminal'})
        state = self.reg.get(self.mid)
        self.assertIn('call-lost', state['unfinished_actions'])
        self.assertEqual(state['verification']['result'], 'pending')
        self.assertEqual(self.host._live_handles(state), 0)
        goal = Goal(GoalState(goal=state['goal'], work=self.tmp.name))
        # Set then reconcile a previous barrier, exactly as a returned job is reconciled.
        goal.park('previous live handle', handles=1)
        self.assertFalse(goal.is_waiting(active_handles=self.host._live_handles(state)))
        self.assertEqual(goal.state.turns_used, 0)
        self.assertIn('call-lost', self.reg.get(self.mid)['unfinished_actions'])

    def test_observed_live_handle_parks_then_bound_exit_releases_goal(self):
        self.reg.checkpoint(self.mid, 'tool_intent',
                            {'tool_call_id': 'launch', 'tool_name': 'terminal'})
        self.reg.record_tool('s', '', 'terminal',
                             {'command': 'tail -f x', 'background': True},
                             {'output': 'Background process started',
                              'session_id': 'proc-live', 'exit_code': 0, 'pid': 1}, 'launch')
        state = self.reg.get(self.mid)
        self.assertEqual(self.runtime._live_origins(state), {'launch'})
        goal = Goal(GoalState(goal=state['goal'], work=self.tmp.name))
        goal.park('waiting on launch', handles=self.host._live_handles(state))
        def must_not_judge(_state):
            self.fail('a live barrier must park before calling any judge')
        decision = goal.evaluate_after_turn(must_not_judge,
                                            active_handles=self.host._live_handles(state))
        self.assertEqual(decision['verdict'], 'waiting')
        self.assertFalse(decision['should_continue'])
        self.assertEqual(goal.state.turns_used, 0)
        self.reg.record_tool('s', '', 'process_manage',
                            {'action': 'poll', 'session_id': 'proc-live'},
                            {'status': 'exited', 'session_id': 'proc-live', 'exit_code': 0},
                            'exit-launch')
        finished = self.reg.get(self.mid)
        self.assertNotIn('launch', finished['unfinished_actions'])
        self.assertEqual(self.runtime._live_origins(finished), set())
        self.assertFalse(goal.is_waiting(active_handles=self.host._live_handles(finished)))


if __name__ == '__main__':
    unittest.main()

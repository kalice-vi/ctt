"""An arming failure must leave a mark, even when recording it also fails.

A live round ran 566 missions with zero `goal_armed` events and nothing on disk explaining it. The
docstring said the failure is "not swallowed", but `_trace` is a closure inside `register()`, so a
module-level `_arm_goal` could not call it: when the goal module raised AND the failure checkpoint
raised, both were swallowed and the only trace of the goal was its absence.

These tests make the absence loud.
"""
import importlib.util
import os
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def _host_module():
    spec = importlib.util.spec_from_file_location('arm_probe_host', REPO / 'ctt_host.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules['arm_probe_host'] = mod
    spec.loader.exec_module(mod)
    return mod


class ArmGoalTrace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.host = _host_module()
        self.log = self.root / 'self_start.log'

    def _lines(self):
        log = self.host.root() / 'self_start.log'
        return log.read_text(encoding='utf-8').splitlines() if log.is_file() else []

    def test_a_successful_arm_is_recorded_in_the_event_log_and_in_the_state(self):
        """Arming is mission state, so it has to be readable from the state - not only from the
        journal, which is where a round's worth of `internal_goal: null` came from."""
        from ctt_runtime import Registry
        self.r = Registry(pathlib.Path(self.tmp.name))
        with patch.object(self.host, 'registry', lambda: self.r):
            state = self.r.ensure('s', 'draw a pelican', 'k')
            out = self.host._arm_goal(state)
        self.assertTrue(self._lines(), 'arming left no trace at all')
        self.assertIn('goal_armed', '\n'.join(self._lines()))
        self.assertIn('tier1', '\n'.join(self._lines()))
        goal = (out.get('plan') or {}).get('internal_goal') or {}
        self.assertTrue(goal.get('armed'), 'the mission state did not record the armed goal')
        self.assertIn('tier1', goal.get('gates') or [])
        kinds = [e['kind'] for e in self.r.journal(state['mission_id'])]
        self.assertIn('goal_armed', kinds)

    def test_a_failure_to_arm_is_written_even_when_recording_it_fails(self):
        """The double failure is the state that produced 566 silent missions."""
        class Broken:
            def checkpoint(self, *a, **kw):
                raise RuntimeError('registry refuses every write')
        state = {'mission_id': 'm-dead', 'goal': 'draw a pelican'}
        with patch.object(self.host, 'load_hot') as load, \
                patch.object(self.host, 'registry', lambda: Broken()):
            load.return_value.arm.side_effect = ImportError('ctt_goal is not shipped')
            returned = self.host._arm_goal(state)
        self.assertIs(returned, state, 'the mission must survive a goal that cannot arm')
        text = '\n'.join(self._lines())
        self.assertIn('goal_arm FAILED', text, 'the arming failure was swallowed again')
        self.assertIn('ctt_goal is not shipped', text)
        self.assertIn('goal_arm failure NOT recorded', text,
                      'the second failure - the one that hides the first - must be named')

    def test_a_failure_that_can_be_recorded_lands_on_the_mission(self):
        from ctt_runtime import Registry
        self.r = Registry(pathlib.Path(self.tmp.name))
        with patch.object(self.host, 'load_hot') as load, \
                patch.object(self.host, 'registry', lambda: self.r):
            state = self.r.ensure('s', 'draw a pelican', 'k')
            load.return_value.arm.side_effect = ValueError('declaration unreadable')
            out = self.host._arm_goal(state)
        goal = (out.get('plan') or {}).get('internal_goal') or {}
        self.assertFalse(goal.get('armed'))
        self.assertIn('declaration unreadable', str(goal.get('error')))
        self.assertTrue(any('goal_arm FAILED' in line for line in self._lines()))
        self.assertIn('goal_arm_failed', [e['kind'] for e in self.r.journal(state['mission_id'])])


if __name__ == '__main__':
    unittest.main()
"""An intent whose observation was lost must not keep a mission open for good.

A tool intent records its call id in `unfinished_actions`; the matching observation clears
it, and a deferred call additionally registers its handle in `background_operations`. That
pairing is reliable inside one live turn, but a restart, a compaction boundary or a stop
between intent and observation leaves the id behind with nothing able to resolve it.

`background_operations` is therefore the only authority on what is still running. These
tests pin the decision the close gate now makes: refuse for a live handle, ignore an
orphan - without rewriting persisted state, which would have needed a wider
`state_update` field whitelist.
"""
import os
from pathlib import Path
import tempfile
import unittest
from test_adaptive_gate_router import module


class UnresolvedActions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime = module('ctt_runtime')
        self.reg = self.runtime.Registry(Path(self.tmp.name))
        self.mid = self.reg.ensure('s', 'Verify artifact', 'one')['mission_id']

    def test_orphans_are_not_unresolved(self):
        state = {'unfinished_actions': ['orphan-a', 'orphan-b'],
                 'background_operations': {}}
        self.assertEqual(self.runtime._unresolved_actions(state), [])

    def test_live_handle_stays_unresolved(self):
        state = {'unfinished_actions': ['orphan', 'live'],
                 'background_operations': {'proc-1': ['live']}}
        self.assertEqual(self.runtime._unresolved_actions(state), ['live'])

    def test_multiple_origins_of_one_handle(self):
        state = {'unfinished_actions': ['a', 'b', 'c'],
                 'background_operations': {'proc-1': ['a', 'c']}}
        self.assertEqual(sorted(self.runtime._unresolved_actions(state)), ['a', 'c'])

    def test_missing_or_empty_lists(self):
        self.assertEqual(self.runtime._unresolved_actions({}), [])
        self.assertEqual(
            self.runtime._unresolved_actions({'unfinished_actions': []}), [])

    def test_orphan_no_longer_blocks_done(self):
        # Reach a real closing attempt with an intent nothing can resolve. Verification
        # is still pending, so close refuses - but it must refuse for verification, not
        # for an action the runtime itself lost track of.
        self.reg.checkpoint(self.mid, 'tool_intent',
                            {'tool_call_id': 'call-lost', 'tool_name': 'terminal'})
        self.assertIn('call-lost', self.reg.get(self.mid)['unfinished_actions'])
        with self.assertRaises(ValueError) as caught:
            self.reg.close_task(self.mid, 'done')
        message = str(caught.exception)
        self.assertIn('verification', message)
        self.assertNotIn('unfinished external actions', message)

    def test_live_handle_is_still_reported_by_the_gate(self):
        self.reg.checkpoint(self.mid, 'tool_intent',
                            {'tool_call_id': 'launch', 'tool_name': 'terminal'})
        self.reg.record_tool('s', '', 'terminal',
                             {'command': 'tail -f x', 'background': True},
                             {'output': 'Background process started',
                              'session_id': 'proc-live', 'exit_code': 0, 'pid': 1},
                             'launch')
        self.assertEqual(
            self.runtime._unresolved_actions(self.reg.get(self.mid)), ['launch'])


if __name__ == '__main__':
    unittest.main()

"""Date exemptions are bounded live queries, not arbitrary local-file reads."""
import os
import tempfile
import unittest
from unittest.mock import patch
from test_adaptive_gate_router import module
from test_host_integration import HostContext


class BoundedDateQueries(unittest.TestCase):
    def test_file_inputs_and_reference_artifacts_require_promotion(self):
        policy = module('ctt_policy')
        for command in ('date --file=dates.txt', 'date -f dates.txt',
                        'date --reference=artifact.txt', 'date -r artifact.txt'):
            with self.subTest(command=command):
                self.assertTrue(policy.terminal_promotes({'command':command}))

    def test_unknown_date_options_are_not_read_only_exemptions(self):
        policy = module('ctt_policy')
        for command in ('date --unknown-option', 'date -d "file contents"',
                        'date --set=now', 'date -s now'):
            with self.subTest(command=command):
                self.assertTrue(policy.terminal_promotes({'command':command}))

    def test_supported_bounded_live_date_queries_remain_exempt(self):
        policy = module('ctt_policy')
        for command in ('date', 'date -u', 'date --utc', 'date +%F',
                        'date -u +%FT%T', 'date -R'):
            with self.subTest(command=command):
                self.assertFalse(policy.terminal_promotes({'command':command}))

    def test_host_promotes_date_file_read_and_records_its_observation(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as home, \
                patch.dict(os.environ,{'HERMES_HOME':home}):
            host=module('ctt_host');ctx=HostContext();host.register(ctx)
            ctx.hooks['pre_llm_call'](session_id='query',user_message='Thanks!',turn_id='social')
            ctx.hooks['pre_tool_call'](session_id='query',tool_name='terminal',
                args={'command':'date --file=dates.txt'},tool_call_id='file-date')
            state=host.registry().resolve(session_id='query')
            self.assertIsNotNone(state)
            self.assertEqual(state['route'],'NEW')
            self.assertNotIn('tier',state['workflow'])
            ctx.hooks['post_tool_call'](session_id='query',tool_name='terminal',
                args={'command':'date --file=dates.txt'},result={'exit_code':0},tool_call_id='file-date')
            state=host.registry().get(state['mission_id'])
            self.assertTrue(any(p.get('tool_call_id')=='file-date' for p in state['progress']))
            self.assertEqual(state['verification']['result'],'pending')


if __name__=='__main__':
    unittest.main()

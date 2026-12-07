"""Opaque host observation IDs must retain provenance without leaking secrets."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from ctt_runtime import MAX_SCRUB_DEPTH, Registry, redact


class ToolIdRedaction(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR') or None)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.registry = Registry(self.root)
        self.mid = self.registry.ensure('session', 'Verify an artifact', 'id-intake')['mission_id']

    def test_numeric_suffix_host_id_is_preserved_through_record_and_verify(self):
        call_id = 'chatcmpl-tool-9663651009503306'
        self.registry.record_tool('session', '', 'terminal', {'command': 'python -m unittest'},
                                  {'exit_code': 0, 'output': 'Ran 1 test\nOK'}, call_id)
        events = [row for row in self.registry.journal(self.mid) if row['kind'] == 'tool_observed']
        self.assertEqual(json.loads(events[-1]['payload_json'])['tool_call_id'], call_id)
        self.assertEqual(events[-1]['event_key'], 'tool:' + call_id)
        check = {'id': 'real-test', 'verdict': 'pass', 'source_tool_call_id': call_id}
        verified = self.registry.checkpoint(self.mid, 'verification',
                                            {'result': 'pass', 'checks': [check], 'gaps': []})
        self.assertEqual(verified['verification']['result'], 'pass')
        self.assertEqual(verified['verification']['checks'][0]['source_tool_call_id'], call_id)

    def test_known_secret_collision_still_redacts_opaque_id(self):
        call_id = 'chatcmpl-tool-9663651009503306'
        value = redact({'tool_call_id': call_id, 'password': call_id,
                        'source_tool_call_ids': [call_id]})
        self.assertNotIn(call_id, json.dumps(value))
        self.assertEqual(value['tool_call_id'], '[REDACTED]')
        self.assertEqual(value['source_tool_call_ids'], ['[REDACTED]'])

    def test_noncanonical_number_and_plain_text_still_redacted(self):
        raw = redact({'tool_call_id': '4531234567890123',
                      'source_tool_call_id': 'user-prefix-4531234567890123',
                      'note': '4531234567890123'})
        self.assertNotIn('4531234567890123', json.dumps(raw))

    def test_only_exact_typed_fields_get_canonical_id_exemption(self):
        call_id = 'chatcmpl-tool-9663651009503306'
        value = redact({'tool_call_id': call_id,
                        'source_tool_call_id': call_id,
                        'source_tool_call_ids': [call_id, 'call_1234567890123456'],
                        'note': 'payment 9663651009503306',
                        'tool_call_id_extra': call_id})
        self.assertEqual(value['tool_call_id'], call_id)
        self.assertEqual(value['source_tool_call_id'], call_id)
        self.assertEqual(value['source_tool_call_ids'], [call_id, 'call_1234567890123456'])
        self.assertNotIn('9663651009503306', value['note'])
        self.assertNotEqual(value['tool_call_id_extra'], call_id)

    def test_secret_pattern_even_in_id_field_remains_redacted(self):
        secret = 'sk-' + 'a' * 18
        raw = redact({'tool_call_id': 'chatcmpl-tool-' + secret})
        self.assertNotIn(secret, json.dumps(raw))

    def test_source_list_at_depth_limit_truncates_without_exception(self):
        # The property is that a pathologically deep container is cut cleanly rather than
        # raising, not that the cut lands at any particular layer. The ceiling moved from
        # eight to MAX_SCRUB_DEPTH because a legitimate plan checkpoint nests deeper than
        # eight and was being emptied; a test pinned to eight would have held the bug in place.
        value = {'source_tool_call_ids': ['chatcmpl-tool-9663651009503306']}
        for _ in range(MAX_SCRUB_DEPTH + 4):
            value = {'layer': value}
        output = redact(value)
        self.assertIsInstance(output, dict)
        self.assertNotIn('9663651009503306', json.dumps(output))

    def test_source_list_inside_a_plan_checkpoint_is_not_truncated(self):
        # Where a real advance actually puts it: shallow enough that the id survives, so the
        # walk can match it against observations instead of rejecting a marker string.
        call_id = 'chatcmpl-tool-9663651009503306'
        value = {'args': {'calls': [{'arguments': {
            'action': 'checkpoint', 'event_key': 'plan-frame',
            'source_tool_call_ids': [call_id],
            'payload': {'plan': {'criteria': [{'id': 'c1', 'statement': 'holds'}]}},
        }}]}}
        out = redact(value)['args']['calls'][0]['arguments']
        self.assertEqual(out['source_tool_call_ids'], [call_id])
        self.assertEqual(out['payload']['plan']['criteria'][0]['statement'], 'holds')

    def test_nested_typed_id_retains_authoritative_provenance(self):
        call_id = 'chatcmpl-tool-9663651009503306'
        value = redact({'observations': [{'tool_call_id': call_id}],
                        'verification': {'checks': [{'source_tool_call_id': call_id}]},
                        'invalidated_by_tool_call_id': call_id})
        self.assertEqual(value['observations'][0]['tool_call_id'], call_id)
        self.assertEqual(value['verification']['checks'][0]['source_tool_call_id'], call_id)
        self.assertEqual(value['invalidated_by_tool_call_id'], call_id)


if __name__ == '__main__':
    unittest.main()

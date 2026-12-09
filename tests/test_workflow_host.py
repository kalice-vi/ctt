"""Host workflow tool boundary: no named skill/helper needed by tasks."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from test_host_integration import HostContext

B = Path(__file__).resolve().parents[1]
def host_module():
    spec = importlib.util.spec_from_file_location('pyramid_host_test', B / 'ctt_host.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

class WorkflowHost(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.host = host_module()
        self.ctx = HostContext()
        self.host.register(self.ctx)

    def test_workflow_tool_registered_with_small_fixed_surface(self):
        self.assertIn('ctt_workflow', self.ctx.tools, 'Missing workflow gate tool')
        self.assertEqual(len(self.ctx.tools), 3)
        self.assertEqual(len(self.ctx.hooks), 6)
        self.assertTrue(all(k in self.ctx.tools for k in ('ctt_task', 'ctt_context')))

    def test_task_decision_action_is_registered_for_real_phases(self):
        self.assertEqual(len(self.ctx.tools), 3)
        self.assertEqual(set(self.ctx.hooks), {'pre_llm_call', 'subagent_start',
            'pre_tool_call', 'post_tool_call', 'transform_tool_result', 'pre_verify'})

    def test_workflow_status_needs_pyramid_and_rejects_legacy(self):
        legacy = self.host.registry().ensure('legacy-host', 'Create JSON', 'legacy-host-key',
                                             force_new=True)['mission_id']
        out = json.loads(self.ctx.tools['ctt_workflow'](
            {'action': 'status', 'mission_id': legacy}, session_id='legacy-host'))
        self.assertTrue(out['ok'])
        self.assertFalse(out['pyramid'].get('required'))
        menu = json.loads(self.ctx.tools['ctt_workflow'](
            {'action': 'menu', 'mission_id': legacy}, session_id='legacy-host'))
        self.assertFalse(menu['ok'])
        self.assertIn('Legacy', menu['error'])

    def test_secret_scope_is_taken_from_the_tool_agent(self):
        self.ctx.hooks['pre_llm_call'](session_id='scope',
            user_message='Create a reusable data report script',
            is_first_turn=True, turn_id='scope-one')
        self.host.registry().append_decision(
            self.host.registry().resolve(session_id='scope')['mission_id'],
            {'request_id': 'gate-scope', 'step': 'gate', 'status': 'succeeded',
             'actual_model': 'gemini-decision-1', 'inference_succeeded': True,
             'decision_valid': True, 'test_mode': False,
             'result': {'decision': 'NEW', 'needs_review': False}})
        self.host.registry().route_task(
            self.host.registry().resolve(session_id='scope')['mission_id'])
        observed = {}
        def fake(**kwargs):
            observed.update(kwargs)
            raise ValueError('scope-observed')
        with patch.object(self.host.helper(), 'choose_options', fake):
            out = json.loads(self.ctx.tools['ctt_workflow'](
                {'action': 'select'}, session_id='scope',
                agent=type('Agent', (), {'secret_scope': {'marker': 'scope'}})()))
        self.assertFalse(out['ok'])
        self.assertEqual(observed['secret_scope'], {'marker': 'scope'})
        self.assertEqual(observed['phase'], 'workflow_gate')

    def test_new_admitted_task_requires_workflow_but_social_still_bypasses(self):
        self.ctx.hooks['pre_llm_call'](session_id='new', user_message='Create a JSON file', is_first_turn=True, turn_id='new-one')
        state = self.host.registry().resolve(session_id='new')
        self.assertTrue(state.get('pyramid', {}).get('required'), 'New admitted host work did not enable pyramid')
        out = self.ctx.hooks['pre_llm_call'](session_id='chat', user_message='thanks', is_first_turn=True, turn_id='thanks')
        self.assertIn('CTT bypass', out['context'])
        self.assertIsNone(self.host.registry().resolve(session_id='chat'))

    def test_bypass_promotion_enables_the_pyramid(self):
        self.ctx.hooks['pre_llm_call'](session_id='promotion', user_message='thanks', is_first_turn=True, turn_id='thanks')
        self.ctx.hooks['pre_tool_call'](session_id='promotion', tool_name='write_file', args={'path':'new.txt','content':'synthetic'}, tool_call_id='promote-write')
        state = self.host.registry().resolve(session_id='promotion')
        self.assertTrue(state.get('pyramid', {}).get('required'))

    def test_workflow_tool_rejects_cross_session_scope(self):
        self.assertIn('ctt_workflow', self.ctx.tools, 'Missing workflow gate tool')
        s = self.host.registry().ensure('owner', 'Create JSON', 'key')
        self.host.registry().enable_pyramid(s['mission_id'])
        fn = self.ctx.tools['ctt_workflow']
        # HostContext tools store handler directly; normalize if needed in integration.
        if isinstance(fn, dict):
            fn = fn.get('handler') or fn.get('fn')
        import json
        out = json.loads(fn({'action': 'status', 'mission_id': s['mission_id']}, session_id='other'))
        self.assertFalse(out['ok'])
        self.assertIn('another session', out['error'])

if __name__ == '__main__':
    unittest.main()


class TheGateIsOpenedByTheModel(WorkflowHost):
    """What the model is told when a deliverable brief starts with no workflow chosen.

    The arm measurements of 2026-12-09 are the reason this is a test and not a hope: an arm
    created its mission, armed the goal, wrote the SVG and never chose a workflow, because the
    only text that reaches it is the note attached to a tool result. This pins that note to the
    moment the artifact is written.
    """

    def test_a_written_file_carries_the_pointer_to_open_the_gate(self):
        self.ctx.hooks['pre_llm_call'](session_id='pointer', user_message='Draw a village as an SVG',
                                       conversation_history=[], is_first_turn=True, turn_id='pointer-1',
                                       task_id='host-pointer')
        out = self.ctx.hooks['transform_tool_result'](
            session_id='pointer', task_id='host-pointer', tool_name='write_file',
            args={'path': 'village.svg'},
            result=json.dumps({'path': 'village.svg', 'bytes_written': 1200, 'verified': True}),
            tool_call_id='call-village-1')
        text = out if isinstance(out, str) else json.dumps(out)
        self.assertIn('No workflow is selected yet', text,
                      'the run is told to open the gate exactly where it decides to write instead')
        self.assertIn('ctt_workflow(action="menu")', text)

    def test_the_pointer_does_not_appear_before_a_mission_exists(self):
        out = self.ctx.hooks['transform_tool_result'](
            session_id='stranger', task_id='host-stranger', tool_name='write_file',
            args={'path': 'x.txt'}, result='ok', tool_call_id='call-x-1')
        text = out if isinstance(out, str) else json.dumps(out)
        self.assertNotIn('No workflow is selected yet', text)

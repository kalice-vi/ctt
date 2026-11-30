"""Regression tests for artifact admission and bypass terminal promotion.

Synthetic receipts only; hooks are exercised without executing any shell code.
"""
import os
import tempfile
import unittest
from unittest.mock import patch

from test_adaptive_gate_router import module, receipt
from test_host_integration import HostContext


class ArtifactAdmission(unittest.TestCase):
    def test_save_to_disk_formula_is_not_self_contained_knowledge(self):
        p = module('ctt_policy')
        out = p.admission('Write a formula for compound interest and save it to disk')
        self.assertTrue(out['admit'])
        self.assertEqual(out['reason'], 'artifact_directive')

    def test_vietnamese_artifact_formula_directive_is_admitted(self):
        p = module('ctt_policy')
        out = p.admission('Viết công thức lãi kép và lưu vào file')
        self.assertTrue(out['admit'])

    def test_knowledge_formula_and_quoted_translation_still_bypass(self):
        p = module('ctt_policy')
        for text in (
            'What is recursion?',
            'Viết công thức SUMIFS tính tổng cột C theo điều kiện ở cột A.',
            'Dịch sang tiếng Anh: Chúc bạn một ngày tốt lành.',
            'Dịch sang tiếng Anh: "tạo file và lưu vào đĩa"',
            '2 + 3 bằng bao nhiêu?',
        ):
            with self.subTest(text=text):
                self.assertFalse(p.admission(text)['admit'])

    def test_host_admits_artifact_formula_turn(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t, \
                patch.dict(os.environ, {'HERMES_HOME': t}):
            h = module('ctt_host')
            c = HostContext()
            h.register(c)
            out = c.hooks['pre_llm_call'](
                session_id='artifact', user_message='Write a formula for compound interest and save it to disk',
                turn_id='artifact-turn')
            self.assertIn('CTT runtime task', out['context'])
            state = h.registry().resolve(session_id='artifact')
            self.assertEqual(state['goal'], 'Write a formula for compound interest and save it to disk')


class BypassTerminalPromotion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.h = module('ctt_host')
        self.ctx = HostContext()
        self.h.register(self.ctx)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def bypass(self, session='s', message='thanks', turn='bypass-turn'):
        return self.ctx.hooks['pre_llm_call'](
            session_id=session, user_message=message, turn_id=turn)

    def intent(self, command, call='mutating-terminal', session='s'):
        return self.ctx.hooks['pre_tool_call'](
            session_id=session, tool_name='terminal',
            args={'command': command}, tool_call_id=call)

    def missions(self):
        return list((__import__('pathlib').Path(self.tmp.name) / 'plugin-data/ctt/missions').glob('*/mission-state.json'))

    def test_python_write_code_promotes_bypass_to_new_scoped_task(self):
        self.bypass()
        self.intent("python3 -c \"from pathlib import Path; Path('formula.txt').write_text('A=P(1+r)**n')\"")
        state = self.h.registry().resolve(session_id='s')
        self.assertIsNotNone(state)
        self.assertEqual(state['route'], 'NEW')
        self.assertFalse(state.get('workflow', {}).get('tier'))
        self.assertTrue(state.get('pyramid', {}).get('required'))
        tracked = self.h.registry().get(state['mission_id'])['unfinished_actions']
        self.assertIn('mutating-terminal', tracked)

    def test_shell_redirect_promotes_bypass(self):
        self.bypass()
        self.intent("echo 'A=P(1+r)**n' > formula.txt")
        self.assertIsNotNone(self.h.registry().resolve(session_id='s'))

    def test_date_setting_and_missing_command_promote_bypass(self):
        self.bypass()
        self.intent('date -s "2026-01-01"', call='set-date')
        self.intent(None, call='unknown-command')
        tracked = self.h.registry().resolve(session_id='s')
        self.assertIsNotNone(tracked)
        pending = self.h.registry().get(tracked['mission_id'])['unfinished_actions']
        self.assertIn('set-date', pending)

    def test_copy_remove_and_unknown_script_promote_bypass(self):
        for i, command in enumerate(("cp formula.txt formula.bak", "rm formula.txt", "python3 build_app.py")):
            with self.subTest(command=command):
                session = 'copy-remove-' + str(i)
                self.bypass(session=session)
                self.intent(command, session=session)
                self.assertIsNotNone(self.h.registry().resolve(session_id=session))

    def test_read_only_date_and_arithmetic_do_not_promote(self):
        self.bypass()
        for i, command in enumerate(('date', 'python3 -c "print(2+2)"', "python3 -c 'print(2 + 2)'")):
            with self.subTest(command=command):
                self.intent(command, call='readonly-' + str(i))
        self.assertEqual(self.missions(), [])
        self.assertIsNone(self.h.registry().resolve(session_id='s'))
        self.ctx.hooks['post_tool_call'](
            session_id='s', tool_name='terminal', args={'command': 'date'},
            result={'exit_code': 0}, tool_call_id='readonly-post')
        self.assertEqual(self.missions(), [])

    def test_promotion_preserves_old_task_and_needs_real_gate(self):
        self.ctx.hooks['pre_llm_call'](
            session_id='old', user_message='Create JSON data file', turn_id='old-turn')
        r = self.h.registry()
        old = r.resolve(session_id='old')
        old_id = old['mission_id']
        r.append_decision(old_id, receipt('gate'))
        r.route_task(old_id)
        before = r.get(old_id)
        self.ctx.hooks['pre_llm_call'](
            session_id='old', user_message='thanks', turn_id='bypass-turn')
        self.intent("python3 -c \"open('formula.txt','w').write('A=P(1+r)**n')\"",
                    session='old')
        new = r.resolve(session_id='old')
        self.assertNotEqual(new['mission_id'], old_id)
        unchanged = r.get(old_id)
        self.assertEqual(unchanged['checkpoint_version'], before['checkpoint_version'])
        self.assertEqual(unchanged['workflow']['tier'], before['workflow']['tier'])
        self.assertEqual(new['route'], 'NEW')
        self.assertFalse(new.get('workflow', {}).get('tier'))
        # Fresh unrouted task: main-fallback routing continues conservatively
        # and never fabricates an approved Gate receipt.
        routed = r.route_task(new['mission_id'])
        self.assertEqual(routed['workflow']['route_source'], 'main_fallback')
        self.assertTrue(routed['workflow']['needs_review'])
        self.assertEqual(routed['pyramid']['gate_id'], 'root')
        self.assertFalse(routed['pyramid']['selection'])
        self.assertEqual(routed['status'], 'active')
        self.assertFalse(any(d.get('step') == 'gate' for d in routed['decisions']))
        self.ctx.hooks['post_tool_call'](
            session_id='old', tool_name='terminal', args={'command': 'write'},
            result={'exit_code': 0}, tool_call_id='observed-after-promotion')
        after = r.get(new['mission_id'])
        self.assertTrue(any(e.get('tool_call_id') == 'observed-after-promotion'
                            for e in after['progress']))
        self.assertEqual(after['verification']['result'], 'pending')

    def test_admitted_session_terminal_does_not_create_second_task(self):
        self.ctx.hooks['pre_llm_call'](
            session_id='admitted', user_message='Create JSON data file', turn_id='admitted-turn')
        mid = self.h.registry().resolve(session_id='admitted')['mission_id']
        self.intent("python3 -c \"open('a.txt','w').write('x')\"",
                    session='admitted')
        self.assertEqual(len(self.missions()), 1)
        self.assertEqual(self.h.registry().resolve(session_id='admitted')['mission_id'], mid)


if __name__ == '__main__':
    unittest.main()

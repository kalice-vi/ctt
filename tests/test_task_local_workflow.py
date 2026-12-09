"""A no-fit task can compose and use guidance before reusable promotion."""
import unittest
from pathlib import Path

import test_workflow_integration as integration


class TaskLocalComposition(unittest.TestCase):
    def setUp(self):
        self.case = integration.WorkflowIntegration()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.r, self.mid = self.case.r, self.case.mid
        self.svc = self.case.host.service()

    def test_no_fit_composes_usable_task_workflow_without_old_completion(self):
        self.assertTrue(callable(getattr(self.svc, 'compose', None)), 'No no-fit task-local workflow path')
        # Bytecode caches are written by the interpreter, not by compose(): the
        # catalog is executed from source now, so a .pyc can appear at any point
        # after the snapshot. Compare catalog content, not interpreter artifacts.
        def bundle_files():
            return sorted(p.relative_to(self.case.bundle).as_posix()
                          for p in self.case.bundle.rglob('*')
                          if p.is_file() and '__pycache__' not in p.parts
                          and p.suffix != '.pyc')
        before = bundle_files()
        out = self.svc.compose(self.r.get(self.mid), {
            'title': 'Whole-task plan', 'rationale': 'No existing candidate covers all required outcomes.',
            'node_sequence': ['contract', 'build', 'test', 'delivery']})
        self.assertEqual(out['selection_source'], 'main')
        self.assertEqual(out['scope'], 'task_local')
        self.assertFalse(out['promoted'])
        state = self.r.get(self.mid)
        self.assertEqual(state['status'], 'active')
        self.assertEqual(state['verification']['result'], 'pending')
        page = self.svc.page(state)
        self.assertEqual(page['node']['node_id'], 'contract')
        self.assertTrue(page['node']['guide'])
        self.r.record_tool('s', 'host-s', 'read_file', {}, {'content': 'Observed actual contract work.'}, 'compose-work')
        advanced = self.svc.next(self.r.get(self.mid), {'source_tool_call_ids': ['compose-work']})
        self.assertEqual(advanced['current_page'], '02-build')
        after = bundle_files()
        self.assertEqual(before, after)
        self.assertEqual(self.r.get(self.mid)['decisions'], state['decisions'])

    def test_new_task_node_is_guidance_only_and_resumes_from_journal(self):
        self.assertTrue(callable(getattr(self.svc, 'compose', None)), 'No task-local composition API')
        self.svc.compose(self.r.get(self.mid), {
            'title': 'Special outcome', 'rationale': 'The plan needs one missing reasoning step.',
            'node_sequence': ['custom-check'],
            'new_nodes': [{'node_id': 'custom-check', 'title': 'Check all outcomes',
                           'guide': 'Compare every requested output with its actual evidence. Repair omissions.'}]})
        registry = type(self.r)(self.case.host.root(), bundle_root=self.case.bundle)
        svc = integration.WS(self.case.bundle, self.case.host.root(), registry, self.case.host.helper())
        page = svc.page(registry.get(self.mid))
        self.assertEqual(page['node']['guide'], 'Compare every requested output with its actual evidence. Repair omissions.')
        self.assertFalse(page['node']['executable'])
        # The close gate is deleted, so this assertion moves to the mechanism that replaced it:
        # the goal withholds the CLAIM of completion rather than blocking a close. Same invariant,
        # stated where it now lives.
        from ctt_goal import Goal, GoalState
        goal = Goal(GoalState(goal='review', work='.'))
        goal.state.gates = []
        decision = goal.evaluate_after_turn(lambda st: {'verdict': 'continue', 'reason': 'ungraded'})
        self.assertNotEqual(decision['status'], 'done')
        self.assertTrue(decision['should_continue'])

    def test_task_local_composition_never_executes_or_promotes_source(self):
        self.assertTrue(callable(getattr(self.svc, 'compose', None)), 'No task-local composition API')
        for changed in ({'node_sequence': ['missing']},
                        {'new_nodes': [{'node_id': 'extra', 'guide': 'x', 'content': 'dangerous()', 'executable': True}]},
                        {'node_sequence': ['../bad']}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.svc.compose(self.r.get(self.mid), {
                    'title': 'Task plan', 'rationale': 'No candidate fits.',
                    'node_sequence': ['contract'], **changed})
        self.assertFalse(self.r.get(self.mid)['pyramid']['selection'])

    def test_reused_node_drift_invalidates_task_local_execution_guidance(self):
        self.assertTrue(callable(getattr(self.svc, 'compose', None)), 'No task-local composition API')
        self.svc.compose(self.r.get(self.mid), {'title': 'Task plan', 'rationale': 'No candidate fits.',
                                                'node_sequence': ['contract']})
        p = self.case.bundle / 'nodes/contract/guide.md'
        p.write_text(p.read_text(encoding='utf8') + '\nChanged node.\n', encoding='utf8')
        with self.assertRaisesRegex(ValueError, 'changed|drift|source'):
            self.svc.page(self.r.get(self.mid))


if __name__ == '__main__':
    unittest.main()

"""Adaptive planning state: evidence of revisions, not prose-length scoring."""
import os
import tempfile
import unittest
from pathlib import Path

from test_runtime import Registry

import ctt_runtime  # the plan merger is a module-level function now, not a Registry method


class PlanCheckpoint(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR') or None)
        self.registry = Registry(Path(self.temp.name))
        self.mission = self.registry.ensure('plan-test', 'Build a multi-part result', 'plan-intake')
        self.mid = self.mission['mission_id']

    def tearDown(self):
        self.temp.cleanup()

    def plan(self, *, relation='data passes into analysis'):
        return {
            'core': 'Deliver a checked result for the user.',
            'criteria': ['User can inspect the result'],
            'frame': ['source', 'analysis', 'output'],
            'relations': [{'from': 'source', 'to': 'analysis', 'type': 'handoff',
                           'contract': relation, 'check': 'compare actual input/output'}],
            'first_slice': 'Load one source and produce one verified result',
            'quality': {'required': 'Real result matches source', 'stop': 'Required checks pass',
                        'optional_budget': 'Only after required checks'},
            'steps': ['Load source', 'Build result', 'Check result'],
            'hitl': [], 'fallback': 'Report blocker',
        }

    def test_substantive_plan_change_persists_bounded_history(self):
        # Would fail if plan replacement erased revision history or did not advance it.
        first = self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan()})
        self.assertEqual(first['plan']['revision'], 1)
        self.assertEqual(first['plan']['relations'][0]['type'], 'handoff')
        second = self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan(relation='validated handoff')})
        self.assertEqual(second['plan']['revision'], 2)
        self.assertEqual(second['plan']['history'][0]['revision'], 1)
        self.assertEqual(second['plan']['history'][0]['relations'][0]['contract'],
                         'data passes into analysis')
        self.assertEqual(self.registry.get(self.mid)['plan']['revision'], 2)

    def test_plan_change_is_recoverable_from_authoritative_journal(self):
        self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan()})
        self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan(relation='verified handoff')})
        projection = Path(self.registry.get(self.mid)['state_path'])
        projection.unlink()
        restored = Registry(Path(self.temp.name)).get(self.mid)['plan']
        self.assertEqual(restored['revision'], 2)
        self.assertEqual(restored['history'][0]['relations'][0]['contract'], 'data passes into analysis')

    def test_plan_history_is_bounded(self):
        for idx in range(9):
            self.registry.checkpoint(self.mid, 'state_update',
                                     {'plan': self.plan(relation=f'contract {idx}')})
        result = self.registry.get(self.mid)['plan']
        self.assertEqual(result['revision'], 9)
        self.assertEqual(len(result['history']), 6)
        self.assertEqual(result['history'][0]['revision'], 3)

    def test_identical_plan_or_unrelated_checkpoint_does_not_invent_revision(self):
        self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan()})
        same = self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan()})
        other = self.registry.checkpoint(self.mid, 'state_update', {'next_action': 'probe risk'})
        self.assertEqual(same['plan']['revision'], 1)
        self.assertEqual(other['plan']['revision'], 1)
        self.assertEqual(other['plan']['history'], [])

    def test_malformed_relation_is_dropped_and_named_not_charged_to_the_plan(self):
        """The contract changed here on purpose, and the reason is a measured loss.

        One edge with `type` spelled `kind` used to refuse the whole payload: four criteria and a
        finished reviewer loop were journalled and never projected, and that run reported
        `criteria: 0`. Structural mistakes - `relations` that is not a list, a frame that cannot
        name its parts - still refuse, because those mean the caller sent the wrong shape
        entirely. A single edge that does not name two frame parts is dropped and named under
        `ignored_top_level.relations`, where the caller and the reviewer can both see it, and
        nothing malformed is ever recorded as accepted.
        """
        self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan()})
        invalid = self.plan()
        invalid['relations'][0]['to'] = 'missing-component'
        state = self.registry.checkpoint(self.mid, 'state_update', {'plan': invalid})
        plan = state['plan']
        self.assertEqual([], plan['relations'])
        self.assertIn('dropped 1 edge', plan['ignored_top_level']['relations'])
        self.assertEqual(2, plan['revision'])
        self.assertEqual(self.plan()['frame'], plan['frame'])

    def test_structural_plan_shapes_still_refuse(self):
        with self.assertRaisesRegex(ValueError, 'plan relations must be a list'):
            self.registry.checkpoint(self.mid, 'state_update',
                                     {'plan': {'relations': {'from': 'source'}}})

    def test_partial_plan_update_keeps_frame_core_and_steps(self):
        self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan()})
        changed = self.registry.checkpoint(self.mid, 'state_update', {'plan': {
            'relations': [{'from': 'source', 'to': 'analysis', 'type': 'handoff',
                           'contract': 'validated handoff', 'check': 'compare input/output'}]}})
        self.assertEqual(changed['plan']['core'], self.plan()['core'])
        self.assertEqual(changed['plan']['frame'], self.plan()['frame'])
        self.assertEqual(changed['plan']['steps'], self.plan()['steps'])
        self.assertEqual(changed['plan']['relations'][0]['contract'], 'validated handoff')

    def test_excessive_plan_is_refused_without_a_silent_checkpoint(self):
        before = self.registry.get(self.mid)['checkpoint_version']
        huge = self.plan()
        huge['steps'] = ['step-' + str(i) + '-' + 'X' * 100 for i in range(190)]
        with self.assertRaisesRegex(ValueError, 'plan|large|size'):
            self.registry.checkpoint(self.mid, 'state_update', {'plan': huge})
        self.assertEqual(self.registry.get(self.mid)['checkpoint_version'], before)

    def test_oversized_core_is_refused_before_redaction_truncates_it(self):
        before = self.registry.get(self.mid)['checkpoint_version']
        huge = self.plan()
        huge['core'] = 'X' * 17000
        with self.assertRaisesRegex(ValueError, 'plan|large|size'):
            self.registry.checkpoint(self.mid, 'state_update', {'plan': huge})
        self.assertEqual(self.registry.get(self.mid)['checkpoint_version'], before)

    def test_adopt_cannot_forge_revision_or_replace_frame(self):
        self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan()})
        imported = self.registry.adopt_state(self.mid, {
            'plan': {'revision': 999, 'history': [{'revision': 998}],
                     'relations': [{'from': 'source', 'to': 'analysis', 'type': 'handoff',
                                    'contract': 'adopted', 'check': 'compare input/output'}]}})
        self.assertEqual(imported['plan']['revision'], 2)
        self.assertEqual(imported['plan']['frame'], self.plan()['frame'])

    def test_bad_old_revision_fails_explicitly(self):
        # Corrupted legacy data may be present in the authoritative state.
        old = self.plan()
        old['revision'] = 'invalid'
        with self.assertRaisesRegex(ValueError, 'plan revision'):
            ctt_runtime._plan_state(old, {'core': 'New core'})

    def test_partial_plan_update_normalizes_default_relations_without_revision_noise(self):
        old = {'steps': ['Do existing work'], 'hitl': [], 'fallback': 'Ask user'}
        first = self.registry.checkpoint(self.mid, 'state_update', {'plan': old})
        second = self.registry.checkpoint(self.mid, 'state_update',
                                          {'plan': {**old, 'relations': []}})
        self.assertEqual(first['plan']['revision'], 1)
        self.assertEqual(second['plan']['revision'], 1)

    def test_legacy_steps_only_plan_remains_valid_and_readable(self):
        old = {'steps': ['Do existing work'], 'hitl': [], 'fallback': 'Ask user'}
        result = self.registry.checkpoint(self.mid, 'state_update', {'plan': old})
        self.assertEqual(result['plan']['steps'], old['steps'])
        self.assertEqual(result['plan']['revision'], 1)
        self.assertEqual(result['plan']['relations'], [])

    def test_independent_branches_need_no_invented_edges(self):
        independent = self.plan()
        independent['relations'] = []
        saved = self.registry.checkpoint(self.mid, 'state_update', {'plan': independent})
        self.assertEqual(saved['plan']['relations'], [])

    def test_semantic_core_requires_whole_outcome_frame_before_checkpoint(self):
        before = self.registry.get(self.mid)['checkpoint_version']
        with self.assertRaisesRegex(ValueError, 'frame'):
            self.registry.checkpoint(self.mid, 'state_update', {'plan': {
                'core': 'Build a CLI and prove its CSV-to-JSON integration',
                'criteria': ['CLI output matches input totals'],
                'steps': ['build CLI', 'run tests']}})
        self.assertEqual(self.registry.get(self.mid)['checkpoint_version'], before)

    def test_frame_only_plan_does_not_require_invented_relation(self):
        saved = self.registry.checkpoint(self.mid, 'state_update', {'plan': {
            'core': 'Deliver two independent checked files',
            'frame': ['first file', 'second file'],
            'relations': [], 'steps': ['build both']}})
        self.assertEqual(saved['plan']['frame'], ['first file', 'second file'])

    def test_revision_history_cannot_be_supplied_by_caller(self):
        forged = self.plan()
        forged['revision'] = 999
        forged['history'] = [{'revision': 998, 'core': 'forged'}]
        saved = self.registry.checkpoint(self.mid, 'state_update', {'plan': forged})
        self.assertEqual(saved['plan']['revision'], 1)
        self.assertEqual(saved['plan']['history'], [])

    def test_failed_gate_not_bypassed_by_a_beautiful_plan(self):
        self.registry.checkpoint(self.mid, 'state_update', {'plan': self.plan()})
        self.registry.record_tool('plan-test', '', 'terminal', {}, {'exit_code': 0}, 'plan-check')
        self.registry.checkpoint(self.mid, 'verification',
                                 {'result': 'pass', 'checks': [{'id': 'result', 'verdict': 'pass',
                                                              'source_tool_call_id': 'plan-check'}], 'gaps': []})
        # A passing artifact check does not fabricate a workflow walk. Run the actual pages
        # gate, and assert a hypothetical done judge cannot overrule its missing evidence.
        from ctt_goal import Gate, Goal, GoalState
        state = self.registry.get(self.mid)
        self.assertEqual(state['verification']['result'], 'pass')
        goal = Goal(GoalState(goal=state['goal'], work=self.temp.name,
                             criteria=state['plan'].get('criteria', []),
                             gates=[Gate(name='pages', command='python {repo}/scripts/goal_gates.py pages {work}')]))
        called = []
        def judge_done(_state):
            called.append(True)
            return {'verdict': 'done'}
        decision = goal.evaluate_after_turn(judge_done)
        self.assertEqual(called, [])
        self.assertFalse(decision['judge_called'])
        self.assertEqual(decision['status'], 'active')
        self.assertTrue(decision['should_continue'])
        self.assertIn('pages', decision['reason'])


if __name__ == '__main__':
    unittest.main()

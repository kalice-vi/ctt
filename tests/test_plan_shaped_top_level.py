"""A plan-shaped payload sent at the top level must reach the plan.

One arm recorded five criteria and a complete reviewer loop in its journal while its plan
projected empty, because the fields arrived at the top level of a `state_update` and only
`plan` itself was merged. The walk report then read `criteria: 0` for every round of a run
whose reviews had actually happened - evidence that existed and was invisible.
"""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import ctt_runtime as rt


class PlanShapedTopLevel(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.registry = rt.Registry(self.tmp.name)
        self.mid = self.registry.ensure('session-1', 'Produce the artifact', 'key-1')['mission_id']

    def tearDown(self):
        self.tmp.cleanup()

    def test_criteria_and_reviews_sent_at_top_level_reach_the_plan(self):
        criteria = [{'id': 'c0', 'tier': 1, 'statement': 'both files exist', 'status': 'planned'}]
        reviews = {'output': {'planned': 2, 'ran': 1,
                              'loops': [{'n': 1, 'reviewer': 'independent output reviewer',
                                         'verdict': 'FAIL', 'note': 'loop endpoints differed'}]}}
        state = self.registry.checkpoint(self.mid, 'state_update',
                                         {'criteria': criteria, 'reviews': reviews})
        self.assertEqual(criteria, state['plan']['criteria'])
        self.assertEqual(reviews, state['plan']['reviews'])

    def test_relations_carry_their_frame_endpoints(self):
        state = self.registry.checkpoint(self.mid, 'state_update', {
            'core': 'a scene',
            'frame': ['scene', 'pelican'],
            'relations': [{'from': 'scene', 'to': 'pelican', 'type': 'contains',
                           'contract': 'the bird is inside the frame', 'check': 'look at it'}],
        })
        self.assertEqual(['scene', 'pelican'], state['plan']['frame'])
        self.assertEqual(1, len(state['plan']['relations']))

    def test_explicit_nesting_still_wins_over_the_top_level_alias(self):
        state = self.registry.checkpoint(self.mid, 'state_update', {
            'plan': {'criteria': [{'id': 'nested'}]},
            'criteria': [{'id': 'top-level'}],
        })
        self.assertEqual([{'id': 'nested'}], state['plan']['criteria'])


if __name__ == '__main__':
    unittest.main()

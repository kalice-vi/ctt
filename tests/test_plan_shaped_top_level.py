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

import ctt_host as host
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

    def test_a_frame_the_plan_cannot_use_does_not_take_the_criteria_with_it(self):
        """The shape a caller sends must not decide whether its evidence is recorded.

        A real arm sent `frame` as an object - deliverables, constraints - where the plan wants
        the names of the outcome's parts. That one mismatch rejected the whole payload, so five
        criteria and a reviewer loop were journalled and never projected, and the walk report for
        a fully reviewed run read `criteria: 0`. The criteria now land, and the field that could
        not be merged is named in the plan instead of vanishing.
        """
        criteria = [{'id': 'c0', 'tier': 1, 'statement': 'both files exist', 'status': 'planned'},
                    {'id': 'c1', 'tier': 2, 'statement': 'the loop closes', 'status': 'planned'}]
        state = self.registry.checkpoint(self.mid, 'state_update', {
            'core': 'an offline animated scene',
            'frame': {'deliverables': ['index.html'], 'constraints': ['no network']},
            'relations': [{'from': 'scene', 'to': 'loop', 'type': 'contains'}],
            'criteria': criteria,
            'reviews': {'plan': 'pending input review'},
        })
        plan = state['plan']
        self.assertEqual(criteria, plan['criteria'])
        # frame, core and relations all arrive unusable and are all named, while the criteria
        # and the review record - the evidence the run is judged on - are still recorded
        self.assertEqual({'frame', 'core', 'relations'}, set(plan['ignored_top_level']))
        # the empty list is the plan's own default, not the caller's relation
        self.assertEqual([], plan['relations'])
        self.assertEqual({'plan': 'pending input review'}, plan['reviews'])

    def test_one_malformed_edge_does_not_cost_the_plan_around_it(self):
        """The live refusal that lost four criteria.

        An arm wrote a frame, four criteria and a relation whose `type` it spelled `kind`. The
        relation was refused - correctly - but the refusal discarded the whole payload, so the
        plan stayed empty and the run reported criteria 0 while the beacon showed them arriving.
        A bad edge is dropped and named; the criteria beside it land.
        """
        state = self.registry.checkpoint(self.mid, 'state_update', {
            'frame': ['the page', 'the notes'],
            'criteria': [{'id': 'c%d' % n, 'tier': 1, 'statement': 'criterion %d' % n}
                         for n in range(4)],
            'relations': [{'from': 'the page', 'to': 'the notes', 'kind': 'handoff',
                           'contract': 'the notes describe this page', 'check': 'it names the file'}],
        })
        plan = state['plan']
        self.assertEqual(4, len(plan['criteria']))
        self.assertEqual([], plan['relations'])
        self.assertIn('relations', plan['ignored_top_level'])
        self.assertIn('dropped 1 edge', plan['ignored_top_level']['relations'])

    def test_a_good_edge_still_lands_beside_a_bad_one(self):
        state = self.registry.checkpoint(self.mid, 'state_update', {
            'frame': ['the page', 'the notes'],
            'relations': [
                {'from': 'the page', 'to': 'the notes', 'type': 'handoff',
                 'contract': 'the notes describe this page', 'check': 'it names the file'},
                {'from': 'the page', 'to': 'somewhere else', 'type': 'handoff',
                 'contract': 'not a frame part', 'check': 'missing'},
            ],
        })
        plan = state['plan']
        self.assertEqual(1, len(plan['relations']))
        self.assertEqual('the notes', plan['relations'][0]['to'])
        self.assertIn('dropped 1 edge', plan['ignored_top_level']['relations'])

    def test_the_answer_says_what_the_plan_holds(self):
        """A caller that cannot see its own plan concluded the write had failed."""
        criteria = [{'id': 'c%d' % n, 'tier': 1, 'statement': 'criterion %d' % n} for n in range(3)]
        state = self.registry.checkpoint(self.mid, 'state_update', {'criteria': criteria})
        view = host.plan_view(state['plan'])
        self.assertEqual(3, view['criteria_count'])
        self.assertEqual(['c0', 'c1', 'c2'], view['criteria_ids'])
        self.assertEqual({'1': 3}, view['by_tier'])


if __name__ == '__main__':
    unittest.main()

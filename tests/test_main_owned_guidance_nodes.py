"""Shared guides must support whole-goal work without pretending to change runtime gates."""
from pathlib import Path
import unittest

from ctt_workflows import Catalog

ROOT = Path(__file__).resolve().parents[1]
CATALOG = Catalog(ROOT)


class MainOwnedGuidanceNodes(unittest.TestCase):
    def guide(self, node_id):
        # Exercise the same source-backed node API that feeds selected pages.
        node = CATALOG.node(node_id)
        self.assertEqual(node['node_id'], node_id)
        self.assertFalse(node['executable'])
        self.assertTrue(node['content_hash'])
        return node['guide'].lower()

    def test_whole_goal_is_not_reduced_to_one_routing_label(self):
        for node_id in ('contract', 'design', 'build', 'test', 'delivery'):
            with self.subTest(node=node_id):
                text = self.guide(node_id)
                self.assertIn('all requested outcomes', text)
                self.assertIn('one routing label', text)
                self.assertIn('independent', text)
        text = self.guide('design')
        self.assertIn('dependency', text)
        self.assertIn('batch', text)
        self.assertIn('main model', text)

    def test_advisory_disagreement_yields_reasoned_safe_continuation(self):
        for node_id in ('research', 'design', 'build', 'review'):
            with self.subTest(node=node_id):
                text = self.guide(node_id)
                self.assertIn('decision', text)
                self.assertIn('recommendation', text)
                self.assertIn('disagree', text)
                self.assertIn('reason', text)
                self.assertIn('continue', text)
                self.assertIn('authority', text)
        self.assertIn('low confidence', self.guide('design'))

    def test_verification_guides_preserve_evidence_and_side_effect_boundaries(self):
        for node_id in ('contract', 'build', 'test', 'review', 'delivery'):
            with self.subTest(node=node_id):
                text = self.guide(node_id)
                self.assertIn('evidence', text)
                self.assertIn('unverified', text)
        text = self.guide('test')
        self.assertIn('actual', text)
        self.assertIn('user', text)
        self.assertIn('side effect', text)
        self.assertIn('approval', text)


if __name__ == '__main__':
    unittest.main()

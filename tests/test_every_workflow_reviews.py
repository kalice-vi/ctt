"""Every shipped workflow must include a review page.

Product rule: an artifact-producing workflow always checks the finished artifact
before delivery. Workflows composed by a session for a single task are the session's
own decision and are not covered here - this guards the shipped catalog only.

The rule exists because a measured run routed to `build-app`, which had no review
page, so the 5,175-byte review guide written to catch physical defects in the
artifact was never reachable. The artifact shipped with a broken bicycle frame.
"""
import unittest
from pathlib import Path

from ctt_workflows import Catalog

ROOT = Path(__file__).resolve().parents[1]
CATALOG = Catalog(ROOT)


def workflow_dirs():
    root = ROOT / 'workflows'
    return sorted(d for d in root.iterdir() if d.is_dir() and d.name != 'gates')


class EveryWorkflowReviews(unittest.TestCase):
    def pages(self, workflow_id):
        out = {}
        for path in (ROOT / 'workflows' / workflow_id).glob('*.json'):
            if path.name == 'workflow.json':
                continue
            import json
            data = json.loads(path.read_text(encoding='utf-8'))
            out[data['page_id']] = data
        return out

    def chain(self, pages, start):
        seen, current = [], start
        while current and current not in seen:
            seen.append(current)
            following = pages.get(current, {}).get('next') or []
            current = following[0] if following else None
        return seen

    def test_every_workflow_has_exactly_one_review_page(self):
        for directory in workflow_dirs():
            with self.subTest(workflow=directory.name):
                pages = self.pages(directory.name)
                reviews = [k for k, v in pages.items() if v['node_id'] == 'review']
                self.assertEqual(len(reviews), 1, '%s review pages: %s' % (directory.name, reviews))

    def test_review_is_reachable_and_precedes_delivery(self):
        for directory in workflow_dirs():
            with self.subTest(workflow=directory.name):
                pages = self.pages(directory.name)
                import json
                start = json.loads((directory / 'workflow.json').read_text(encoding='utf-8'))['start']
                order = self.chain(pages, start)
                review = [k for k, v in pages.items() if v['node_id'] == 'review'][0]
                delivery = [k for k in order if pages[k]['node_id'] == 'delivery']
                self.assertIn(review, order, '%s: review unreachable' % directory.name)
                self.assertTrue(delivery, '%s: no delivery on the chain' % directory.name)
                self.assertLess(order.index(review), order.index(delivery[0]),
                                '%s: review must precede delivery' % directory.name)

    def test_review_page_owns_no_extra_edges(self):
        for directory in workflow_dirs():
            with self.subTest(workflow=directory.name):
                pages = self.pages(directory.name)
                review = [k for k, v in pages.items() if v['node_id'] == 'review'][0]
                # exactly one successor, and it exists
                following = pages[review]['next']
                self.assertEqual(len(following), 1, '%s: review must lead to one page' % directory.name)
                self.assertIn(following[0], pages)


if __name__ == '__main__':
    unittest.main()
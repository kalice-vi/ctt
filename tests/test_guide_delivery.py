"""The node guide must reach the caller intact.

The page response deliberately carries routing only; the guide travels on the
sibling node object, which is what the `page` action returns to the model. That
split is fine, and it is exactly why a silent failure here is expensive: a bundle
can look fully guided on disk while the text the model receives is a short
fragment, or a different bundle entirely.

A recorded benchmark run hit both problems at once. Its profile-local plugin copy
was a different version from the installed one, and its `review` guide was 553
bytes against 5,175 in the shipped bundle - so the rule requiring an independent
reviewer was simply not present in what the model read. Nothing in the suite
noticed, because the only assertion was that some guide text existed.

So assert the text the model gets is byte-identical to the file on disk, for every
page of the workflow.

Synthetic fixtures only: no live model calls, no host credentials, no network.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

BUNDLE = Path(__file__).resolve().parents[1]


def engine():
    path = BUNDLE / 'ctt_workflows.py'
    spec = importlib.util.spec_from_file_location('guide_delivery_test', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class GuideReachesTheModel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        self.root.mkdir()
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        self.cat = engine().Catalog(self.root)

    def walk(self, workflow_id):
        page = self.cat.page(workflow_id)
        seen = []
        while True:
            seen.append(page)
            following = page.get('next') or []
            if not following:
                return seen
            page = self.cat.page(workflow_id, following[0])
            self.assertLess(len(seen), 40, 'workflow walk did not terminate')

    def test_every_page_has_a_non_empty_guide(self):
        for page in self.walk('general'):
            node = self.cat.node(page['node_id'])
            self.assertTrue(node['guide'].strip(),
                            'node %s has an empty guide' % page['node_id'])

    def test_guide_is_delivered_byte_for_byte(self):
        for page in self.walk('general'):
            node = self.cat.node(page['node_id'])
            source = (self.root / 'nodes' / page['node_id'] / 'guide.md').read_text(encoding='utf-8')
            self.assertEqual(node['guide'], source,
                             'guide for %s was truncated or rewritten' % page['node_id'])

    def test_page_stays_pure_routing(self):
        page = self.cat.page('general', '06-review')
        self.assertFalse({'guide', 'instructions', 'body', 'sources'} & set(page))

    def test_review_guide_actually_carries_the_independence_rule(self):
        # Guards the specific text whose absence made the recorded run self-assess.
        node = self.cat.node('review')
        self.assertIn('Independence beats self-assessment', node['guide'])


if __name__ == '__main__':
    unittest.main()
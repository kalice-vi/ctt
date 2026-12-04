"""The catalogue source must belong to a root, not to the process.

A resolver that falls back to a default location makes one root's configuration decide
another root's behaviour. That happened here: a temporary bundle with no marker inherited the
real install's marker, resolved to markdown, and then failed to find a markdown backend that
only exists in the real tree - reported as a missing file inside an unrelated test rather than
as "this root has no catalogue chosen".
"""

import os
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUNDLE = HERE.parent
import sys
sys.path.insert(0, str(BUNDLE))

import ctt_workflow_service as service
import ctt_runtime as runtime


class RootOwnsItsChoice(unittest.TestCase):

    def setUp(self):
        self.saved = {k: os.environ.get(k) for k in ('CTT_CATALOG', 'HERMES_HOME')}
        os.environ.pop('CTT_CATALOG', None)
        self.tmp = Path(tempfile.mkdtemp(prefix='catalog-root-'))

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_a_root_with_no_marker_states_no_preference(self):
        self.assertIsNone(runtime.catalog_source(self.tmp))
        self.assertIsNone(service.resolve_catalog(self.tmp))
        self.assertIsNone(runtime.catalog_source(None))

    def test_a_marker_is_read_from_its_own_root(self):
        (self.tmp / 'catalog').write_text('markdown', encoding='utf-8')
        self.assertEqual('markdown', runtime.catalog_source(self.tmp))
        self.assertEqual('markdown', service.resolve_catalog(self.tmp))
        (self.tmp / 'catalog').write_text('json', encoding='utf-8')
        self.assertEqual('json', runtime.catalog_source(self.tmp))
        self.assertEqual('json', service.resolve_catalog(self.tmp))

    def test_another_roots_marker_does_not_leak_in(self):
        """The regression: HERMES_HOME must not answer for a root that said nothing."""
        home = Path(tempfile.mkdtemp(prefix='fake-home-'))
        target = home / 'plugin-data' / 'ctt'
        target.mkdir(parents=True)
        (target / 'catalog').write_text('markdown', encoding='utf-8')
        os.environ['HERMES_HOME'] = str(home)
        self.assertIsNone(runtime.catalog_source(self.tmp),
                          'a temp root inherited the default home marker')
        self.assertIsNone(service.resolve_catalog(self.tmp),
                          'a temp root inherited the default home marker')
        # ...and the home root still answers for itself.
        self.assertEqual('markdown', runtime.catalog_source(target))

    def test_a_nonsense_marker_is_not_a_choice(self):
        (self.tmp / 'catalog').write_text('yaml-ish', encoding='utf-8')
        self.assertIsNone(runtime.catalog_source(self.tmp))
        self.assertIsNone(service.resolve_catalog(self.tmp))

    def test_the_operator_switch_still_wins(self):
        (self.tmp / 'catalog').write_text('json', encoding='utf-8')
        os.environ['CTT_CATALOG'] = 'markdown'
        self.assertEqual('markdown', runtime.catalog_source(self.tmp))
        self.assertEqual('markdown', service.resolve_catalog(self.tmp))

    def test_both_copies_agree(self):
        """Two copies exist because the modules are loaded by path; they must not drift."""
        for value in ('markdown', 'json', 'nonsense'):
            (self.tmp / 'catalog').write_text(value, encoding='utf-8')
            self.assertEqual(runtime.catalog_source(self.tmp),
                             service.resolve_catalog(self.tmp),
                             'catalog_source and resolve_catalog disagree on %r' % value)


if __name__ == '__main__':
    unittest.main()
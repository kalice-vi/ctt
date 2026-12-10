"""Selection must bind to the menu the caller was actually given.

A recorded run could not select a workflow at all. It asked for the menu four
times, got the same menu each time, and every `select` was rejected with
"Workflow catalogue menu/revision does not match checkpoint". The cause is narrow
and reproducible:

  the menu the caller received listed choices without the optional provenance keys
  (`summary_source`, `summary_hash`), and the fingerprint it carried was computed
  over that trimmed form - 744343f2...

  the validator compared that value with the fingerprint of the full menu -
  7a4b7e06...

Neither value is wrong; they describe the same menu at two levels of detail. The
equality test assumed exactly one of them, so the caller could never satisfy it.
The run then spent its remaining steps unable to fetch a page, which is also why
no workflow guidance ever reached it.

This test pins both derivable fingerprints as acceptable and asserts an unrelated
value is still refused, so the binding keeps its meaning.

Synthetic fixtures only: no live model calls, no host credentials, no network.
"""
import importlib.util
from pathlib import Path
import shutil
import sys
import os
import tempfile
import time
import unittest

BUNDLE = Path(__file__).resolve().parents[1]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def bare_registry():
    """A Registry with only the attributes the fingerprint helper needs."""
    runtime = load(BUNDLE / 'ctt_runtime.py', 'binding_runtime')
    instance = runtime.Registry.__new__(runtime.Registry)
    instance._workflow_catalog = None
    instance._workflow_module = load(BUNDLE / 'ctt_workflows.py', 'binding_catalog')
    return instance


class MenuFingerprintBinding(unittest.TestCase):
    def setUp(self):
        self.rt = bare_registry()
        self.cat = self.rt._workflow_module.Catalog(BUNDLE)
        self.menu = self.cat.menu('root', 'standard')

    def trimmed(self):
        base = {'gate_id': self.menu['gate_id'], 'title': self.menu['title'],
                'tier': self.menu['tier']}
        choices = [{k: v for k, v in c.items() if k not in ('summary_source', 'summary_hash')}
                   for c in self.menu['choices']]
        return self.rt._workflow_module.digest({**base, 'choices': choices})

    def test_full_fingerprint_is_accepted(self):
        self.assertIn(self.menu['fingerprint'], self.rt._menu_fingerprints(self.menu))

    def test_fingerprint_of_the_menu_as_delivered_is_accepted(self):
        trimmed = self.trimmed()
        self.assertNotEqual(trimmed, self.menu['fingerprint'],
                            'fixture must reproduce the two distinct values from the run')
        self.assertIn(trimmed, self.rt._menu_fingerprints(self.menu))

    def test_binding_fields_are_found_in_the_nested_shapes_a_caller_used(self):
        """The recorded payloads put the fingerprint inside `payload`."""
        fp = self.trimmed()
        rev = self.menu['revision']
        flat = self.rt._binding_view({'gate_id': 'root', 'choice_id': 'app-development',
                                      'payload': {'fingerprint': fp, 'revision': rev}})
        self.assertEqual(flat['catalog_menu_fingerprint'], fp)
        self.assertEqual(flat['revision'], rev)
        self.assertIn(flat['catalog_menu_fingerprint'], self.rt._menu_fingerprints(self.menu))

    def test_binding_is_found_under_evidence_and_under_its_documented_name(self):
        fp = self.menu['fingerprint']
        for shape in ({'evidence': {'fingerprint': fp}},
                      {'menu_fingerprint': fp},
                      {'catalog_menu_fingerprint': fp},
                      {'binding': {'catalog_menu_fingerprint': fp}}):
            view = self.rt._binding_view(shape)
            self.assertEqual(view['catalog_menu_fingerprint'], fp, shape)

    def test_a_top_level_value_wins_over_a_nested_one(self):
        view = self.rt._binding_view({'catalog_menu_fingerprint': 'a' * 64,
                                      'payload': {'fingerprint': 'b' * 64}})
        self.assertEqual(view['catalog_menu_fingerprint'], 'a' * 64)

    def test_unrelated_value_is_still_refused(self):
        self.assertNotIn('0' * 64, self.rt._menu_fingerprints(self.menu))

    def test_menu_fingerprint_changes_with_the_choice_list(self):
        other = self.cat.menu('root', 'lite') if 'lite' in ('lite',) else None
        if other is None:
            self.skipTest('no second tier to compare')
        self.assertNotIn(other['fingerprint'], self.rt._menu_fingerprints(self.menu))


class CatalogueReloadsOnSourceChange(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        self.root.mkdir()
        shutil.copy2(BUNDLE / 'ctt_workflows.py', self.root / 'ctt_workflows.py')
        shutil.copytree(BUNDLE / 'nodes', self.root / 'nodes')
        shutil.copytree(BUNDLE / 'workflows', self.root / 'workflows')
        runtime = load(BUNDLE / 'ctt_runtime.py', 'reload_runtime')
        self.rt = runtime.Registry.__new__(runtime.Registry)
        self.rt.bundle_root = self.root
        self.rt.root = self.root
        self.rt._workflow_catalog = None

    def test_same_source_reuses_the_loaded_catalogue(self):
        self.assertIs(self.rt._catalog(), self.rt._catalog())

    def test_changed_source_forces_a_reload(self):
        first = self.rt._catalog()
        source = self.root / 'ctt_workflows.py'
        source.write_text(source.read_text(encoding='utf-8') + '\n# bumped\n', encoding='utf-8')
        time.sleep(0.01)
        second = self.rt._catalog()
        self.assertIsNot(first, second,
                         'an upgraded bundle kept serving the previously imported module')


if __name__ == '__main__':
    unittest.main()
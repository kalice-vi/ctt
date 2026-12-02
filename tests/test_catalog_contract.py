"""Both catalogue backends must satisfy the same contract.

The JSON backend carries asset freezing, activation and learned-node reuse beyond the 17-name
catalogue contract; the markdown backend carries none of them. That is not a detail to discover
at a call site - it is why swapping the backend silently removed those capabilities. This test
makes the asymmetry explicit data, and makes a backend that implements only part of the contract
fail here rather than inside a gate.
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUNDLE = HERE.parent
sys.path.insert(0, str(BUNDLE))

import catalog_contract as contract
import ctt_workflows as json_backend
import ctt_workflows_md as md_backend


class ContractParity(unittest.TestCase):

    def test_the_contract_has_no_duplicates_and_no_dunder_noise(self):
        self.assertEqual(len(contract.METHODS), len(set(contract.METHODS)))
        self.assertIn('menu', contract.METHODS)
        self.assertIn('page', contract.METHODS)
        # __init__ is the only dunder: it is the constructor the service calls.
        self.assertEqual(['__init__'], [m for m in contract.METHODS if m.startswith('__')])

    def test_both_backends_satisfy_it(self):
        md = md_backend.MarkdownCatalog(BUNDLE / 'md-catalog')
        self.assertEqual((), contract.missing(md), 'markdown backend is missing contract methods')
        self.assertEqual((), contract.missing(json_backend.Catalog), 'json backend is missing contract methods')

    def test_the_asymmetry_is_stated_not_discovered(self):
        md = md_backend.MarkdownCatalog(BUNDLE / 'md-catalog')
        md_caps = set(contract.capabilities(md))
        self.assertEqual(set(contract.METHODS), md_caps,
                         'markdown now provides more than the contract; record it in EXTRA')

    def test_a_partial_backend_is_refused_with_the_missing_names(self):
        class Half:
            def menu(self): return {}
            def choose(self): return {}

        gaps = contract.missing(Half())
        self.assertIn('page', gaps)
        self.assertIn('preview', gaps)
        with self.assertRaises(ValueError) as ctx:
            contract.check(Half(), 'half')
        self.assertIn('page', str(ctx.exception))
        self.assertIn('does not implement the catalogue contract', str(ctx.exception))

    def test_a_complete_backend_passes(self):
        class Full:
            pass

        for name in contract.METHODS:
            setattr(Full, name, lambda self: None)
        instance = Full()
        self.assertIs(contract.check(instance, 'full'), instance)


if __name__ == '__main__':
    unittest.main()
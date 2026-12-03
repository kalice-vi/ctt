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

    def test_preview_carries_every_field_inspect_reads(self):
        """`inspect` reads these four keys off the preview and does not re-derive them.

        The contract above only counts method names, so a backend could satisfy it and
        still hand the service a preview without `id` - which is exactly what happened:
        selecting a workflow worked, and the first `inspect` died with KeyError('id').
        """
        md = md_backend.MarkdownCatalog(BUNDLE / 'md-catalog')
        preview = md.preview('app-development', 'build-app')
        for key in ('id', 'summary_hash', 'revision', 'menu_fingerprint'):
            self.assertIn(key, preview, 'preview is missing %r, which inspect() reads' % key)
        self.assertEqual('build-app', preview['id'])

    def test_a_workflow_name_the_gate_offers_resolves_without_an_alias(self):
        """A gate that offers a workflow id must have that workflow's own file.

        `build-app` once had only a `.steps.md` mirror (since deleted - no loader reads it), so the catalogue followed an alias to a
        different workflow and quietly ran its 13 steps instead of the file that was edited.
        """
        md = md_backend.MarkdownCatalog(BUNDLE / 'md-catalog')
        self.assertTrue((BUNDLE / 'md-catalog' / 'workflows' / 'build-app.md').is_file())
        steps = md._workflow('build-app')['steps']
        self.assertEqual('authority', steps[0]['page_id'])
        # Seven mandated steps plus the authority page. The plan carried seventeen rows until
        # the `contract` row was measured as the place four runs stopped: it reads as "I now
        # understand the ask". Fewer rows here is the point, so this is an equality, not a floor.
        self.assertEqual(7, len(steps))
        self.assertEqual(['authority', 'policy', 'research', 'design-plan', 'review-input',
                                  'build', 'review-output'],
                                 [s['page_id'] for s in steps])

    def test_every_guidance_page_hands_off_to_the_next_one(self):
        """A page that does not say what comes after it is a place a run stops.

        Measured, twice: with the hand-off only on the first page a run walked one page,
        and adding it to that page moved the stop to the second. The rule is therefore per
        page, not per workflow - and it is checked here so a new node cannot be added
        without it. `build-write` writes and `delivery*` end the walk, so the block would
        contradict them and they are exempt by name.
        """
        exempt = {'build-write', 'delivery', 'delivery-emit'}
        nodes = BUNDLE / 'md-catalog' / 'nodes'
        checked = 0
        for guide in sorted(nodes.glob('*/guide.md')):
            name = guide.parent.name
            if name in exempt:
                continue
            text = guide.read_text(encoding='utf-8')
            self.assertIn('## Where this page sits', text,
                          'node %r does not hand off to the next page' % name)
            self.assertIn('ctt_workflow(action="next"', text,
                          'node %r names no advance call' % name)
            tail = text.split('## Where this page sits')[-1].strip()
            self.assertTrue(tail, 'node %r hand-off is empty' % name)
            checked += 1
        self.assertGreaterEqual(checked, 15, 'the sweep found too few guides to trust')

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
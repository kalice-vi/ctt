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


def _guide_for(node_id):
    """A node's guide, in either layout: nodes/<id>/ or nodes/<bucket>/<id>/.

    A node's id is the leaf directory name, so a layout change must not change which
    pages resolve - only where their file sits.
    """
    base = BUNDLE / 'md-catalog' / 'nodes'
    for path in (base / node_id / 'guide.md',
                 base / 'required' / node_id / 'guide.md',
                 base / 'optional' / node_id / 'guide.md'):
        if path.is_file():
            return path
    return base / node_id / 'guide.md'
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
        # The plan carried seventeen rows until the `contract` row was measured as the place
        # four runs stopped: it reads as "I now understand the ask". Fewer rows here is the
        # point, so these are equalities, not floors. The handover rows are not optional: the
        # workflow's own description promises delivery, and a table that stops at review-output
        # leaves the artifact reviewed but never presented.
        self.assertEqual(['authority', 'policy', 'research', 'design-plan', 'review-input',
                          'build', 'build-verify', 'review-output', 'delivery', 'delivery-emit',
                          'workflow-audit'],
                         [s['page_id'] for s in steps])
        self.assertEqual(11, len(steps))

    def test_every_guidance_page_hands_off_to_the_next_one(self):
        """A page that does not say what comes after it is a place a run stops.

        Measured, twice: with the hand-off only on the first page a run walked one page,
        and adding it to that page moved the stop to the second. The rule is therefore per
        page, not per workflow - and it is checked here so a new node cannot be added
        without it. `build-write` writes, `delivery*` end the walk, and `workflow-audit` is
        the terminal page whose own text says not to advance, so the block would contradict
        them and they are exempt by name.
        """
        exempt = {'build-write', 'delivery', 'delivery-emit', 'workflow-audit'}
        nodes = BUNDLE / 'md-catalog' / 'nodes'
        guides = list(nodes.glob('*/guide.md')) + list(nodes.glob('*/*/guide.md'))
        checked = 0
        for guide in sorted(g for g in guides if g.parent.name not in ('required', 'optional')):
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


class EveryWorkflowObeysTheSameContract(unittest.TestCase):
    """The build-app contract was the only one pinned, so 16 workflows could drift silently.

    A duplicated row, a row pointing at a missing guide, or a phase put out of order would
    pass every existing test while making the workflow unfollowable.
    """

    # The seven steps every workflow must carry, in the order they must appear. Tier 1 is the
    # floor, so a workflow that cannot review its criteria before building and its artifact
    # after building cannot establish that floor at all. `contract` and `research` are
    # conditional rows - unambiguous briefs and no-research tasks legitimately skip them - so
    # the mandatory set is the seven that no task can skip.
    REQUIRED = ['design-plan', 'review-input', 'build-verify', 'review-output']

    # A workflow whose whole deliverable is a visual artifact cannot skip the render. These
    # two produce an image or a rendered game and nothing else, so a missing review-visual row
    # means the model can deliver without ever looking at what it made - which is what r74 did
    # with its SVG: no render, no capture, and a verdict on something nobody saw. Workflows with
    # an optional visual surface (website-api, general) are not listed: there is no artifact to
    # capture unless that row's condition holds.
    VISUAL_ALWAYS = ['creative-asset', 'design-2d-game']

    def setUp(self):
        self.md = md_backend.MarkdownCatalog(BUNDLE / 'md-catalog')
        self.workflows = sorted(p.stem for p in (BUNDLE / 'md-catalog' / 'workflows').glob('*.md'))

    def test_no_workflow_is_empty(self):
        """Every workflow has rows. Counting files does not check this.

        The previous version asserted `len(self.workflows) > 10`, which is true of a
        catalogue where every file is empty; an in-memory workflow with steps=[] passed it.
        """
        self.assertGreater(len(self.workflows), 10)
        for wid in self.workflows:
            steps = self.md._workflow(wid)['steps']
            self.assertTrue(steps, '%s has no steps' % wid)

    def test_every_workflow_has_unique_pages(self):
        for wid in self.workflows:
            ids = [s['page_id'] for s in self.md._workflow(wid)['steps']]
            self.assertEqual(len(ids), len(set(ids)),
                             '%s repeats a page id: %s' % (wid, ids))

    def test_every_row_resolves_to_a_real_guide(self):
        for wid in self.workflows:
            for step in self.md._workflow(wid)['steps']:
                node = step['node_id']
                guide = _guide_for(node)
                self.assertTrue(guide.is_file(),
                                '%s row %r points at nodes/%s which has no guide'
                                % (wid, step['page_id'], node))

    def test_every_workflow_reviews_before_it_builds_and_after(self):
        for wid in self.workflows:
            ids = [s['page_id'] for s in self.md._workflow(wid)['steps']]
            # build-app names its write step 'build'; everything else uses build-write.
            write = 'build' if 'build' in ids else 'build-write'
            build_verify = 'build-verify'
            # Two spellings for the hand-over step exist in the catalogue: the generic
            # workflows name it `delivery`, the rest `delivery-emit`. Hard-coding one spelling
            # made this assertion raise ValueError on every `delivery-emit` workflow instead of
            # testing the ordering it was written for.
            deliver = 'delivery' if 'delivery' in ids else 'delivery-emit'
            # REQUIRED was declared at class level and never read, which is how build-app
            # lost build-verify: it was named here in spirit and asserted nowhere.
            for required in self.REQUIRED:
                self.assertIn(required, ids, '%s is missing %r' % (wid, required))
            self.assertLess(ids.index('design-plan'), ids.index('review-input'),
                            '%s plans after it reviews' % wid)
            self.assertLess(ids.index('review-input'), ids.index(write),
                            '%s builds before its criteria were reviewed' % wid)
            self.assertLess(ids.index(build_verify), ids.index('review-output'),
                            '%s reviews the artifact before verifying it' % wid)
            self.assertLess(ids.index('review-output'), ids.index(deliver),
                            '%s delivers before it reviews' % wid)

    def test_every_workflow_carries_the_seven_mandated_steps(self):
        """The seven steps, in order, on every workflow.

        `docs/node-workflow-map.md` states the structure - choose, read the policy, research,
        plan the tiers, review the criteria, build, review the artifact - and until now no test
        held it: `REQUIRED` named four pages and the other three were convention. A workflow
        missing `review-input` reviews nothing before it builds, and a workflow missing
        `review-visual` delivers a picture nobody looked at. Conditional rows (`contract`,
        `research`, `policy`) are excluded because an unambiguous brief or a no-research task
        legitimately skips them; the seven below cannot be skipped by any task.
        """
        order = ['authority', 'policy', 'design-plan', 'review-input',
                 'build-write', 'build-verify', 'review-output']
        for wid in self.workflows:
            ids = [s['page_id'] for s in self.md._workflow(wid)['steps']]
            write = 'build' if 'build' in ids else 'build-write'
            for step in order:
                want = write if step == 'build-write' else step
                self.assertIn(want, ids,
                              '%s is missing the mandated step %r' % (wid, want))
            present = [s for s in order if (write if s == 'build-write' else s) in ids]
            indexes = [ids.index(write if s == 'build-write' else s) for s in present]
            self.assertEqual(indexes, sorted(indexes),
                             '%s carries the mandated steps out of order: %s'
                             % (wid, [s for s in present]))

    def test_a_visual_review_precedes_the_process_review(self):
        # review-process says to load the visual guidance first for a visible deliverable.
        # Not every workflow has a visual surface - build-app builds a CLI, so it has no
        # review-visual row and that is correct. What must not happen is a workflow that
        # carries a visual row putting it after the artifact review it feeds, and the earlier
        # `if both in ids` guard made deleting either row a silent pass.
        for wid in self.workflows:
            ids = [s['page_id'] for s in self.md._workflow(wid)['steps']]
            if wid in self.VISUAL_ALWAYS:
                self.assertIn('review-visual', ids,
                              '%s delivers a visual artifact but never renders it' % wid)
            if 'review-visual' in ids:
                self.assertIn('review-output', ids,
                              '%s captures a render with nothing to review it' % wid)
                self.assertLess(ids.index('review-visual'), ids.index('review-output'),
                                '%s reviews the artifact before capturing it' % wid)
            if 'review-process' in ids and 'review-visual' in ids:
                self.assertLess(ids.index('review-visual'), ids.index('review-process'),
                                '%s puts the process review before the visual one' % wid)

    def test_data_work_never_precedes_the_plan(self):
        # data-work covers transforming and writing data: build-like work, so it comes after
        # the criteria are agreed or it is building before planning.
        for wid in self.workflows:
            ids = [s['page_id'] for s in self.md._workflow(wid)['steps']]
            if 'data-work' in ids:
                self.assertGreater(ids.index('data-work'), ids.index('review-input'),
                                   '%s transforms data before the criteria were reviewed' % wid)

    def test_no_row_claims_to_be_last_and_then_is_not(self):
        for wid in self.workflows:
            steps = self.md._workflow(wid)['steps']
            for i, step in enumerate(steps[:-1]):
                cond = (step.get('condition') or '').lower()
                self.assertNotIn('always — last', cond,
                                 '%s row %r says "last" but %r follows it'
                                 % (wid, step['page_id'], steps[i + 1]['page_id']))

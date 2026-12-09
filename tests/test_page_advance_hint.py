"""Every page read must carry the obligation to advance, in the payload itself.

A recorded run read page 01-contract, built the whole artifact, then tried to close
and was refused with "Selected workflow pages are not complete". It only read the
reference that explains advancing afterwards. The hint therefore travels with the
page, not in a document the session may open too late.
"""
import unittest

from ctt_workflow_service import page_advance_hint


class PageAdvanceHint(unittest.TestCase):
    def test_non_terminal_page_names_successor_and_evidence_rule(self):
        hint = page_advance_hint('01-contract', ['02-design'])
        self.assertIn("page_id='01-contract'", hint)
        self.assertIn('ctt_workflow(action="next"', hint)
        self.assertIn('source_tool_call_ids', hint)
        self.assertIn('02-design', hint)
        self.assertIn('not the last', hint)
        self.assertNotIn('refused', hint)
        self.assertIn('not evidence for this page', hint)
        self.assertIn('one page', hint)
        self.assertIn('observations.items', hint)

    def test_terminal_page_says_it_is_the_final_page(self):
        hint = page_advance_hint('05-delivery', [])
        self.assertIn('final page', hint)
        self.assertIn("page_id='05-delivery'", hint)
        self.assertNotIn('refused', hint)

    def test_branching_page_lists_every_allowed_successor(self):
        hint = page_advance_hint('03-build', ['04-test', '04-review'])
        self.assertIn('04-test', hint)
        self.assertIn('04-review', hint)

    def test_missing_successors_are_treated_as_terminal(self):
        for empty in (None, [], 'not-a-list', [None, 7]):
            with self.subTest(following=empty):
                self.assertIn('final page', page_advance_hint('05-delivery', empty))


if __name__ == '__main__':
    unittest.main()
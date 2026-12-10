"""Progressive end-task instructions must not outsource discovery to fit counts."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class MainReviewGuidance(unittest.TestCase):
    def test_progressive_workflow_sends_main_to_review_before_optional_native_fit(self):
        text = (ROOT / 'skills/ctt/references/workflow.md').read_text(encoding='utf-8')
        self.assertIn('ctt_workflow(action="review"', text)
        self.assertIn('references/learning.md', text)
        self.assertNotIn('mandatory end-task fit assessment. A real', text)
        # Main discovery is the default; native fit is a separate, optional compare.
        self.assertLess(text.index('action="review"'), text.index('optional native fit'))
        for item in ('keep', 'improve', 'create_child', 'core_proposal', 'rationale',
                     'findings', 'source_tool_call_ids', 'current Verify',
                     'two observed checks', 'independent', 'propose', 'activate'):
            self.assertIn(item, text)
        self.assertIn('not a full workflow flattening', text)

    def test_pooled_reflection_covers_discovery_and_targeted_research(self):
        text = (ROOT / 'nodes/reflection/guide.md').read_text(encoding='utf-8').lower()
        for item in ('main model', 'weakness', 'research', 'observed', 'candidate', 'license'):
            self.assertIn(item, text)
        self.assertNotIn('only with measurable reduction', text)
        for item in ('two observed checks', 'independent', 'coverage_before',
                     'regression_count', 'instructions'):
            self.assertIn(item, text)

    def test_review_reference_separates_artifact_checks_and_process_learning(self):
        path = ROOT / 'skills/ctt/references/learning.md'
        self.assertTrue(path.is_file(), 'Missing progressive learning reference')
        text = path.read_text(encoding='utf-8')
        for item in ('rationale', 'source_tool_call_ids', 'privacy', 'independent',
                     'keep', 'candidate_hash'):
            self.assertIn(item, text)
        self.assertIn('small prompt', text)
        self.assertIn('not', text)
        # Typed review schema and hard limits.
        for item in ('keep', 'improve', 'create_child', 'core_proposal',
                     '1200', '400', '12', 'post-final-page'):
            self.assertIn(item, text)
        for item in ('coverage_before', 'coverage_after', 'regression_count',
                     'two observed checks', 'independent candidate'):
            self.assertIn(item, text)
        self.assertIn('completion metrics', text)
        self.assertIn('turn_origin', text)
        self.assertIn('targeted research', text)
        self.assertIn('retain the proposal', text)
        self.assertIn('loaded on demand', text)


if __name__ == '__main__':
    unittest.main()

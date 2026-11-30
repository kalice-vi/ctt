import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReviewerCapabilityGuidanceTest(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding='utf-8')

    def test_contract_distinguishes_required_and_growing_criteria(self):
        guide = self.read('nodes/contract/guide.md').lower()
        self.assertIn('mandatory', guide)
        self.assertIn('never quietly removed', guide)
        self.assertIn('relaxing a required criterion is the user', guide)
        self.assertIn('measurable proxy', guide)

    def test_review_requires_independence_and_discloses_missing_capability(self):
        guide = self.read('nodes/review/guide.md').lower()
        self.assertIn('separate reviewer', guide)
        self.assertIn('never your notes', guide)
        self.assertIn('subagent', guide)
        self.assertIn('first progress line', guide)
        self.assertIn('violation', guide)
        self.assertIn('read-only', guide)
        self.assertIn('pass with polish', guide)

    def test_build_ships_baseline_before_polish_and_keeps_best_snapshot(self):
        guide = self.read('nodes/build/guide.md').lower()
        self.assertIn('working baseline before polishing', guide)
        self.assertIn('keep the best snapshot', guide)
        self.assertIn('cost more tokens', guide)
        self.assertIn('reported as open', guide)

    def test_delivery_states_review_independence(self):
        guide = self.read('nodes/delivery/guide.md').lower()
        self.assertIn('independent or self-assessed', guide)
        self.assertIn('findings still open', guide)

    def test_install_docs_warn_before_tasks(self):
        for rel in ('README.md', 'docs/agent-installation.md'):
            text = self.read(rel).lower()
            self.assertIn('reviewer capability', text, rel)
            self.assertIn('vision', text, rel)
            self.assertIn('subagent', text, rel)
            self.assertIn('before', text, rel)

    def test_skill_states_the_warning_and_fallback(self):
        text = self.read('skills/ctt/SKILL.md').lower()
        self.assertIn('reviewer capability', text)
        self.assertIn('self-assessed', text)
        self.assertIn('vision', text)


if __name__ == '__main__':
    unittest.main()
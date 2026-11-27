"""Published Close guidance must preserve immutable shipped-core authority."""
from pathlib import Path
import unittest

BUNDLE=Path(__file__).resolve().parents[1]


class CoreImprovementDocumentation(unittest.TestCase):
    def test_close_core_improvement_is_proposal_only(self):
        text=(BUNDLE/'skills/ctt/references/07-close.md').read_text(encoding='utf-8')
        section=text.split('## Recursive improvement',1)[1].split('## CONTINUE readiness',1)[0]
        self.assertNotIn('Propose or apply',section)
        self.assertIn('proposal only',section.lower())
        self.assertIn('independent review',section.lower())
        self.assertIn('authorized update',section.lower())
        self.assertNotIn('skill_manage',section)
        self.assertNotIn('patch/write_file',section)

    def test_completion_reuses_prescribed_phase_not_custom_input(self):
        text=(BUNDLE/'skills/ctt/references/07-close.md').read_text(encoding='utf-8')
        section=text.split('## Completion decision',1)[1].split('## Close report',1)[0]
        self.assertNotIn('completion input',section)
        self.assertIn('--phase close',section)
        self.assertIn('selected policy',section.lower())


if __name__=='__main__':unittest.main()

"""English publication docs have readable sections and diagram fences."""
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]


class PublicationReadme(unittest.TestCase):
    def test_headings_and_fences_are_standalone(self):
        text=(ROOT/'README.md').read_text(encoding='utf-8')
        self.assertNotRegex(text,r'[^\n#]#{1,6}\s+[A-Z]')
        for line in text.splitlines():
            if '```' in line:
                self.assertRegex(line,r'^\s*```[A-Za-z0-9_-]*\s*$')
        self.assertEqual(text.count('```') % 2,0)
        self.assertGreaterEqual(text.count('```mermaid'),3)

    def test_ai_guide_lists_review_once_and_has_valid_table(self):
        text=(ROOT/'docs/agent-installation.md').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('# AI agent installation'))
        self.assertIn('`next`, `review`, `reflect`',text)
        self.assertEqual(text.count('8. Close with'),1)
        self.assertNotIn('||| Capability mismatch',text)
        self.assertEqual(text.count('No third-party packages, graph server'),0)

    def test_principles_setup_privacy_and_ai_guide_are_complete(self):
        text=(ROOT/'README.md').read_text(encoding='utf-8')
        for heading in ('## Principles','## Setup','## Privacy, credentials and disclosures'):
            self.assertIn(heading,text)
        for phrase in ('begin','force_new','source-only','immutable','Google','independent','docs/agent-installation.md'):
            self.assertIn(phrase,text)
        self.assertNotIn('under###',text)


if __name__=='__main__':unittest.main()

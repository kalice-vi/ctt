"""Source-bound compact previews; no full guides during selection."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from test_workflow_catalog import engine

ROOT = Path(__file__).resolve().parents[1]


class WorkflowPreviews(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'bundle'
        shutil.copytree(ROOT / 'workflows', self.root / 'workflows')
        shutil.copytree(ROOT / 'nodes', self.root / 'nodes')
        self.cat = engine().Catalog(self.root)

    def test_each_offered_candidate_has_an_actual_markdown_preview(self):
        self.assertTrue(callable(getattr(self.cat, 'preview', None)), 'No individual Markdown preview API')
        for gate in (self.root / 'workflows/gates').glob('*.json'):
            menu = self.cat.menu(gate.stem)
            for choice in menu['choices']:
                with self.subTest(choice=choice['id']):
                    out = self.cat.preview(gate.stem, choice['id'])
                    self.assertTrue(out['summary'].strip())
                    self.assertLessEqual(len(out['summary'].encode('utf8')), 2400)
                    self.assertTrue(out['source'].endswith('.md'))
                    self.assertEqual(out['summary_hash'], choice['summary_hash'])
                    self.assertNotIn('guide', out)
                    self.assertNotIn('pages', out)

    def test_summary_edit_invalidates_menu_and_selected_workflow_hash(self):
        self.assertTrue(callable(getattr(self.cat, 'preview', None)), 'No individual Markdown preview API')
        old = self.cat.menu('app-development')
        old_hash = self.cat.page('build-app')['content_hash']
        p = self.root / 'workflows/build-app/summary.md'
        p.write_text(p.read_text(encoding='utf8') + '\nFit correction.\n', encoding='utf8')
        self.assertNotEqual(self.cat.menu('app-development')['fingerprint'], old['fingerprint'])
        self.assertNotEqual(self.cat.page('build-app')['content_hash'], old_hash)

    def test_preview_refuses_unoffered_and_escaping_candidate(self):
        self.assertTrue(callable(getattr(self.cat, 'preview', None)), 'No individual Markdown preview API')
        for choice in ('build-app', '../build-app'):
            with self.subTest(choice=choice), self.assertRaises(ValueError):
                self.cat.preview('root', choice)

    def test_absent_summary_is_explicit_repair_feedback(self):
        self.assertTrue(callable(getattr(self.cat, 'preview', None)), 'No individual Markdown preview API')
        p = self.root / 'workflows/build-app/summary.md'
        p.unlink()
        with self.assertRaisesRegex(ValueError, 'summary|preview'):
            self.cat.preview('app-development', 'build-app')


if __name__ == '__main__':
    unittest.main()

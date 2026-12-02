"""Behavioral shape of CTT's domain-neutral investigate/build/verify loop.

Documentation assertions intentionally span the main path and reusable nodes: an
agent following only a selected workflow page must still receive the contract.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'skills' / 'ctt' / 'references'
NODES = ROOT / 'nodes'


def guide(path: Path) -> str:
    return path.read_text(encoding='utf-8').lower()


class GeneralQualityLoopGuidance(unittest.TestCase):
    def test_substantial_work_owns_criterion_alternative_and_falsifier(self):
        for path in (REF / '04-design.md', NODES / 'design' / 'guide.md'):
            with self.subTest(path=path):
                text = guide(path)
                for marker in ('criterion', 'alternative', 'falsifier', 'tradeoff'):
                    self.assertIn(marker, text)
                self.assertIn('subjective', text)

    def test_review_repair_is_bounded_and_observes_changed_result(self):
        for path in (REF / '05-execute.md', REF / '06-verify.md',
                     NODES / 'build' / 'guide.md', NODES / 'review' / 'guide.md'):
            with self.subTest(path=path):
                text = guide(path)
                for marker in ('weakness', 'bounded', 'repair', 'observation'):
                    self.assertIn(marker, text)
                self.assertIn('no-change', text)

    def test_quality_verdict_is_distinct_from_technical_validity(self):
        for path in (REF / '06-verify.md', NODES / 'test' / 'guide.md'):
            with self.subTest(path=path):
                text = guide(path)
                self.assertIn('technical validity', text)
                self.assertIn('perceived quality', text)
                self.assertIn('user-visible', text)

    def test_research_challenges_unknowns_and_checks_reuse_before_build(self):
        for path in (REF / '02-research.md', NODES / 'research' / 'guide.md'):
            with self.subTest(path=path):
                text = guide(path)
                for marker in ('unknown', 'contradict', 'source'):
                    self.assertIn(marker, text)
                self.assertTrue('reuse' in text or 'reusable' in text)
                self.assertTrue('permission' in text or 'privacy' in text)

    def test_design_and_build_get_working_slice_before_polish(self):
        for path in (REF / '04-design.md', REF / '05-execute.md',
                     NODES / 'design' / 'guide.md', NODES / 'build' / 'guide.md'):
            with self.subTest(path=path):
                text = guide(path)
                self.assertIn('first usable artifact', text)
                self.assertIn('polish', text)
                self.assertIn('check', text)

    def test_verification_requires_real_outcome_and_critical_review(self):
        for path in (REF / '06-verify.md', NODES / 'test' / 'guide.md',
                     NODES / 'review' / 'guide.md'):
            with self.subTest(path=path):
                text = guide(path)
                self.assertIn('actual', text)
                self.assertIn('criterion', text)
                self.assertIn('unverified', text)

    def test_close_never_substitutes_procedural_pass_for_user_outcome(self):
        text = guide(REF / '07-close.md')
        for marker in ('actual', 'unverified', 'user outcome'):
            self.assertIn(marker, text)

    def test_stage_check_repair_freeze_sequence_has_no_optional_polish_gate(self):
        text = guide(REF / '06-verify.md')
        sequence = ('staging artifact', 'core check', 'essential repair',
                    'all criteria pass', 'freeze exact final bytes', 'verify/close')
        line = next(line.lower() for line in text.splitlines()
                    if 'staging artifact →' in line)
        positions = [line.index(item) for item in sequence]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('optional polish is a separate task after closure', line)
        execute = guide(REF / '05-execute.md')
        self.assertLess(execute.index('first usable artifact'), execute.index('polish'))
        self.assertIn('optional polish after closure is a separate task', execute)
        self.assertNotIn('complete closure before optional polish', guide(REF.parent / 'SKILL.md'))

    def test_cross_domain_not_overfit_to_svg(self):
        paths = [REF / name for name in ('02-research.md', '04-design.md',
                 '05-execute.md', '06-verify.md', '07-close.md')]
        paths += [NODES / name / 'guide.md' for name in ('research', 'design',
                  'build', 'test', 'review')]
        for path in paths:
            with self.subTest(path=path):
                text = guide(path)
                self.assertNotIn('ironvein', text)
                self.assertNotIn('starter village', text)
                self.assertNotIn('svg map', text)


class ReleaseVersionConsistency(unittest.TestCase):
    def test_plugin_and_bundled_skill_versions_match_publication_docs(self):
        plugin = (ROOT / 'plugin.yaml').read_text(encoding='utf-8')
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        catalog = (ROOT / 'docs' / 'catalog-submission.md').read_text(encoding='utf-8')
        skill = (REF.parent / 'SKILL.md').read_text(encoding='utf-8')
        version = re.search(r'^version: (\S+)$', plugin, re.M).group(1)
        self.assertIn('| Plugin version | `%s` |' % version, readme)
        self.assertIn('version: "%s"' % version, catalog)
        self.assertIn('version: 5.1.0', skill)
        self.assertIn('| Bundled skill version | `5.1.0` |', readme)
        self.assertNotIn('version: 5.0.0', skill)


if __name__ == '__main__':
    unittest.main()

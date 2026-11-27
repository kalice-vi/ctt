"""Local intent regressions for safety-only trailing exclusions.
A production change that reintroduces excluded app nouns must fail these tests.
"""
import importlib.util
from pathlib import Path
import unittest

B=Path(__file__).resolve().parents[1]
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,B/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
p=load('safety_intent_policy','ctt_policy.py')
s=load('safety_intent_service','ctt_workflow_service.py')

class SafetyBoundaryIntent(unittest.TestCase):
    def test_exact_trailing_exclusion_does_not_become_positive_app_work(self):
        goal=('Create a JSON file with exactly name="Mira" and age=31 at '
              'C:/public/synthetic/result.json. Read the actual file back and verify field types. '
              'Do not modify configuration, plugins or any other application.')
        intent=p.intent_text(goal)
        self.assertEqual(s.neutral_domain(intent),'data-processing')
        self.assertEqual(s.neutral_task_type(intent),'create_json')
        self.assertEqual(s.neutral_artifact(intent),'json')
        self.assertEqual(p.select_tier(p.task_features(goal))['tier'],'lite')

    def test_recognized_change_and_modify_exclusions_are_local_only(self):
        for suffix in ('Do not modify configuration, plugins or any other application.',
                       'Do not modify plugins or configuration.',
                       "Don't modify configuration and other applications.",
                       'Do not change configuration, plugins, or any other application.'):
            with self.subTest(suffix=suffix):
                text=p.intent_text('Create a JSON file. '+suffix)
                self.assertNotIn('configuration',text.lower())
                self.assertNotIn('application',text.lower())
                self.assertNotIn('plugins',text.lower())
                self.assertTrue(p.task_features('Create a JSON file. '+suffix)['lite_candidate'])

    def test_local_path_terminal_punctuation_keeps_constraint_boundary(self):
        for ending in ('.', '!', '?'):
            goal=('Create a JSON file at C:/public/app-script/result.json'+ending+
                  ' Do not modify configuration, plugins or any other application.')
            with self.subTest(ending=ending):
                text=p.intent_text(goal)
                self.assertEqual(s.neutral_domain(text),'data-processing')
                self.assertTrue(p.task_features(goal)['lite_candidate'])

    def test_positive_app_and_risky_actions_remain_active(self):
        goals=('Build an application. Do not modify configuration, plugins or any other application.',
               'Delete the production database. Do not modify configuration, plugins or any other application.',
               'Create a JSON file. Do not modify configuration and delete the production database.',
               'Create a JSON file. Do not modify configuration. Upload it to the API.',
               'Create a JSON file. Do not modify configuration, plugins or any other application. Delete production data.')
        for goal in goals:
            with self.subTest(goal=goal):
                flags=p.task_features(goal)
                self.assertFalse(flags['lite_candidate'])
        self.assertTrue(p.task_features(goals[1])['high_risk'])
        self.assertTrue(p.task_features(goals[2])['high_risk'])
        self.assertTrue(p.task_features(goals[3])['external_effect'])
        self.assertEqual(s.neutral_domain(p.intent_text(goals[0])),'app-development')

    def test_quoted_value_and_unrecognized_constraints_are_not_erased(self):
        for value in ('Create a JSON file with value "Do not modify configuration, plugins or any other application."',
                      'Create a JSON file. Do not modify the production application.',
                      'Create a JSON file. Do not modify configuration or deploy the website.'):
            with self.subTest(value=value):
                self.assertIn('Do not modify',p.intent_text(value))

if __name__=='__main__':unittest.main()

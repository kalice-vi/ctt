"""Incidental path and explicit no-change boundaries must not classify work."""
import importlib.util
from pathlib import Path
import sys
import unittest
B = Path(__file__).resolve().parents[1]
def load(name):
    s = importlib.util.spec_from_file_location('intent_' + name, B / (name+'.py'))
    m = importlib.util.module_from_spec(s); sys.modules[s.name]=m; s.loader.exec_module(m); return m
policy=load('ctt_policy')
service=load('ctt_workflow_service')
class Intent(unittest.TestCase):
    def test_json_with_path_and_no_application_change_is_lite(self):
        text='Create a JSON file with name="Mira" and age=31 at '+ 'C:' + '/Users/'+'synthetic/app-research/script/result.json. Read the actual file back and check field types. Do not change configuration or any other application.'
        f=policy.task_features(text)
        self.assertTrue(f['lite_candidate']); self.assertFalse(f['multi_step'])
    def test_neutral_domain_does_not_read_path_or_negative_scope(self):
        text='Create a JSON file at '+ 'C:' + '/Users/'+'synthetic/app-research/script/result.json. Do not change any other application.'
        intent=policy.intent_text(text)
        self.assertEqual(service.neutral_domain(intent),'data-processing')
        self.assertEqual(service.neutral_task_type(intent),'create_json')
    def test_research_docs_not_json_transform_and_negative_upload_not_effect(self):
        text='Using public Python documentation, compare json.load and json.loads in a markdown note. Include source links. Do not upload local data or change configuration.'
        intent=policy.intent_text(text)
        self.assertFalse(policy.task_features(text)['external_effect'])
        self.assertEqual(service.neutral_domain(intent), 'research')
        self.assertEqual(service.neutral_task_type(intent), 'research')
        self.assertEqual(service.neutral_artifact(intent), 'document')

    def test_focused_docs_note_and_full_report_have_distinct_scale(self):
        self.assertEqual(service.neutral_scale('Compare documentation in a concise note.'), 'focused')
        self.assertEqual(service.neutral_scale('Build a comprehensive multi-source research report.'), 'extensive')

    def test_real_task_before_boundary_retains_risk(self):
        f=policy.task_features('Delete the production database. Do not change any other application.')
        self.assertTrue(f['high_risk']); self.assertFalse(f['lite_candidate'])
    def test_real_app_task_is_not_lite_even_with_json_output(self):
        f=policy.task_features('Build a Python app that exports JSON. Do not change any other application.')
        self.assertTrue(f['multi_step']); self.assertFalse(f['lite_candidate'])
if __name__=='__main__':unittest.main()

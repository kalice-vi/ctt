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

    def test_positive_code_revision_reaches_workflow_packet(self):
        # Regression: a genuine HTML/code revision must not enter a root
        # ten-family choice as undifferentiated general work.
        from tempfile import TemporaryDirectory
        cases = (
            'Improve the live interactive experience. Rebuild index.html and verify playback.',
            'Refine the existing JavaScript source and rebuild the offline HTML page.',
            'Modify the camera code, rebuild the HTML app and verify it in a browser.',
            'Read BRIEF.md in this checkout. Improve the live interactive experience in the target segment, rebuild index.html and verify actual behavior. Deliver source changes and NOTES.md.',
        )
        from importlib.util import spec_from_file_location, module_from_spec
        spec = spec_from_file_location('workflow_packet_test', B / 'skills/ctt/decisions/decision_call.py')
        dec = module_from_spec(spec)
        spec.loader.exec_module(dec)
        with TemporaryDirectory() as temp:
            instance = service.WorkflowService(bundle_root=B, data_root=temp)
            for goal in cases:
                with self.subTest(goal=goal):
                    state = {'goal': goal, 'workflow': {
                        'tier': 'standard', 'intake_revision': 1,
                        'intake_features': {'needs_research': True}}}
                    packet = instance._features(state, gate_id='root', revision='a' * 64)
                    self.assertEqual(packet['domain'], 'app-development')
                    self.assertEqual(packet['task_type'], 'build_app')
                    self.assertEqual(packet['artifact_type'], 'html')
                    clean, refusal = dec.sanitize_evidence(packet)
                    self.assertIsNone(refusal)
                    self.assertEqual(clean['domain'], 'app-development')
                    self.assertEqual(clean['task_type'], 'build_app')

    def test_code_words_in_quoted_or_creative_material_do_not_route_as_app(self):
        cases = (
            'Improve an image and write an HTML report about it.',
            'Refine the video storyboard and render animation frames.',
            'Write a document quoting "Rebuild index.html" as a request to reject.',
            'Research how to improve the UI; only write a comparison note.',
            'Do not rebuild index.html; only summarize the current page.',
            'Modify source data and export the result as CSV.',
            'Improve source citations for a research summary.',
            'Improve UI design for a pitch deck, deliver as PDF.',
            'Improve employee dress code for the handbook.',
            'Update the HTML lesson and teach students.',
            'Research ways to improve HTML accessibility; compare approaches only.',
            'Write a document quoting "Rebuild the website" as a request to reject.',
            'Do not update the application; only summarize it.',
            'Improve an image. Export an HTML report of the image.',
            'Draft an article about code and explain the result.',
            'Improve an image. Export an HTML report.',
            'Improve source data. Output HTML.',
            'Research HTML accessibility; improve code examples.',
        )
        for goal in cases:
            with self.subTest(goal=goal):
                intent = policy.intent_text(goal)
                self.assertNotEqual(service.neutral_domain(intent), 'app-development')
                self.assertNotEqual(service.neutral_task_type(intent), 'build_app')

    def test_mixed_constraints_keep_positive_code_revision(self):
        cases = (
            'Improve HTML code, do not upload it.',
            'Improve the HTML code and document the changes.',
        )
        for goal in cases:
            with self.subTest(goal=goal):
                intent = policy.intent_text(goal)
                self.assertEqual(service.neutral_domain(intent), 'app-development')
                self.assertEqual(service.neutral_task_type(intent), 'build_app')

    def test_specialized_code_tasks_keep_specialized_type(self):
        for goal, task in (
            ('Fix the JavaScript bug and update the UI', 'fix_app'),
            ('Refine the game code', 'design_game'),
            ('Integrate the API and update the application', 'integrate_api'),
        ):
            with self.subTest(goal=goal):
                self.assertEqual(service.neutral_task_type(policy.intent_text(goal)), task)

    def test_real_task_before_boundary_retains_risk(self):
        f=policy.task_features('Delete the production database. Do not change any other application.')
        self.assertTrue(f['high_risk']); self.assertFalse(f['lite_candidate'])
    def test_real_app_task_is_not_lite_even_with_json_output(self):
        f=policy.task_features('Build a Python app that exports JSON. Do not change any other application.')
        self.assertTrue(f['multi_step']); self.assertFalse(f['lite_candidate'])
if __name__=='__main__':unittest.main()

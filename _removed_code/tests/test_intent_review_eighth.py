"""Cross-domain RED cases from independent parser review; no niche shortcuts."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


frames = load('review_eighth_frames', 'ctt_intent_frames.py')
service = load('review_eighth_service', 'ctt_workflow_service.py')
policy = load('review_eighth_policy', 'ctt_policy.py')
helper = load('review_eighth_helper', 'skills/ctt/decisions/decision_call.py')


class ReviewEighth(unittest.TestCase):
    def packet(self, instance, goal):
        state = {'goal': goal, 'workflow': {'tier': 'controlled', 'intake_revision': 1,
                                           'intake_features': {'high_risk': True},
                                           'features': {'external_effect': True}}}
        packet = instance._features(state, gate_id='root', revision='a' * 64)
        clean, refusal = helper.sanitize_evidence(packet)
        self.assertIsNone(refusal)
        self.assertTrue(clean['high_risk'])
        self.assertTrue(clean['external_effect'])
        self.assertNotIn(goal, str(clean))
        self.assertEqual((clean['domain'], clean['task_type'], clean['artifact_type']),
                         service.classify_intent(goal))
        return clean

    def test_multiple_output_formats_abstain_in_direct_and_packet(self):
        cases = (
            'Create a PDF and CSV.', 'Convert CSV to JSON and XML.',
            'Generate JSON or CSV.', 'Write a report as PDF or DOCX.',
            'Export the input CSV to PDF and HTML.',
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal in cases:
                with self.subTest(goal=goal):
                    self.assertEqual(frames.parse(goal).status, 'ambiguous')
                    self.assertEqual(frames.classify(goal), ('general', 'general', 'none'))
                    packet = self.packet(instance, goal)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                                     ('general', 'general', 'none'))

    def test_unsupported_output_formats_abstain_in_direct_and_packet(self):
        cases = (
            'Convert CSV to EPUB.', 'Convert CSV to JSON and EPUB.',
            'Write a report as PDF or EPUB.', 'Create an EPUB.',
            'Export records as EPUB.', 'Generate an EPUB or JSON.',
            'Save the records in DOCX.', 'Convert JSON to XML.',
            'Convert CSV to Parquet.', 'Export records as YAML.',
            'Convert CSV to AVIF.', 'Export records in TOML.',
            'Write a note about the website; deliver it in DOCX.',
            'Convert CSV to randomfmt.',
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal in cases:
                with self.subTest(goal=goal):
                    self.assertNotEqual(frames.parse(goal).status, 'resolved')
                    self.assertEqual(frames.classify(goal), ('general', 'general', 'none'))
                    packet = self.packet(instance, goal)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                                     ('general', 'general', 'none'))

    def test_unknown_input_format_is_not_a_second_output(self):
        goal = 'Convert EPUB to JSON.'
        self.assertEqual(frames.parse(goal).status, 'resolved')
        self.assertEqual(frames.classify(goal)[-1], 'json')

    def test_single_input_to_single_output_remains_resolved(self):
        cases = (
            ('Convert CSV records into JSON.', ('data-processing', 'transform_data', 'json')),
            ('Write a policy; export the records in JSON to CSV.', ('documents', 'create_document', 'csv')),
            ('Create a JSON file from CSV records.', ('data-processing', 'transform_data', 'json')),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, expected in cases:
                with self.subTest(goal=goal):
                    self.assertEqual(frames.parse(goal).status, 'resolved')
                    self.assertEqual(frames.classify(goal), expected)
                    packet = self.packet(instance, goal)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']), expected)

    def test_explicit_document_head_outranks_incidental_software_noun(self):
        cases = ('Write a legal contract for API integration.',
                 'Write a memorandum about API integration.',
                 'Draft an agreement for website development.',
                 'Write a specification about app security.')
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal in cases:
                with self.subTest(goal=goal):
                    self.assertEqual(frames.classify(goal), ('documents', 'create_document', 'document'))
                    packet = self.packet(instance, goal)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                                     ('documents', 'create_document', 'document'))
        self.assertEqual(frames.classify('Implement the API in app.py.'),
                         ('app-development', 'integrate_api', 'python-script'))

    def test_mixed_never_conjunction_abstains_without_losing_separated_work(self):
        goal = 'Never upload customer data and update checkout.html.'
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            self.assertEqual(frames.parse(goal).status, 'ambiguous')
            self.assertEqual(frames.classify(goal), ('general', 'general', 'none'))
            packet = self.packet(instance, goal)
            self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                             ('general', 'general', 'none'))
        self.assertEqual(frames.classify('Never upload customer data; update checkout.html.'),
                         ('app-development', 'build_app', 'html'))
        self.assertEqual(frames.classify('Do not upload anything and improve HTML accessibility.'),
                         ('app-development', 'build_app', 'html'))

    def test_policy_redacts_posix_unc_and_windows_paths_with_boundaries(self):
        paths = ('/' + 'home/synthetic/secret_config.py',
                 r'\\synthetic-server\private\secret_config.py',
                 'C:/synthetic/secret_config.py')
        for path in paths:
            with self.subTest(path=path):
                source = 'Update the service at ' + path + '. Do not upload local data.'
                sanitized = policy.intent_text(source)
                self.assertNotIn('secret_config.py', sanitized)
                self.assertNotIn(path, sanitized)
                self.assertIn('[local artifact].', sanitized)
                self.assertNotIn('Do not upload', sanitized)
                self.assertIn('Update the service', sanitized)

    def test_policy_keeps_url_scheme_and_research_signal_distinct_from_paths(self):
        goal = 'Check https://example.org/latest alongside /' + 'home/synthetic/private.py.'
        sanitized = policy.intent_text(goal)
        self.assertIn('https://example.org/latest', sanitized)
        self.assertNotIn('/' + 'home/synthetic/private.py', sanitized)
        self.assertTrue(policy.task_features(goal)['needs_research'])

    def test_compatibility_events_do_not_leak_sensitive_path_basename(self):
        for path in ('/' + 'home/synthetic/secret_config.py',
                     r'\\synthetic-server\private\secret_config.py',
                     'C:/synthetic/secret_config.py'):
            with self.subTest(path=path):
                result = frames.events('Update ' + path + '.')
                self.assertTrue(result)
                self.assertNotIn('secret_config.py', str(result))
                self.assertNotIn('synthetic', str(result))
        self.assertEqual(frames.events('Write a policy.')[0].object, 'documents')

    def test_sibling_module_origin_is_validated(self):
        fake = types.ModuleType('ctt_intent_frames')
        fake.__file__ = '/outside/ctt_intent_frames.py'
        fake.classify = lambda _: ('marketing', 'marketing', 'other')
        old = sys.modules.get('ctt_intent_frames')
        try:
            sys.modules['ctt_intent_frames'] = fake
            self.assertEqual(service.classify_intent('Write a policy.'),
                             ('documents', 'create_document', 'document'))
            self.assertIsNot(sys.modules.get('ctt_intent_frames'), fake)
        finally:
            if old is None:
                sys.modules.pop('ctt_intent_frames', None)
            else:
                sys.modules['ctt_intent_frames'] = old


if __name__ == '__main__':
    unittest.main()

"""User-visible semantic roles across unrelated tasks; no benchmark fixtures."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

frames = load('relation_contract_frames', 'ctt_intent_frames.py')
service = load('relation_contract_service', 'ctt_workflow_service.py')
policy = load('relation_contract_policy', 'ctt_policy.py')

class IntentRelationsContract(unittest.TestCase):
    def test_explicit_producer_output_owns_artifact_not_subject_noun(self):
        cases = (
            ('Create a PDF.', ('documents', 'create_document', 'document')),
            ('Generate a PDF file.', ('documents', 'create_document', 'document')),
            ('Write a report in JSON.', ('documents', 'create_document', 'json')),
            ('Export records in JSON.', ('data-processing', 'transform_data', 'json')),
            ('Convert CSV to JSON.', ('data-processing', 'transform_data', 'json')),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, expected in cases:
                with self.subTest(goal=goal):
                    self.assertEqual(frames.classify(goal), expected)
                    packet = instance._features({'goal': goal, 'workflow': {'tier':'standard', 'intake_revision':1}}, gate_id='root', revision='a'*64)
                    self.assertEqual((packet['domain'],packet['task_type'],packet['artifact_type']), expected)

    def test_quoted_or_explanatory_conversion_is_content_not_destination(self):
        cases = (
            ('Write a document quoting "Convert CSV to XML".', 'document'),
            ('Write a report explaining how to convert CSV to XML.', 'report'),
        )
        for goal, artifact in cases:
            with self.subTest(goal=goal):
                self.assertEqual(frames.classify(goal), ('documents','create_document',artifact))
                self.assertEqual(frames.parse(goal).status, 'resolved')

    def test_relative_local_paths_are_not_exposed_by_policy_text(self):
        for path in ('docs/secret_config.py', './team/private_ledger.xlsx', '../secrets/client.json'):
            with self.subTest(path=path):
                text = policy.intent_text('Update the service at ' + path + '. Check https://example.org/latest.')
                self.assertNotIn(path, text)
                self.assertIn('[local artifact].', text)
                self.assertIn('https://example.org/latest', text)

    def test_unknown_named_destinations_do_not_silently_select_input(self):
        for goal in ('Convert records to randomfmt.', 'Export records as randomfmt.'):
            with self.subTest(goal=goal):
                self.assertNotEqual(frames.parse(goal).status, 'resolved')
                self.assertEqual(frames.classify(goal), ('general','general','none'))

    def test_unsupported_extensions_and_named_format_outputs_abstain(self):
        for goal in ('Create an ODS spreadsheet.', 'Create a WebM video.',
                     'Write a report as XLS.', 'Write a report in Markdown.'):
            with self.subTest(goal=goal):
                self.assertEqual(frames.parse(goal).status, 'unsupported')
                self.assertEqual(frames.parse(goal).reason_codes, ('unsupported_output_format',))

    def test_recipients_languages_and_storage_paths_are_not_formats(self):
        cases = (
            ('Create a note in the handbook.', ('documents','create_document','document')),
            ('Draft a summary to the team.', ('general','general','none')),
            ('Save a report in docs/team_report.md.', ('documents','create_document','report')),
        )
        for goal, expected in cases:
            with self.subTest(goal=goal):
                self.assertEqual(frames.parse(goal).status, 'resolved')
                self.assertEqual(frames.classify(goal), expected)
        # Without a language/format discriminator, do not pretend "French" is
        # a known output encoding; abstention is safer than a false artifact.
        self.assertNotEqual(frames.parse('Write a report in French.').status, 'resolved')

    def test_unresolved_intent_returns_advice_without_auto_selecting_singleton(self):
        class Registry:
            def __init__(self, state): self.state = state
            def get(self, mission_id): return self.state
            def checkpoint(self, *args): raise AssertionError('must not mutate state')
        class Catalog:
            def menu(self, *args): return {'gate_id':'root', 'tier':'standard', 'choices':[{'id':'general', 'eligible':True}], 'revision':'x', 'fingerprint':'y'}
            def choice_options(self, menu): return {'general':'fallback'}
            def choose(self, *args): raise AssertionError('must not auto-select a fallback')
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            instance.catalog = Catalog()
            for goal in ('Write a report as XLS.', 'Never upload records and update checkout.html',
                         'Do not upload the client ledger.', 'Do not change anything.',
                         'Do not convert CSV to JSON.'):
                with self.subTest(goal=goal):
                    state = {'mission_id':'m-test', 'goal':goal,
                             'pyramid':{'required':True,'gate_id':'root'},
                             'workflow':{'tier':'standard','intake_revision':1}}
                    instance.r = Registry(state)
                    result = instance.select(state)
                    self.assertTrue(result['needs_review'])
                    self.assertFalse(result['selected'])
                    self.assertEqual(result['suggested_choice'], 'general')
                    self.assertIn('main model', result['next'])

    def test_negative_only_is_not_a_workflow_request(self):
        cases = ('Do not upload the client ledger.',
                 'Do not change anything.',
                 'Do not convert CSV to JSON.')
        for goal in cases:
            with self.subTest(goal=goal):
                parsed = frames.parse(goal)
                self.assertNotEqual(parsed.status, 'resolved')
                self.assertEqual(parsed.reason_codes, ('no_affirmative_directive',))
                self.assertEqual(frames.classify(parsed), ('general','general','none'))
        self.assertEqual(frames.parse('Do not upload the client ledger; write a report.').status, 'resolved')

if __name__ == '__main__':
    unittest.main()

"""General output-ownership regressions on direct and packet boundaries."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ctt_intent_frames as frames
import ctt_workflow_service as service


class UnlabeledOutputs(unittest.TestCase):
    def test_named_unlabeled_format_in_producer_noun_abstains(self):
        # Production bug: a named format adjective is dropped, yet resolved.
        for goal in (
            'Create a HEIC image.', 'Create a TIFF image.',
            'Generate a FLAC audio file.', 'Render a MOV video.',
            'Make a BMP graphic.', 'Create a ZIP archive.',
            'Create a WebP image.', 'Generate a "HEIC" image.',
            'Convert CSV to "WebP".', 'Export records as `WebP`.',
            'Convert CSV to "randomfmt".', 'Generate a "randomfmt" image.',
        ):
            with self.subTest(goal=goal), tempfile.TemporaryDirectory() as folder:
                result = frames.parse(goal)
                self.assertEqual(result.status, 'unsupported')
                self.assertEqual(result.reason_codes, ('unsupported_output_format',))
                self.assertEqual(frames.classify(goal), ('general', 'general', 'none'))
                instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
                packet = instance._features({'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}}, gate_id='root', revision='a'*64)
                self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']), ('general', 'general', 'none'))

    def test_distinct_outputs_without_repeated_verb_abstain(self):
        # Production bug: comma-coordinated or mixed known/unknown lists
        # silently choose a single requested result.
        for goal in (
            'Create a PDF, and a CSV.', 'Export both JSON and HEIC.',
            'Create a JSON and a CSV file.',
            'Export JSON or WebP.', 'Create a WebP image and a CSV.',
        ):
            with self.subTest(goal=goal), tempfile.TemporaryDirectory() as folder:
                self.assertNotEqual(frames.parse(goal).status, 'resolved')
                self.assertEqual(frames.classify(goal), ('general', 'general', 'none'))
                instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
                packet = instance._features({'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}}, gate_id='root', revision='a'*64)
                self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']), ('general', 'general', 'none'))

    def test_coordinated_producers_do_not_drop_a_deliverable(self):
        for goal in ('Create a JSON summary and a CSV appendix.',
                     'Build a data-cleaning script and write a PDF deployment guide.',
                     'Build a data-cleaning script and write a guide.'):
            with self.subTest(goal=goal), tempfile.TemporaryDirectory() as folder:
                result = frames.parse(goal)
                self.assertEqual(result.status, 'ambiguous')
                self.assertEqual(result.reason_codes, ('multiple_outputs',))
                self.assertEqual(frames.classify(result), ('general', 'general', 'none'))
                packet = service.WorkflowService(bundle_root=ROOT, data_root=folder)._features(
                    {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}},
                    gate_id='root', revision='a'*64)
                self.assertEqual((packet['domain'],packet['task_type'],packet['artifact_type']),
                                 ('general','general','none'))

    def test_coordinated_prohibitions_do_not_turn_into_permission(self):
        goal = 'Do not upload local data or change configuration, and create a report.'
        result = frames.parse(goal)
        self.assertEqual(result.status, 'resolved')
        self.assertEqual([(f.action, f.polarity) for f in result.frames],
                         [('upload', 'prohibited'), ('change', 'prohibited'), ('create', 'affirmative')])
        self.assertEqual(frames.classify(result), ('documents','create_document','report'))

    def test_unknown_acronym_format_in_output_adjective_abstains(self):
        goal = 'Create a DICOM image of a product.'
        result = frames.parse(goal)
        self.assertEqual(result.status, 'unsupported')
        self.assertEqual(result.reason_codes, ('unsupported_output_format',))
        self.assertEqual(frames.classify(result), ('general','general','none'))
        self.assertEqual(frames.classify('Convert DICOM to JSON.'),
                         ('data-processing','transform_data','json'))
        self.assertEqual(frames.classify('Write a report about DICOM images.'),
                         ('documents','create_document','report'))

    def test_explicit_but_separates_prohibition_from_requested_work(self):
        # Contrast is not an ambiguous coordination; never infer that the
        # prohibition applies to the following affirmative action.
        goal = 'Do not convert CSV to JSON but write a report.'
        result = frames.parse(goal)
        self.assertEqual(result.status, 'resolved')
        self.assertEqual([(f.action, f.polarity) for f in result.frames],
                         [('convert', 'prohibited'), ('write', 'affirmative')])
        self.assertEqual(frames.classify(goal), ('documents', 'create_document', 'report'))

    def test_input_format_and_subject_nouns_are_not_requested_outputs(self):
        for goal, expected in (
            ('Convert HEIC to JSON.', ('data-processing', 'transform_data', 'json')),
            ('Write a report about a ZIP archive.', ('documents', 'create_document', 'report')),
            ('Convert WebP to JSON.', ('data-processing', 'transform_data', 'json')),
            ('Write a report quoting "WebP".', ('documents', 'create_document', 'report')),
            ('Export records as "JSON".', ('data-processing', 'transform_data', 'json')),
        ):
            with self.subTest(goal=goal):
                self.assertEqual(frames.classify(goal), expected)


if __name__ == '__main__':
    unittest.main()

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

    def test_coordinated_negation_with_comma_and_implicit_scope(self):
        for goal, expected in (
            ('Do not upload local data and change configuration.',
             [('upload', 'prohibited'), ('change', 'prohibited')]),
            ('Do not upload local data and change configuration, and create a report.',
             [('upload', 'prohibited'), ('change', 'prohibited'), ('create', 'affirmative')]),
            ('Do not convert CSV to JSON, and write a report.',
             [('convert', 'prohibited'), ('write', 'affirmative')]),
        ):
            with self.subTest(goal=goal):
                result = frames.parse(goal)
                self.assertEqual([(f.action, f.polarity) for f in result.frames], expected)
                self.assertEqual(result.status, 'resolved' if expected[-1][-1] == 'affirmative' else 'unsupported')
        self.assertEqual(frames.classify('Do not convert CSV to JSON, and write a report.'),
                         ('documents', 'create_document', 'report'))
        # An unseparated conjunction of side-effecting actions inherits the
        # same prohibition; the order of the verbs must not change permission.
        for goal, actions in (
            ('Do not change configuration and upload client records.',
             ('change', 'upload')),
            ('Do not upload client records and change configuration.',
             ('upload', 'change')),
            ('Do not modify configuration and publish client records.',
             ('modify', 'publish')),
        ):
            with self.subTest(shared_prohibition=goal):
                result = frames.parse(goal)
                self.assertNotEqual(result.status, 'resolved')
                self.assertTrue(all(f.polarity == 'prohibited' for f in result.frames))
                self.assertEqual(tuple(f.action for f in result.frames), actions)
        # When coordination is not separated by a clear clause boundary,
        # neither a dangerous verb nor its side effects may be inferred as permission.
        for goal in ('Do not modify configuration and delete production data.',
                     'Do not upload data and delete production records.'):
            with self.subTest(unsafe=goal):
                result = frames.parse(goal)
                self.assertNotEqual(result.status, 'resolved')
                self.assertEqual(frames.classify(result), ('general', 'general', 'none'))

    def test_opaque_named_output_does_not_resolve_to_none_or_text(self):
        for goal in ('Create a XYZ123 graphic.', 'Create `XYZ123` graphic.',
                     'Generate x纪要 image.', 'Create a randomfmt text file.'):
            with self.subTest(goal=goal):
                result = frames.parse(goal)
                self.assertEqual(result.status, 'unsupported')
                self.assertEqual(result.reason_codes, ('unsupported_output_format',))
                self.assertEqual(frames.classify(result), ('general', 'general', 'none'))
        for goal in ('Write a report about XYZ123 graphics.',
                     'Convert XYZ123 to JSON.', 'Create a plain text file.',
                     'Create a blue image.', 'Create a 3D graphic.'):
            with self.subTest(positive=goal):
                self.assertEqual(frames.parse(goal).status, 'resolved')

    def test_text_path_is_output_when_owned_by_write(self):
        self.assertEqual(frames.classify('Write the summary to ./out/summary.txt.'),
                         ('documents', 'create_document', 'text'))
        self.assertEqual(frames.classify('Write a report from ./in/source.txt.'),
                         ('documents', 'create_document', 'report'))

    def test_shared_negation_does_not_grant_work_authority(self):
        goal = 'Do not change configuration and upload client records.'
        result = frames.parse(goal)
        self.assertEqual([frame.polarity for frame in result.frames], ['prohibited', 'prohibited'])
        self.assertEqual(result.status, 'unsupported')
        self.assertEqual(frames.classify(result), ('general', 'general', 'none'))

    def test_additive_outputs_are_work_not_selection_ambiguity(self):
        # A single routing label is not a limit on requested deliverables.
        cases = (
            'Write a report and generate a CSV file.',
            'Create a document, then update checkout.html.',
            'Write a document. Export JSON records as CSV.',
        )
        for goal in cases:
            with self.subTest(goal=goal), tempfile.TemporaryDirectory() as folder:
                result = frames.parse(goal)
                self.assertEqual(result.status, 'resolved')
                self.assertGreaterEqual(len([frame for frame in result.frames
                                             if frame.polarity == 'affirmative']), 2)
                packet = service.WorkflowService(bundle_root=ROOT, data_root=folder)._features(
                    {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}},
                    gate_id='root', revision='a' * 64)
                self.assertTrue(packet['multi_step'])
                self.assertIn(packet['domain'], service.LOCAL_ENUMS['domain'])
                self.assertFalse(packet['ambiguous'])

    def test_auxiliary_and_same_result_controls_remain_resolvable(self):
        cases = (
            ('Improve HTML and write a presentation about the changes.',
             ('app-development', 'build_app', 'html')),
            ('Write a document; export the result as CSV.',
             ('documents', 'create_document', 'csv')),
            ('Do not upload data but write a report.',
             ('documents', 'create_document', 'report')),
            ('Do not upload data; write a report.',
             ('documents', 'create_document', 'report')),
            ('Convert source CSV to JSON.',
             ('data-processing', 'transform_data', 'json')),
        )
        for goal, expected in cases:
            with self.subTest(goal=goal):
                self.assertEqual(frames.classify(goal), expected)
                self.assertEqual(frames.parse(goal).status, 'resolved')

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

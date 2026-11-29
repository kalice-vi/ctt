"""Independent-review counterexamples for action-scoped workflow features."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

policy = load('active_intent_policy', 'ctt_policy.py')
service = load('active_intent_service', 'ctt_workflow_service.py')
helper = load('active_intent_helper', 'skills/ctt/decisions/decision_call.py')

class ActionScopedFeatures(unittest.TestCase):
    def test_counterexamples_are_not_software_revisions(self):
        cases = (
            ('Improve the postal code accuracy in the address dataset.', 'data-processing'),
            ('Improve source data and export HTML.', 'data-processing'),
            ('Please do not improve HTML; summarize accessibility instead.', 'general'),
            ('Research ways to improve the application; compare options only.', 'research'),
            ('Investigate how to improve HTML accessibility; deliver a research note.', 'research'),
            ('Write a document quoting “Rebuild the website” as a request to reject.', 'documents'),
            ('Write a document quoting `Rebuild the website` as a request to reject.', 'documents'),
            ('Only write a document.', 'documents'),
            ('Only compare sources.', 'research'),
        )
        for goal, expected in cases:
            with self.subTest(goal=goal):
                text = policy.intent_text(goal)
                self.assertEqual(service.neutral_domain(text), expected)
                self.assertNotEqual(service.neutral_task_type(text), 'build_app')

    def test_positive_software_edits_and_specialized_tasks(self):
        cases = (
            ('Rebuild index.html and verify playback.', 'build_app'),
            ('Update "index.html" and verify the page.', 'build_app'),
            ('Do not upload anything and improve HTML accessibility.', 'build_app'),
            ('Improve the HTML code and document the changes.', 'build_app'),
            ('Refine the JavaScript code and write a lesson about the changes.', 'build_app'),
            ('Improve HTML and do not add game mechanics or API integration.', 'build_app'),
            ('Improve HTML and explain the bug; do not fix it.', 'build_app'),
            ('Fix the JavaScript bug and update the UI.', 'fix_app'),
            ('Refine the game code.', 'design_game'),
            ('Integrate the API and update the application.', 'integrate_api'),
        )
        for goal, expected in cases:
            with self.subTest(goal=goal):
                text = policy.intent_text(goal)
                self.assertEqual(service.neutral_domain(text), 'app-development')
                self.assertEqual(service.neutral_task_type(text), expected)

    def test_second_review_exact_packet_counterexamples(self):
        cases = (
            ('Improve the application form for a school admission document.', 'documents', 'create_document', 'document'),
            ('Update the code of conduct in the employee policy.', 'documents', 'create_document', 'document'),
            ('Update the HTML accessibility lesson and teach students.', 'education', 'teach', 'html'),
            ("Write a document quoting 'Rebuild the website' as a request to reject.", 'documents', 'create_document', 'document'),
            ('Write a document containing the example: Rebuild "index.html".', 'documents', 'create_document', 'document'),
            ('Do not rebuild index.html and update app.js; only write a document.', 'documents', 'create_document', 'document'),
            ('Do not upload anything, improve HTML accessibility locally.', 'app-development', 'build_app', 'html'),
            ('Do not upload anything and then improve HTML accessibility locally.', 'app-development', 'build_app', 'html'),
            ('Update `index.html` and verify playback.', 'app-development', 'build_app', 'html'),
            ('Improve HTML and write a presentation about the changes.', 'app-development', 'build_app', 'html'),
            ('Improve HTML. Explain game theory in a document.', 'app-development', 'build_app', 'html'),
            ('Improve HTML and write a document about API pricing; do not integrate anything.', 'app-development', 'build_app', 'html'),
            ('Debug the app.js playback regression and update HTML.', 'app-development', 'fix_app', 'html'),
            ('Do not rebuild index.html; only write a document.', 'documents', 'create_document', 'document'),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, domain, task, artifact in cases:
                with self.subTest(goal=goal):
                    state = {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}}
                    packet = instance._features(state, gate_id='root', revision='a' * 64)
                    clean, refusal = helper.sanitize_evidence(packet)
                    self.assertIsNone(refusal)
                    self.assertEqual((clean['domain'], clean['task_type'], clean['artifact_type']),
                                     (domain, task, artifact))

    def test_third_review_event_and_artifact_counterexamples(self):
        cases = (
            ("Update 'index.html' and verify playback.", 'app-development', 'build_app', 'html'),
            ('Do not delete records, but update index.html.', 'app-development', 'build_app', 'html'),
            ('Do not upload anything and improve HTML or update app.js.', 'general', 'general', 'none'),
            ('Write a research note explaining how to improve HTML accessibility; do not edit any files.', 'research', 'research', 'document'),
            ('Write a document with this sample instruction: Update `index.html`.', 'documents', 'create_document', 'document'),
            ('Update the HTML curriculum and teach students.', 'education', 'teach', 'html'),
            ('Update the UI design for a printed poster; deliver a document.', 'creative', 'creative', 'document'),
            ('Write a document and export the results as `CSV`.', 'documents', 'create_document', 'csv'),
            ('Do not upload anything\nUpdate index.html.', 'app-development', 'build_app', 'html'),
            ('Fix the audio clipping and deliver an audio asset.', 'creative', 'creative', 'other'),
            ('Research how to improve the film; only deliver a report.', 'research', 'research', 'report'),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, domain, task, artifact in cases:
                with self.subTest(goal=goal):
                    state = {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}}
                    packet = instance._features(state, gate_id='root', revision='a' * 64)
                    clean, refusal = helper.sanitize_evidence(packet)
                    self.assertIsNone(refusal)
                    self.assertEqual((clean['domain'], clean['task_type'], clean['artifact_type']),
                                     (domain, task, artifact))

    def test_specialized_api_and_output_remain_action_bound(self):
        cases = (
            ('Integrate the API and update the application.', 'app-development', 'integrate_api', 'app'),
            ('Build a Python app that exports JSON.', 'app-development', 'build_app', 'app'),
            ('Create a CSV report from the dataset.', 'data-processing', 'transform_data', 'csv'),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, domain, task, artifact in cases:
                with self.subTest(goal=goal):
                    state = {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}}
                    packet = instance._features(state, gate_id='root', revision='a' * 64)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                                     (domain, task, artifact))

    def test_fourth_review_cross_domain_scope_and_output(self):
        cases = (
            ('Write a training document with this example:\nUpdate dashboard.html.', 'documents', 'create_document', 'document'),
            ('Write a document quoting "Update dashboard.html; rebuild chart.js" as an example.', 'documents', 'create_document', 'document'),
            ('Reconcile the payroll ledger and deliver a spreadsheet.', 'accounting', 'reconcile', 'spreadsheet'),
            ('Design a marketing campaign for a bakery and deliver a document.', 'marketing', 'marketing', 'document'),
            ('Create an operations runbook and deliver a document.', 'operations', 'automate', 'document'),
            ('Integrate the API.', 'app-development', 'integrate_api', 'api'),
            ('Create a grant application letter; deliver a document.', 'documents', 'create_document', 'document'),
            ('Update the museum brochure about the website; deliver a PDF.', 'documents', 'create_document', 'document'),
            ('Update the knitting pattern for an app-themed scarf; deliver a document.', 'creative', 'creative', 'document'),
            ('Write a document. Export the JSON records as CSV.', 'documents', 'create_document', 'csv'),
            ('Convert JSON records to CSV.', 'data-processing', 'transform_data', 'csv'),
            ('Do not remove photos and update gallery.html; write a document.', 'documents', 'create_document', 'document'),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, domain, task, artifact in cases:
                with self.subTest(goal=goal):
                    state = {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}}
                    packet = instance._features(state, gate_id='root', revision='a' * 64)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                                     (domain, task, artifact))

    def test_architecture_revision_cross_domain_and_scope_red(self):
        cases = (
            ('Design an email campaign for a florist; deliver a document.', 'marketing', 'marketing', 'document'),
            ('Update the incident response runbook; deliver a document.', 'operations', 'automate', 'document'),
            ('Reconcile receivables and payables; deliver a spreadsheet.', 'accounting', 'reconcile', 'spreadsheet'),
            ('Update a lesson about marketing campaign metrics; deliver a document.', 'education', 'teach', 'document'),
            ('Create a storyboard for a marketing campaign; deliver a document.', 'creative', 'creative', 'document'),
            ('Create a vocabulary quiz; deliver a document.', 'education', 'teach', 'document'),
            ('Write a poem about winter; deliver a text file.', 'creative', 'creative', 'text'),
            ('Build a Python script to validate addresses.', 'app-development', 'build_app', 'python-script'),
            ('Write a document with an example budget; update checkout.html.', 'app-development', 'build_app', 'html'),
            ('Write a document quoting the phrase. Update "booking.html".', 'app-development', 'build_app', 'html'),
            ('Never upload customer data and update checkout.html; write a document.', 'documents', 'create_document', 'document'),
            ('Do not update checkout.html, but please create a JSON file.', 'data-processing', 'create_json', 'json'),
            ('Create a document, then update checkout.html.', 'app-development', 'build_app', 'html'),
            ('Convert CSV records into a JSON file.', 'data-processing', 'transform_data', 'json'),
            ('Convert JSON records to `CSV`.', 'data-processing', 'transform_data', 'csv'),
            ('Write a document; export the CSV input to an Excel workbook.', 'documents', 'create_document', 'spreadsheet'),
            ('Write a document; save JSON records in CSV format.', 'documents', 'create_document', 'csv'),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, domain, task, artifact in cases:
                with self.subTest(goal=goal):
                    state = {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}}
                    packet = instance._features(state, gate_id='root', revision='a' * 64)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                                     (domain, task, artifact))

    def test_direct_labels_equal_packet_labels(self):
        cases = ('Integrate the API.', 'Reconcile the payroll ledger.',
                 'Write a document quoting "Update dashboard.html".',
                 'Rebuild index.html and verify playback.')
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal in cases:
                with self.subTest(goal=goal):
                    text = policy.intent_text(goal)
                    packet = instance._features({'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}},
                                                gate_id='root', revision='a'*64)
                    self.assertEqual((service.neutral_domain(text), service.neutral_task_type(text),
                                      service.neutral_artifact(text)),
                                     (packet['domain'], packet['task_type'], packet['artifact_type']))

    def test_fifth_review_unseen_examples_are_action_scoped(self):
        # Catch quoted/example payloads becoming work, code targets losing to
        # incidental domain nouns, and output destinations losing to inputs.
        cases = (
            ('Write a document containing the example: Update alpha.html; rebuild beta.js.',
             'documents', 'create_document', 'document'),
            ("Don't upload anything. Update 'portal.html'.",
             'app-development', 'build_app', 'html'),
            ('Fix the image loader in app.js.',
             'app-development', 'fix_app', 'app'),
            ('Update the email validation in app.js.',
             'app-development', 'build_app', 'app'),
            ('Update the website launch brochure; deliver a document.',
             'documents', 'create_document', 'document'),
            ('Write a document; deliver an Excel workbook from CSV records.',
             'documents', 'create_document', 'spreadsheet'),
            ('Write a document; export JSON records to CSV with examples in HTML.',
             'documents', 'create_document', 'csv'),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, domain, task, artifact in cases:
                with self.subTest(goal=goal):
                    state = {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}}
                    packet = instance._features(state, gate_id='root', revision='a' * 64)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                                     (domain, task, artifact))

    def test_sixth_review_new_packet_cross_domain_failures(self):
        # A code target beats descriptive nouns, while example scenarios and
        # attached files/formats do not become the requested deliverable.
        cases = (
            ('Update the vocabulary cache in lexicon.py.',
             'app-development', 'build_app', 'python-script'),
            ('Update the backend with a research report attached.',
             'app-development', 'build_app', 'app'),
            ('Write a handbook explaining the procedure: first compare invoices, then build a banking app as a hypothetical exercise.',
             'documents', 'create_document', 'document'),
            ('Write a handbook with this example: Create a vocabulary quiz; update kiosk.ts.',
             'documents', 'create_document', 'document'),
            ('Write a policy; export the result as PDF with documentation in HTML.',
             'documents', 'create_document', 'document'),
            ('Write a policy; deliver CSV.',
             'documents', 'create_document', 'csv'),
            ('Update the museum brochure at C:/public/synthetic/archive.js.',
             'documents', 'create_document', 'document'),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, domain, task, artifact in cases:
                with self.subTest(goal=goal):
                    packet = instance._features(
                        {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}},
                        gate_id='root', revision='a' * 64)
                    self.assertEqual((packet['domain'], packet['task_type'], packet['artifact_type']),
                                     (domain, task, artifact))

    def test_seventh_review_target_scope_and_output_roles(self):
        # The head target and the delivered output outrank explanatory or
        # source-format nouns; scope must not erase later independent work.
        cases = (
            ('Write a handbook explaining escalation; then update incident.py.',
             'app-development', 'build_app', 'python-script'),
            ('Write a document; export the records in JSON to CSV.',
             'documents', 'create_document', 'csv'),
            ('Write a document; convert the input in CSV into JSON.',
             'documents', 'create_document', 'json'),
            ('Write a document; export records with timestamps to CSV.',
             'documents', 'create_document', 'csv'),
            ('Update the payroll reconciliation script at C:/public/synthetic/payroll.py.',
             'app-development', 'build_app', 'python-script'),
            ('Update the inventory dashboard at inventory.ts.',
             'app-development', 'build_app', 'app'),
            ('Update the policy document in C:/public/synthetic/archive.js.',
             'documents', 'create_document', 'document'),
            ('Update the storyboard in C:/public/synthetic/archive.js.',
             'creative', 'creative', 'none'),
            ('Update the newsletter application.',
             'app-development', 'build_app', 'app'),
            ('Update the payroll application.',
             'app-development', 'build_app', 'app'),
            ('Update the lesson scheduling application.',
             'app-development', 'build_app', 'app'),
            ('Write a handbook containing this example: Update sample.py; rebuild demo.ts.',
             'documents', 'create_document', 'document'),
            ('Create a CSV file from JSON records.',
             'data-processing', 'transform_data', 'csv'),
            ('Do not change configuration and then update scheduler.py.',
             'app-development', 'build_app', 'python-script'),
            ('Write a document; deliver a file.',
             'documents', 'create_document', 'document'),
        )
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            for goal, domain, task, artifact in cases:
                with self.subTest(goal=goal):
                    packet = instance._features(
                        {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}},
                        gate_id='root', revision='a' * 64)
                    actual = (packet['domain'], packet['task_type'], packet['artifact_type'])
                    self.assertEqual(actual, (domain, task, artifact))
                    self.assertEqual((service.neutral_domain(goal), service.neutral_task_type(goal),
                                      service.neutral_artifact(goal)), actual)

    def test_raw_local_code_path_keeps_safe_type_without_leaking_path(self):
        # The packet must agree with raw direct helpers even after local-path
        # redaction; only fixed labels may leave the host.
        goal = 'Update C:/public/synthetic/portal.html.'
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            packet = instance._features(
                {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1}},
                gate_id='root', revision='a' * 64)
            clean, refusal = helper.sanitize_evidence(packet)
        self.assertIsNone(refusal)
        self.assertEqual((clean['domain'], clean['task_type'], clean['artifact_type']),
                         ('app-development', 'build_app', 'html'))
        self.assertEqual((service.neutral_domain(goal), service.neutral_task_type(goal),
                          service.neutral_artifact(goal)),
                         (clean['domain'], clean['task_type'], clean['artifact_type']))
        self.assertNotIn('portal.html', str(clean))
        self.assertNotIn('C:/', str(clean))

    def test_packet_has_only_fixed_labels_and_preserves_authoritative_flags(self):
        goal = 'Improve the JavaScript application and rebuild index.html. Keep private client records at ' + 'C:' + '/Users/' + 'synthetic/secret.txt local.'
        with tempfile.TemporaryDirectory() as folder:
            instance = service.WorkflowService(bundle_root=ROOT, data_root=folder)
            state = {'goal': goal, 'workflow': {'tier': 'standard', 'intake_revision': 1,
                                              'intake_features': {'high_risk': True, 'external_effect': True}}}
            packet = instance._features(state, gate_id='root', revision='a' * 64)
            clean, refusal = helper.sanitize_evidence(packet)
        self.assertIsNone(refusal)
        self.assertEqual(clean['domain'], 'app-development')
        self.assertEqual(clean['task_type'], 'build_app')
        self.assertEqual(clean['artifact_type'], 'html')
        self.assertTrue(clean['high_risk'])
        self.assertTrue(clean['external_effect'])
        self.assertNotIn('secret.txt', str(clean))
        self.assertNotIn('private client', str(clean))

if __name__ == '__main__':
    unittest.main()

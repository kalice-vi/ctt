"""Neutral workflow features must remain useful without sending private text."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location('transport_features_test', ROOT / 'skills/ctt/decisions/decision_call.py')
dec = importlib.util.module_from_spec(sp)
sp.loader.exec_module(dec)

class FeatureContract(unittest.TestCase):
    def test_fixed_semantic_features_survive_and_bind_exact_choice(self):
        features = {'domain': 'app-development', 'task_type': 'fix_app',
                    'artifact_type': 'python-script', 'tier': 'standard',
                    'needs_research': True, 'intake_revision': 2,
                    'menu_revision': 'a' * 64, 'workflow_revision': 'b' * 64}
        clean, refusal = dec.sanitize_evidence(features)
        self.assertIsNone(refusal)
        self.assertEqual(clean, features)
    def test_unknown_domain_value_is_not_uploaded(self):
        for key in ('domain', 'task_type', 'artifact_type'):
            clean, refusal = dec.sanitize_evidence({key: 'Private company salary data in internal folder'})
            self.assertIsNotNone(refusal)
            self.assertEqual(clean, {})
    def test_nested_credential_in_metrics_cannot_escape_sanitizer(self):
        for value in ({'fit': 'sk-' + 'A' * 32}, [{'fit': 'sk-' + 'A' * 32}]):
            clean, refusal = dec.sanitize_evidence({'metrics': value})
            self.assertIsNotNone(refusal)
            self.assertEqual(clean, {})
    def test_nested_nan_is_not_serialized_as_string(self):
        clean, refusal = dec.sanitize_evidence({'metrics': {'count': float('nan')}})
        self.assertIsNotNone(refusal)
        self.assertEqual(clean, {})
    def test_metric_fields_survive_as_numbers_not_strings(self):
        m = {'instruction_bytes_before': 200, 'instruction_bytes_after': 100,
             'steps_before': 5, 'steps_after': 3, 'rework_count': 1}
        clean, refusal = dec.sanitize_evidence({'metrics': m})
        self.assertIsNone(refusal)
        self.assertEqual(clean['metrics'], m)

if __name__ == '__main__':
    unittest.main()

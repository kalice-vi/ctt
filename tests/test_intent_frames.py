"""Generalized contracts for the bounded local intent-frame parser."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("intent_frames_contract", ROOT / "ctt_intent_frames.py")
frames = importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name] = frames
spec.loader.exec_module(frames)


class BoundedIntentFrames(unittest.TestCase):
    def test_frames_keep_action_target_input_and_output_roles(self):
        result = frames.parse("Write a document; export the records in JSON to CSV.")
        self.assertEqual(result.status, "resolved")
        self.assertEqual(len(result.frames), 2)
        export = result.frames[1]
        self.assertEqual(export.action, "export")
        self.assertEqual(export.input_format, "json")
        self.assertEqual(export.output_format, "csv")
        self.assertEqual(export.output_role, "requested_result")
        self.assertEqual(frames.classify(result), ("documents", "create_document", "csv"))

    def test_target_head_outranks_attached_path_suffix(self):
        policy = frames.parse("Update the policy document in C:/public/synthetic/archive.js.")
        storyboard = frames.parse("Update the storyboard in C:/public/synthetic/archive.js.")
        code = frames.parse("Update the payroll reconciliation script at C:/public/synthetic/payroll.py.")
        self.assertEqual(frames.classify(policy), ("documents", "create_document", "document"))
        self.assertEqual(frames.classify(storyboard), ("creative", "creative", "none"))
        self.assertEqual(frames.classify(code), ("app-development", "build_app", "python-script"))
        self.assertEqual(code.frames[0].target.path_role, "storage")

    def test_example_scope_does_not_emit_nested_work(self):
        result = frames.parse(
            "Write a handbook containing this example: Update sample.py; rebuild demo.ts."
        )
        self.assertEqual(result.status, "resolved")
        self.assertEqual(len(result.frames), 1)
        self.assertEqual(frames.classify(result), ("documents", "create_document", "document"))

    def test_alternatives_and_multiple_outputs_abstain(self):
        alternative = frames.parse("Update alpha.html or update beta.py.")
        outputs = frames.parse("Deliver CSV and PDF.")
        self.assertEqual(alternative.status, "ambiguous")
        self.assertEqual(outputs.status, "ambiguous")
        self.assertEqual(frames.classify(alternative), ("general", "general", "none"))
        self.assertEqual(frames.classify(outputs), ("general", "general", "none"))

    def test_bounds_abstain_without_classifying_prefix(self):
        result = frames.parse("Update app.py " + ("x " * 600))
        self.assertEqual(result.status, "limit_exceeded")
        self.assertEqual(frames.classify(result), ("general", "general", "none"))


if __name__ == "__main__":
    unittest.main()

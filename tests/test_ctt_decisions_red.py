import importlib.util
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'skills/ctt/decisions'
spec = importlib.util.spec_from_file_location('ctt_decisions_under_test', ROOT / 'decision_call.py')
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

class DecisionTests(unittest.TestCase):
    def test_gemini_alias_is_not_invalid_provider_model(self):
        config = json.loads((ROOT / 'decision_config.json').read_text(encoding='utf-8'))
        self.assertEqual(config['default_alias'], 'gemini-decision-1')
        self.assertEqual(config['aliases']['gemini-decision-1']['model'], 'gemini-decision-1')
        self.assertEqual(config['aliases']['gemini-decision-1']['api_mode'], 'decisions')
        self.assertEqual(dec.decisions_endpoint('https://generativelanguage.googleapis.com/v1beta'), 'https://generativelanguage.googleapis.com/v1beta/decisions')
    def test_rejects_invented_next_step(self):
        with self.assertRaises(ValueError):
            dec.validate_decision({'decision': 'go', 'next_step': 'references/evil.md', 'reason': 'test'}, {'allowed_next_steps': ['references/02-research.md']})
    def test_tracking_is_automatic_and_failures_are_not_successes(self):
        with tempfile.TemporaryDirectory(dir=__import__('os').environ.get('TMPDIR')) as tmp:
            state = pathlib.Path(tmp) / 'mission-state.json'
            state.write_text('{"tracking":{},"decisions":[]}', encoding='utf-8')
            dec.record_state(state, {'request_id':'one','alias':'gemini-decision-1','status':'succeeded','provider':'google','actual_model':'gemini-decision-1','step':'gate','http_status':200,'inference_succeeded':True,'decision_valid':True,'result':{'next_step':'references/02-research.md'}})
            dec.record_state(state, {'request_id':'two','alias':'gemini-decision-1','status':'failed','inference_succeeded':False,'decision_valid':False,'step':'close'})
            dec.record_state(state, {'request_id':'one','alias':'gemini-decision-1','status':'succeeded','inference_succeeded':True,'decision_valid':True,'result':{'next_step':'references/02-research.md'}})
            data = json.loads(state.read_text(encoding='utf-8'))
            self.assertEqual(data['tracking']['decision_requests'], 2)
            self.assertEqual(data['tracking']['gemini-decision-1_calls'], 1)
            self.assertEqual(len(data['decisions']), 2)
    def test_response_content_excludes_thoughts(self):
        text = dec.google_text({'candidates':[{'content':{'parts':[{'text':'hidden thinking','thought':True},{'text':'{"decision":"NEW"}'}]}}]})
        self.assertEqual(text, '{"decision":"NEW"}')

if __name__ == '__main__':
    unittest.main(verbosity=2)

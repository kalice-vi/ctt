"""Standalone task intake must match the admitted host task contract."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BUNDLE = Path(__file__).resolve().parents[1]
CLI = BUNDLE / 'skills/ctt/scripts/task_cli.py'


class StandalonePyramidIntake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.env = dict(os.environ, HERMES_HOME=str(self.home), HERMES_DISABLE_LAZY_INSTALLS='1')
        spec = importlib.util.spec_from_file_location('cli_intake_runtime', BUNDLE / 'ctt_runtime.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.registry = module.Registry(self.home / 'plugin-data/ctt', bundle_root=BUNDLE)

    def cli(self, *args):
        result = subprocess.run([sys.executable, '-B', str(CLI), *args],
            env=self.env, capture_output=True, text=True, timeout=30)
        response = json.loads(result.stdout)
        self.assertEqual(result.returncode, 0, response)
        self.assertTrue(response['ok'], response)
        return response

    def begin(self, *extra):
        return self.cli('begin', '--session', 'standalone-task', '--goal',
            'Create a JSON file and verify its fields', '--key', 'task-one', *extra)['state']

    def test_new_begin_records_actual_intake_and_enables_progressive_workflow(self):
        state = self.begin()
        self.assertTrue(state.get('pyramid', {}).get('required'))
        self.assertGreater(state['workflow'].get('intake_revision', 0), 0)
        self.assertTrue(state['workflow'].get('intake_fingerprint'))
        self.assertEqual(state['decisions'], [], 'Intake must not invent a model receipt')
        self.assertNotIn('tier', state['workflow'], 'Only post-Gate router assigns a tier')

    def test_after_observed_gate_route_menu_is_usable(self):
        state = self.begin()
        self.registry.append_decision(state['mission_id'], {
            'request_id': 'synthetic-gate', 'step': 'gate', 'status': 'succeeded',
            'inference_succeeded': True, 'decision_valid': True, 'test_mode': False,
            'actual_model': 'fixture-only-not-live',
            'intake_revision': state['workflow'].get('intake_revision', 0),
            'result': {'decision': 'NEW', 'needs_review': False}})
        self.cli('route', '--mission-id', state['mission_id'])
        menu = self.cli('workflow', '--mission-id', state['mission_id'], '--workflow-action', 'menu')
        self.assertTrue(menu['menu']['choices'])
        self.assertTrue(any(choice['eligible'] for choice in menu['menu']['choices']))

    def test_retry_same_begin_reuses_mission_and_no_duplicate_enable_event(self):
        first = self.begin()
        second = self.begin()
        self.assertEqual(first['mission_id'], second['mission_id'])
        enables = [row for row in self.registry.journal(first['mission_id']) if row['kind'] == 'pyramid_enable']
        self.assertEqual(len(enables), 1)

    def test_status_does_not_upgrade_an_old_registry_only_task(self):
        state = self.registry.ensure('old-task', 'Create JSON', 'old-key')
        response = self.cli('status', '--mission-id', state['mission_id'])['state']
        self.assertFalse(response.get('pyramid', {}).get('required'))
        self.assertEqual(response['checkpoint_version'], state['checkpoint_version'])


if __name__ == '__main__':
    unittest.main()

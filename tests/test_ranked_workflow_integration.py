"""Progressive main-owned sibling inspection through real catalog/runtime."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_workflow_integration as integration
from test_workflow_ranking import dec


class RankedWorkflowIntegration(unittest.TestCase):
    def setUp(self):
        self.case = integration.WorkflowIntegration()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.r, self.mid = self.case.r, self.case.mid
        self.svc = self.case.host.service()
        self.svc.helper = dec

    def fake_rank(self, options, evidence=None, **kw):
        self.calls.append(list(options))
        items = [{'id': k, 'score': float(max(0, 4 - i)), 'confidence': 0.1}
                 for i, k in enumerate(options)]
        return {'ok': True, 'ranking': items, 'selected': False,
                'can_continue': True, 'real_inference': False,
                'test_mode': True, 'source': 'fixture', 'receipt': {},
                'input_fingerprint': dec.rank_fingerprint(options, evidence)}

    def test_rank_root_then_only_chosen_child_group_and_stop_early(self):
        self.assertTrue(callable(getattr(self.svc, 'rank', None)), 'Missing sibling ranking service')
        self.calls = []
        with patch.object(dec, 'rank_options', self.fake_rank):
            ranked = self.svc.rank(self.r.get(self.mid))
            self.assertEqual(len(self.calls[0]), 10)
            self.assertFalse(ranked['selected'])
            self.assertFalse(self.r.get(self.mid)['pyramid']['selection'])
            first = self.svc.inspect(self.r.get(self.mid), {'choice_id': ranked['ranking'][0]['id']})
            self.assertIn('critically', first['selection_guidance'].lower())
            second = self.svc.inspect(self.r.get(self.mid), {'choice_id': ranked['ranking'][1]['id']})
            self.assertNotIn('guide', second)
            self.svc.select(self.r.get(self.mid), {'choice_id': 'app-development',
                'rationale': 'Application family covers the whole requested result.'})
            child = self.svc.rank(self.r.get(self.mid))
            self.assertEqual(len(self.calls), 2)
            self.assertEqual(len(self.calls[1]), 5)
            self.assertNotIn('accounting-generic', self.calls[1])
            preview = self.svc.inspect(self.r.get(self.mid), {'choice_id': 'build-app'})
            self.svc.select(self.r.get(self.mid), {'choice_id': 'build-app',
                'rationale': 'Build workflow covers the dependencies and all deliverables.'})
            inspections = [x for x in self.r.journal(self.mid) if x['kind'] == 'workflow_inspection']
            self.assertEqual(len(inspections), 3)
            self.assertEqual(self.r.get(self.mid)['pyramid']['selection']['selection_source'], 'main')

    def test_host_tool_exposes_rank_inspect_compose_and_keeps_work_active(self):
        self.calls = []
        with patch.object(dec, 'rank_options', self.fake_rank):
            ranked = self.case.call('rank')
            self.assertTrue(ranked['ok'], ranked.get('error'))
            self.assertFalse(ranked['selected'])
            inspected = self.case.call('inspect', choice_id='general')
            self.assertTrue(inspected['ok'], inspected.get('error'))
            self.assertIn('critically', inspected['selection_guidance'].lower())
            composed = self.case.call('compose', title='Whole-task plan',
                rationale='No shipped candidate covers every requested outcome.',
                node_sequence=['contract', 'build', 'test', 'delivery'])
        self.assertTrue(composed['ok'], composed.get('error'))
        self.assertEqual(composed['scope'], 'task_local')
        self.assertFalse(composed['promoted'])
        state = self.case.state_now()
        self.assertEqual(state['status'], 'active')
        self.assertEqual(state['verification']['result'], 'pending')
        page = self.case.call('page')
        self.assertTrue(page['ok'], page.get('error'))
        self.assertEqual(page['node']['node_id'], 'contract')

    def test_no_choice_id_never_freezes_ranked_winner(self):
        self.assertTrue(callable(getattr(self.svc, 'rank', None)), 'Missing sibling ranking service')
        self.calls = []
        with patch.object(dec, 'rank_options', self.fake_rank):
            out = self.svc.select(self.r.get(self.mid))
        self.assertFalse(out['selected'])
        self.assertFalse(self.r.get(self.mid)['pyramid']['selection'])
        self.assertEqual(self.r.get(self.mid)['pyramid']['gate_id'], 'root')

    def test_advice_failure_keeps_main_inspection_available(self):
        self.assertTrue(callable(getattr(self.svc, 'rank', None)), 'Missing sibling ranking service')
        with patch.object(dec, 'rank_options', side_effect=TimeoutError('fixture timeout')):
            out = self.svc.rank(self.r.get(self.mid))
        self.assertTrue(out['can_continue'])
        self.assertTrue(all(x['score'] is None for x in out['ranking']))
        self.svc.inspect(self.r.get(self.mid), {'choice_id': 'general'})
        self.svc.select(self.r.get(self.mid), {'choice_id': 'general', 'rationale': 'Use task-neutral guidance.'})
        self.assertEqual(self.r.get(self.mid)['pyramid']['gate_id'], 'general')

    def test_inspection_survives_offered_set_fingerprint_drift(self):
        # Learned registrations can change the offered-set fingerprint between
        # the preview read and the journal checkpoint; the preview stays valid
        # while source revision, eligibility and the actual summary hash hold.
        cls = type(self.svc.catalog)
        original = cls.menu
        calls = {'n': 0}
        def drifting(self_, gate_id='root', tier='standard'):
            out = original(self_, gate_id, tier)
            calls['n'] += 1
            if calls['n'] >= 2:
                out = dict(out, fingerprint='f' * 64)
            return out
        with patch.object(cls, 'menu', drifting):
            out = self.svc.inspect(self.r.get(self.mid), {'choice_id': 'general'})
        self.assertEqual(out['id'], 'general')
        self.assertEqual(out['summary_hash'], self.svc.catalog.preview('root', 'general')['summary_hash'])
        self.assertEqual(self.r.get(self.mid)['pyramid']['gate_id'], 'root')
        self.assertFalse(self.r.get(self.mid)['pyramid']['selection'])

    def test_old_preview_revision_does_not_select_changed_source(self):
        self.assertTrue(callable(getattr(self.svc, 'inspect', None)), 'Missing preview inspection service')
        preview = self.svc.inspect(self.r.get(self.mid), {'choice_id': 'general'})
        path = self.case.bundle / 'workflows/gates/general.md'
        path.write_text(path.read_text(encoding='utf8') + '\nChanged fit.\n', encoding='utf8')
        with self.assertRaisesRegex(ValueError, 'revision|summary|preview'):
            self.svc.select(self.r.get(self.mid), {'choice_id': 'general',
                'rationale': 'Old preview no longer current.', 'revision': preview['revision']})
        self.assertEqual(self.r.get(self.mid)['pyramid']['gate_id'], 'root')


if __name__ == '__main__':
    unittest.main()

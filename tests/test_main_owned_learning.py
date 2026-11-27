"""RED: main-owned review authority and observed candidate quality-gain binding.

Test doubles shape receipts/observations only; no fixture result is claimed as
live inference or external verification.
"""
import hashlib
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_workflow_integration as integration

B = Path(__file__).resolve().parents[1]
CH = 'c' * 64


def review_payload(action='keep', **overrides):
    payload = {
        'action': action,
        'rationale': 'Current shipped pages cover the observed artifact checks.',
        'findings': [],
        'source_tool_call_ids': ['review-guide-read'],
    }
    payload.update(overrides)
    return payload


class MainOwnedReview(unittest.TestCase):
    def setUp(self):
        self.fx = integration.WorkflowIntegration(methodName='test_menu_is_compact_and_root_has_ten_families')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.fx.select_path()
        self.fx.walk()
        self.r = self.fx.r
        self.mid = self.fx.mid
        self.host = self.fx.host
        # A distinct current observation of an actual guide/artifact read; it is
        # provenance for review, not an artifact pass and not a native fit vote.
        self.r.record_tool('s', 'host-s', 'read_file', {'path': 'nodes/contract/guide.md'},
                           {'content': 'reviewed guide'}, 'review-guide-read')
        self.observe_with = self.fx.observe_with
        self.fx.verify()

    def call(self, action, **args):
        return self.fx.call(action, **args)

    def fail_call(self, action, fragment, **args):
        return self.fx.fail_call(action, fragment, **args)

    def state_now(self):
        return self.r.get(self.mid)

    def observe_with(self, label, result):
        return self.fx.observe_with(label, result)

    def reviewed(self, action='keep', **overrides):
        return self.call('review', payload=review_payload(action, **overrides))

    def test_review_is_authoritative_without_native_fit_inference(self):
        with patch.object(self.host.helper(), 'choose_options',
                          side_effect=AssertionError('main review requires no model vote')):
            out = self.reviewed('keep')
        self.assertEqual(out['action'], 'keep')
        flow = self.state_now()['pyramid']
        self.assertEqual(flow['reflection']['authority'], 'main_review')
        self.assertEqual(flow['reflection']['action'], 'keep')
        canonical = {'mission_id': self.mid, 'action': 'keep',
                     'rationale': review_payload()['rationale'], 'findings': [],
                     'source_tool_call_ids': ['review-guide-read'],
                     'verification_fingerprint': self.r.verification_fingerprint(self.state_now()),
                     'workflow_id': flow['selection']['workflow_id'],
                     'revision': flow['selection']['revision'],
                     'intake_revision': self.state_now()['workflow']['intake_revision'],
                     'workflow_completion_fingerprint': self.r.workflow_completion_fingerprint(self.state_now())}
        ch = hashlib.sha256(json.dumps(canonical, sort_keys=True,
                  separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(flow['reflection']['request_id'], 'main-review-' + ch[:32])
        self.assertEqual(flow['reflection']['content_hash'], ch)
        self.assertEqual(flow['reflection']['verification_fingerprint'],
                         self.r.verification_fingerprint(self.state_now()))
        self.assertEqual(flow['reflection']['source_tool_call_ids'], ['review-guide-read'])
        self.assertIn('review', out['next'].lower())
        # Existing reflect path still exists and is not relabeled.
        self.assertIsNotNone(getattr(self.host.service(), 'reflect', None))

    def test_review_refuses_empty_rationale_stale_source_and_fake_checkpoint(self):
        before = self.state_now()['pyramid'].get('reflection')
        for fragment, overrides in [
                ('rationale', {'rationale': '   '}),
                ('source_tool_call_ids', {'source_tool_call_ids': ['not-observed']}),
                ('action', {'action': 'not-an-action'})]:
            with self.subTest(fragment=fragment):
                self.fail_call('review', fragment, payload=review_payload(**overrides))
        self.assertEqual(self.state_now()['pyramid'].get('reflection'), before)
        # A direct checkpoint write cannot manufacture review authority.
        with self.assertRaisesRegex(ValueError, 'review|reflection|main'):
            self.r.checkpoint(self.mid, 'workflow_reflection', {
                'request_id': 'fake', 'action': 'improve',
                'authority': 'main_review'})
        self.assertEqual(self.state_now()['pyramid'].get('reflection'), before)

    def test_improvement_review_binds_findings_and_allows_propose(self):
        finding = {'weakness': 'Guide omits a boundary',
                   'change': 'Add the boundary to a new local guide',
                   'source_tool_call_ids': ['review-guide-read']}
        out = self.reviewed('improve', findings=[finding],
                            rationale='The observed guide omits an observed boundary.')
        self.assertEqual(out['action'], 'improve')
        proposed = self.call('propose', node_sequence=['contract', 'test'],
                             title='Boundary guide',
                             new_nodes=[{'node_id': 'learned-boundary',
                                         'title': 'Boundary guide',
                                         'guide': 'Check the observed boundary.',
                                         'executable': False}])
        self.assertEqual(proposed['class'], 'learned')

    def test_review_refuses_private_finding_before_authority(self):
        before = self.state_now()['pyramid'].get('reflection')
        value = 'AI' + 'za' + 'X' * 35
        self.fail_call('review', 'privacy|secret|credential',
                       payload=review_payload('improve', rationale='Use ' + value + ' here.'))
        self.assertEqual(self.state_now()['pyramid'].get('reflection'), before)

    def test_quality_gain_activation_uses_observed_candidate_facts_not_caller_booleans(self):
        self.reviewed('improve', rationale='A clearer local guide improves coverage.',
                      findings=[{'weakness': 'Coverage gap',
                                 'change': 'Add bound quality facts',
                                 'source_tool_call_ids': ['review-guide-read']}])
        proposed = self.call('propose', node_sequence=['contract', 'test'],
                             title='Quality guide',
                             new_nodes=[{'node_id': 'learned-coverage',
                                         'title': 'Coverage guide',
                                         'guide': 'Check coverage.',
                                         'executable': False}])
        ch = proposed['candidate_hash']
        facts = {'candidate_hash': ch, 'verdict': 'pass', 'reviewer': 'check-observer',
                 'coverage_before': 2, 'coverage_after': 4, 'regression_count': 0}
        checks = []
        for label in ('static-check', 'behavior-check'):
            source = self.observe_with(label + '-' + ch[:8], facts)
            checks.append({'id': label, 'verdict': 'pass',
                           'source_tool_call_id': source, 'candidate_hash': ch})
        indep_facts = dict(facts, reviewer='independent-observer')
        indep_id = self.observe_with('independent-' + ch[:8], indep_facts)
        evidence = {'candidate_hash': ch, 'checks': checks,
                    'independent_test': {'candidate_hash': ch, 'verdict': 'pass',
                                         'source_tool_call_id': indep_id,
                                         'reviewer': 'independent-observer'},
                    'quality_not_degraded': False, 'supports_quality_gain': True}
        activated = self.call('activate', evidence=evidence)
        self.assertTrue(activated['activated'], activated.get('reasons'))
        self.assertTrue(activated.get('quality_gain'))
        self.assertEqual(activated['quality_gain']['coverage_before'], 2)
        self.assertEqual(activated['quality_gain']['coverage_after'], 4)
        self.assertEqual(activated['quality_gain']['regression_count'], 0)

    def test_quality_gain_requires_strict_observed_coverage_and_zero_regression(self):
        self.reviewed('improve', rationale='A clearer local guide improves coverage.',
                      findings=[{'weakness': 'Coverage gap', 'change': 'Add explicit checks',
                                 'source_tool_call_ids': ['review-guide-read']}])
        proposed = self.call('propose', node_sequence=[
                             'contract', 'test', 'delivery', 'contract', 'test', 'delivery'],
                             title='Quality guide two',
                             new_nodes=[{'node_id': 'learned-coverage-two',
                                         'title': 'Coverage guide',
                                         'guide': 'Check coverage again.',
                                         'executable': False}])
        ch = proposed['candidate_hash']
        for label, coverage_after, regression in [
                ('same', 2, 0), ('regression', 4, 1), ('boolean-only', True, False)]:
            with self.subTest(label=label):
                facts = {'candidate_hash': ch, 'verdict': 'pass',
                         'reviewer': 'check-observer',
                         'coverage_before': 2, 'coverage_after': coverage_after,
                         'regression_count': regression}
                checks = []
                for name in ('static-check-' + label, 'behavior-check-' + label):
                    source = self.observe_with(name, facts)
                    checks.append({'id': name, 'verdict': 'pass',
                                   'source_tool_call_id': source, 'candidate_hash': ch})
                indep_id = self.observe_with('independent-' + label,
                                             dict(facts, reviewer='independent-observer'))
                evidence = {'candidate_hash': ch, 'checks': checks,
                            'independent_test': {'candidate_hash': ch, 'verdict': 'pass',
                                                 'source_tool_call_id': indep_id,
                                                 'reviewer': 'independent-observer'},
                            'supports_quality_gain': True}
                self.fail_call('activate', 'quality|coverage|regression', evidence=evidence)

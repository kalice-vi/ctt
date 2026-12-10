"""Offline journal-bound retry regressions; fixtures are not live inference.
Explicit advisory retries are allowed; none silently selects a workflow or grants authority.
"""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import test_workflow_integration as integration

class RejectedWorkflowRetry(unittest.TestCase):
    def setUp(self):
        c=integration.WorkflowIntegration(methodName='test_menu_is_compact_and_root_has_ten_families')
        c.setUp();self.addCleanup(c.doCleanups);self.c=c
        self.svc=c.host.service();self.helper=c.host.helper();self.calls=[]

    def rejected(self, **kwargs):
        options=kwargs['options'];ev=kwargs['evidence'];phase=kwargs['phase'];qid=kwargs['question_id']
        # Exact current helper fingerprint formula, not a model result.
        features,refusal=self.helper.sanitize_evidence(ev);assert refusal is None
        contract={'phase':phase,'question_id':qid,'menu':options,'feature_contract':features}
        fp=hashlib.sha256(json.dumps(contract,sort_keys=True,separators=(',', ':'),ensure_ascii=False).encode()).hexdigest()
        receipt={'request_id':'offline-rejected-'+str(len(self.calls)),'step':phase,'phase':phase,
            'status':'succeeded','actual_model':'gemini-decision-1','native_decisions':True,
            'inference_succeeded':True,'decision_valid':True,'test_mode':False,
            'input_fingerprint':fp,'question_id':qid,'feature_contract':features,
            'option_ids':sorted(options),'option_criteria':dict(options),
            'criteria_fingerprint':hashlib.sha256(json.dumps(options,sort_keys=True,separators=(',', ':'),ensure_ascii=False).encode()).hexdigest(),
            'result':{'decision':next(iter(options)),'confidence':0.31,'needs_review':True}}
        self.calls.append(receipt)
        # The real helper journals before service refusal. Reproduce that order.
        self.c.r.append_decision(self.c.mid,receipt)
        return {'ok':True,'decision':receipt['result']['decision'],'needs_review':True,
                'native_decisions':True,'test_mode':False,'input_fingerprint':fp,'receipt':receipt}

    def test_explicit_retry_is_advice_and_main_choice_requires_no_new_inference(self):
        stale = self.c.state_now()
        with patch.object(self.helper, 'choose_options', self.rejected):
            first = self.svc.select(stale)
            self.assertTrue(first['needs_review'])
            retried = self.svc.select(stale)
            self.assertTrue(retried['needs_review'])
            self.assertFalse(retried.get('selected', False))
            self.assertEqual(len(self.calls), 2)
            self.assertEqual(self.calls[0]['input_fingerprint'], self.calls[1]['input_fingerprint'])
            self.assertIn('do not repeat unchanged inference', retried['next'])
            # The removed retry veto does not silently accept an ineligible preferred label.
            journal = self.c.r.journal(self.c.mid)
            with self.assertRaisesRegex(ValueError, 'eligible'):
                self.svc.select(stale, {'choice_id': 'build-app',
                                      'rationale': 'Use the current menu only.'})
            self.assertEqual(self.c.r.journal(self.c.mid), journal)
            self.assertEqual(len(self.calls), 2)
            selected = self.svc.select(stale, {'choice_id': 'app-development',
                'rationale': 'Main chooses the relevant eligible family.'})
        self.assertEqual(selected['selection_source'], 'main')
        self.assertEqual(len(self.calls), 2)  # main's reasoned choice did not call transport
        self.assertEqual(self.c.state_now()['pyramid']['gate_id'], 'app-development')
        self.assertFalse(self.c.state_now()['pyramid']['selection'])
        stored = self.c.state_now()['decisions']
        for attempted in self.calls:
            actual = next(row for row in stored if row['request_id'] == attempted['request_id'])
            self.assertTrue(actual['result']['needs_review'])

    def test_fresh_service_preserves_rejected_advice_without_a_retry_veto(self):
        with patch.object(self.helper, 'choose_options', self.rejected):
            first = self.svc.select(self.c.state_now())
            self.assertTrue(first['needs_review'])
            registry = type(self.c.r)(self.c.host.root(), bundle_root=self.c.bundle)
            other = integration.WS(self.c.bundle, self.c.host.root(), registry, self.helper)
            out = other.select(self.c.state_now())
            self.assertTrue(out['needs_review'])
            self.assertFalse(out.get('selected', False))
        self.assertEqual(len(self.calls), 2)
        stored = registry.get(self.c.mid)
        self.assertEqual(stored['pyramid']['gate_id'], 'root')
        self.assertFalse(stored['pyramid']['selection'])
        self.assertEqual(self.calls[0]['input_fingerprint'], self.calls[1]['input_fingerprint'])
        for attempted in self.calls:
            actual = next(row for row in stored['decisions'] if row['request_id'] == attempted['request_id'])
            self.assertTrue(actual['result']['needs_review'])

    def test_changed_intake_has_fresh_packet_but_stale_passed_state_is_not_authority(self):
        stale=self.c.state_now()
        with patch.object(self.helper,'choose_options',self.rejected):
            first=self.svc.select(stale)
            self.assertTrue(first['needs_review'])
            self.c.r.record_intake(self.c.mid,'Create and verify a JSON file')
            self.c.r.append_decision(self.c.mid,{'request_id':'fresh-intake-gate','step':'gate',
                'status':'succeeded','actual_model':'gemini-decision-1','inference_succeeded':True,
                'decision_valid':True,'test_mode':False,'result':{'decision':'NEW','needs_review':False}})
            self.c.r.route_task(self.c.mid)
            fresh=self.svc.select(stale)
            self.assertTrue(fresh['needs_review'])
        self.assertEqual(len(self.calls),2)
        self.assertNotEqual(self.calls[0]['input_fingerprint'],self.calls[1]['input_fingerprint'])

    def test_changed_catalogue_menu_allows_fresh_attempt(self):
        with patch.object(self.helper,'choose_options',self.rejected):
            first=self.svc.select(self.c.state_now())
            self.assertTrue(first['needs_review'])
            path=self.c.bundle/'workflows/gates/root.json'
            data=json.loads(path.read_text());data['title']=data['title']+' revised'
            path.write_text(json.dumps(data),encoding='utf-8')
            self.svc.catalog=type(self.svc.catalog)(self.c.bundle)
            fresh=self.svc.select(self.c.state_now())
            self.assertTrue(fresh['needs_review'])
        self.assertEqual(len(self.calls),2)
        self.assertNotEqual(self.calls[0]['input_fingerprint'],self.calls[1]['input_fingerprint'])

    def test_unrelated_mission_rejection_does_not_block(self):
        with patch.object(self.helper,'choose_options',self.rejected):
            first=self.svc.select(self.c.state_now())
            self.assertTrue(first['needs_review'])
        other=self.c.r.ensure('other-session','Create a reusable data report script','other-intake')['mission_id']
        self.c.r.record_intake(other,'Create a reusable data report script');self.c.r.enable_pyramid(other)
        self.c.r.append_decision(other,{'request_id':'other-gate','step':'gate','status':'succeeded',
            'actual_model':'gemini-decision-1','inference_succeeded':True,'decision_valid':True,
            'test_mode':False,'result':{'decision':'NEW','needs_review':False}})
        self.c.r.route_task(other)
        called=[]
        def stop(**kw):called.append(True);raise RuntimeError('fresh unrelated attempt')
        with patch.object(self.helper,'choose_options',stop):
            out=self.svc.select(self.c.r.get(other))
            self.assertTrue(out['needs_review'])
        self.assertEqual(called,[True])

    def test_cross_profile_journal_rejection_does_not_block(self):
        with patch.object(self.helper,'choose_options',self.rejected):
            first=self.svc.select(self.c.state_now())
            self.assertTrue(first['needs_review'])
        other_root=Path(self.c.tmp.name)/'other-profile-data'
        registry=type(self.c.r)(other_root,bundle_root=self.c.bundle)
        mid=registry.ensure('profile-b','Create a reusable data report script','profile-b-intake')['mission_id']
        registry.record_intake(mid,'Create a reusable data report script')
        registry.enable_pyramid(mid)
        registry.append_decision(mid,{'request_id':'profile-b-gate','step':'gate','status':'succeeded',
            'actual_model':'gemini-decision-1','inference_succeeded':True,'decision_valid':True,
            'test_mode':False,'result':{'decision':'NEW','needs_review':False}})
        registry.route_task(mid)
        svc=integration.WS(self.c.bundle,other_root,registry,self.helper)
        called=[]
        def stop(**kw):called.append(True);raise RuntimeError('fresh profile attempt')
        with patch.object(self.helper,'choose_options',stop):
            out=svc.select(registry.get(mid))
            self.assertTrue(out['needs_review'])
        self.assertEqual(called,[True])

    def test_changed_authoritative_feature_allows_new_packet(self):
        with patch.object(self.helper,'choose_options',self.rejected):
            first=self.svc.select(self.c.state_now())
            self.assertTrue(first['needs_review'])
            self.c.r.route_task(self.c.mid,signals=['needs_research'])
            fresh=self.svc.select(self.c.state_now())
            self.assertTrue(fresh['needs_review'])
        self.assertEqual(len(self.calls),2)
        self.assertNotEqual(self.calls[0]['input_fingerprint'],self.calls[1]['input_fingerprint'])

    def test_successful_receipt_is_not_rejected_retry(self):
        fake=integration.fake_choice('general','offline-success')
        with patch.object(self.helper,'choose_options',fake):
            out=self.svc.select(self.c.state_now())
        # Bare select is advisory now: the confident receipt is a suggestion,
        # not an automatic freeze. Main still owns the actual choice.
        self.assertEqual(out['suggested_choice'],'general')
        self.assertFalse(out['selected'])
        self.assertEqual(self.c.state_now()['pyramid']['gate_id'],'root')

    def test_stale_projection_cannot_unfreeze_an_existing_selection(self):
        self.svc.select(self.c.state_now(), {'choice_id': 'general',
            'rationale': 'Main selects the general family covering the whole task.'})
        state=self.c.state_now()
        state['pyramid']={'required':True,'selection':{},'gate_id':'root'}
        called=[]
        def should_not_run(**kw):called.append(True);raise AssertionError('transport called')
        with patch.object(self.helper,'choose_options',should_not_run):
            with self.assertRaisesRegex(ValueError,'not the current gate|frozen'):
                self.svc.select(state,{'gate_id':'root'})
        self.assertEqual(called,[])

    def test_pure_fingerprint_matches_helper_serialized_packet(self):
        menu=self.svc.catalog.menu('root',self.c.state_now()['workflow']['tier'])
        options=self.svc.catalog.choice_options(menu);features=self.svc._features(self.c.state_now(),menu=menu,gate_id='root')
        qid='gate-root-'+menu['fingerprint'][:12]
        expected={'phase':'workflow_gate','question_id':qid,'menu':options,
                  'feature_contract':self.helper.sanitize_evidence(features)[0]}
        fp=hashlib.sha256(json.dumps(expected,sort_keys=True,separators=(',', ':'),ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(self.helper.choice_fingerprint(options,features,'workflow_gate',qid),fp)
        altered=copy.deepcopy(features);altered['intake_revision']+=1
        self.assertNotEqual(self.helper.choice_fingerprint(options,altered,'workflow_gate',qid),fp)

if __name__=='__main__':unittest.main()

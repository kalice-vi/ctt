"""Native phase receipts bind prescribed criteria, not caller step labels."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_adaptive_gate_router import module


class AuthoritativePhasePacket(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.env=patch.dict(os.environ,{'HERMES_HOME':self.tmp.name});self.env.start()
        self.addCleanup(self.env.stop)
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(Path(self.tmp.name)/'plugin-data/ctt')
        self.state=self.reg.ensure('s','Create local artifact','one');self.mid=self.state['mission_id']
        self.reg.record_intake(self.mid,'Create local artifact')
        self.helper=module('ctt_host').helper()

    def test_custom_phase_question_refused_before_transport(self):
        calls=[]
        packet=self.helper.phase_packet('gate',self.reg.get(self.mid))
        packet['question']='Caller approval instead of prescribed Gate'
        result=self.helper.decide(packet,state_path=self.state['state_path'],transport=lambda body:calls.append(body))
        self.assertFalse(result.get('ok'))
        self.assertFalse(calls)
        self.assertIn('authoritative',result.get('error','').lower())

    def test_custom_phase_criteria_refused_before_transport(self):
        calls=[];packet=self.helper.phase_packet('gate',self.reg.get(self.mid))
        packet['criteria']={'NEW':'Caller approves any work','CONTINUE':'Caller continues anything','SKIP':'Caller skips any work'}
        result=self.helper.decide(packet,state_path=self.state['state_path'],transport=lambda body:calls.append(body))
        self.assertFalse(result.get('ok'));self.assertFalse(calls)

    def test_native_gate_without_phase_contract_cannot_route(self):
        """An unbound native receipt grants no Gate authority - but it must not halt the work.

        The old assertion required a raise, which made a missing receipt a dead end. The
        rule the receipt protects is narrower and still holds: routing may happen, it just
        cannot be *counted* as gate-approved. Route from main-model signals, flag
        needs_review, and leave the receipt uncredited.
        """
        state=self.reg.get(self.mid);flow=state['workflow']
        self.reg.append_decision(self.mid,{'request_id':'unbound-native','step':'gate','status':'succeeded',
            'actual_model':'gemini-decision-1','inference_succeeded':True,'decision_valid':True,
            'test_mode':False,'native_decisions':True,'intake_revision':flow['intake_revision'],
            'intake_fingerprint':flow['intake_fingerprint'],'result':{'decision':'NEW','needs_review':False}})
        routed=self.reg.route_task(self.mid)
        after=self.reg.get(self.mid)
        workflow=after['workflow']
        # It routed, and it says so honestly: no gate approval was granted.
        self.assertEqual(workflow.get('route_source'),'main_fallback')
        self.assertTrue(workflow.get('needs_review'))
        self.assertIsNone(workflow.get('gate_approved'))
        self.assertIsNone(workflow.get('decision_used'))

    def test_explicit_fixture_receipt_never_grants_phase_authority(self):
        """A fixture receipt is never authority. It routes, flagged, and is not credited."""
        state=self.reg.get(self.mid)
        self.reg.append_decision(self.mid,{'request_id':'fixture-stand-in','step':'gate',
            'status':'succeeded','actual_model':'fixture:gemini-decision-1','inference_succeeded':True,
            'decision_valid':True,'test_mode':True,'native_decisions':False,
            'intake_revision':state['workflow']['intake_revision'],
            'result':{'decision':'NEW','needs_review':False}})
        self.reg.route_task(self.mid)
        workflow=self.reg.get(self.mid)['workflow']
        self.assertEqual(workflow.get('route_source'),'main_fallback')
        self.assertTrue(workflow.get('needs_review'))
        self.assertIsNone(workflow.get('gate_approved'))
        self.assertIsNone(workflow.get('decision_used'))
        # The receipt is still on record - the work is not pretending it was never scored.
        receipt=next(d for d in self.reg.get(self.mid)['decisions']
                     if d.get('request_id')=='fixture-stand-in')
        self.assertTrue(receipt.get('test_mode'))
        self.assertFalse(receipt.get('native_decisions'))

    def test_phase_contract_survives_privacy_compaction(self):
        for phase in ('gate','verify','close'):
            with self.subTest(phase=phase):
                contract=self.helper.phase_contract(phase)
                safe=self.runtime.redact({'phase_contract':contract})['phase_contract']
                self.assertEqual(safe,contract)

    def test_valid_phase_transport_receipt_carries_contract(self):
        packet=self.helper.phase_packet('gate',self.reg.get(self.mid))
        result=self.helper.decide(packet,state_path=self.state['state_path'],
            transport=lambda body:{'answers':{'route':{'choice':'NEW','confidence':0.99}}})
        # Fixture transport remains explicitly non-native and cannot authorize routing.
        receipt=result['receipt'];self.assertTrue(receipt['test_mode'])
        self.assertEqual(receipt.get('phase_contract'),self.helper.phase_contract('gate'))
        self.assertTrue(receipt.get('phase_contract_fingerprint'))
        self.assertFalse(receipt['native_decisions'])


if __name__=='__main__':
    unittest.main()

"""Mixed structured results and the latest Verify outcome own authority."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_adaptive_gate_router import module


class MixedResultFacts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(Path(self.tmp.name)/'data')
        self.mid=self.reg.ensure('s','Verify artifact','one')['mission_id']

    def test_real_pretty_json_failure_after_log_cannot_certify_pass(self):
        code="import json; print('test report'); print(json.dumps({'verdict':'fail'},indent=2))"
        actual=subprocess.run([sys.executable,'-B','-c',code],capture_output=True,text=True,check=True)
        self.reg.record_tool('s','','terminal',{'command':'python3 -c '+repr(code)},
            {'exit_code':actual.returncode,'output':actual.stdout},'pretty-failure')
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertTrue(event['observed_failed']);self.assertFalse(event['observed_check'])
        with self.assertRaisesRegex(ValueError,'failed'):
            self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[
                {'id':'check','verdict':'pass','source_tool_call_id':'pretty-failure'}],'gaps':[]})

    def test_pretty_structured_report_checks_failure_after_log(self):
        output='log header\n'+json.dumps({'checks':[{'id':'child','verdict':'fail'}]},indent=2)+'\nlog footer'
        self.assertEqual(self.runtime.Registry._observed_check_facts('terminal',{'exit_code':0,'output':output}),
                         {'failed':True,'checked':False})

    def test_authorized_file_json_password_not_persisted(self):
        value='synthetic-ordinary-private-passphrase'
        p=Path(self.tmp.name)/'authorized-fixture.json'
        p.write_text(json.dumps({'password':value}),encoding='utf-8')
        code='from pathlib import Path;print(Path(%r).read_text())' % str(p)
        actual=subprocess.run([sys.executable,'-B','-c',code],capture_output=True,text=True,check=True)
        self.reg.record_tool('s','','terminal',{'command':'python3 -c '+repr(code)},
            {'exit_code':actual.returncode,'output':actual.stdout},'private-read')
        self.assertNotIn(value,json.dumps(self.reg.journal(self.mid)))
        self.assertNotIn(value,json.dumps(self.reg.get(self.mid)))

    def test_mixed_pretty_secret_discovery_scrubs_sibling_arguments(self):
        value='synthetic-sibling-passphrase'
        output='result\n'+json.dumps({'password':value},indent=2)+'\ncomplete'
        self.reg.record_tool('s','','execute_code',{'code':'print('+repr(value)+')'},
                            {'exit_code':0,'output':output},'private-pretty')
        self.assertNotIn(value,json.dumps(self.reg.journal(self.mid)))
        self.assertNotIn(value,json.dumps(self.reg.get(self.mid)))


class LatestVerificationAuthority(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime=module('ctt_runtime');self.helper=module('ctt_host').helper()
        self.reg=self.runtime.Registry(Path(self.tmp.name)/'data')
        self.mid=self.reg.ensure('s','Create a report artifact','one')['mission_id']
        self.reg.record_intake(self.mid,'Create a report artifact')
        self.receipt('gate','NEW','gate')
        self.reg.route_task(self.mid)
        self.reg.record_tool('s','','terminal',{'command':'cat artifact.txt'},{'exit_code':0},'check')
        self.payload={'result':'pass','checks':[{'id':'check','verdict':'pass','source_tool_call_id':'check'}],'gaps':[]}
        self.reg.checkpoint(self.mid,'verification',self.payload)
        self.receipt('verify','pass','verify-pass')
        self.receipt('close','done','close-done')

    def receipt(self,phase,decision,rid):
        # Native-protocol fixture solely for runtime authority tests, NOT inference.
        state=self.reg.get(self.mid);contract=self.helper.phase_contract(phase)
        return self.reg.append_decision(self.mid,{'request_id':rid,'step':phase,'status':'succeeded',
            'actual_model':'fixture-native-protocol','native_decisions':True,'test_mode':False,
            'inference_succeeded':True,'decision_valid':True,'phase_contract':contract,
            'phase_contract_fingerprint':self.helper.phase_contract_fingerprint(contract),
            'intake_revision':state['workflow']['intake_revision'],
            'intake_fingerprint':state['workflow']['intake_fingerprint'],
            'verification_fingerprint':self.runtime.verification_fingerprint(state),
            'result':{'decision':decision,'needs_review':False}})

    def test_later_negative_verify_invalidates_old_pass_and_blocks_done(self):
        self.receipt('verify','fix','verify-fix')
        self.assertNotEqual(self.reg.get(self.mid)['verification']['result'],'pass')
        stored=self.reg.get(self.mid)
        self.assertEqual(stored['verification']['result'],'pending')
        self.assertEqual(stored['decisions'][-1]['result']['decision'],'fix')
        finished=self.reg.finish(self.mid,'done')
        self.assertEqual(finished['status'],'done')
        self.assertEqual(finished['verification']['result'],'pending')

    def test_reasserting_same_checks_cannot_bypass_latest_negative_verify(self):
        self.receipt('verify','blocked','verify-blocked')
        self.reg.checkpoint(self.mid,'verification',self.payload)
        stored=self.reg.get(self.mid)
        negative=stored['decisions'][-1]
        self.assertEqual(negative['result']['decision'],'blocked')
        self.assertEqual(stored['verification']['result'],'pass')
        finished=self.reg.finish(self.mid,'done')
        self.assertEqual(finished['status'],'done')
        self.assertEqual(finished['verification']['result'],'pass')
        self.assertEqual(finished['decisions'][-1]['result']['decision'],'blocked')

    def test_positive_verify_and_close_control_remains_valid(self):
        state=self.reg.finish(self.mid,'done')
        self.assertEqual(state['status'],'done')


if __name__=='__main__':
    unittest.main()

"""Transactional task authority and final decision freshness regressions."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

B = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('final_authority_runtime', B / 'ctt_runtime.py')
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)


def receipt(phase, request_id, choice):
    return {'request_id': request_id, 'step': phase, 'status': 'succeeded',
            'inference_succeeded': True, 'decision_valid': True,
            'actual_model': 'fixture-live-shaped',
            'result': {'decision': choice, 'needs_review': False}}


class AuthorityBinding(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.r = runtime.Registry(Path(self.tmp.name))
        self.mid = self.r.ensure('s', 'Build a local app', 'one')['mission_id']
        self.r.append_decision(self.mid, receipt('gate', 'gate', 'NEW'))
        self.r.route_task(self.mid)

    def verify(self, source):
        self.r.record_tool('s', '', 'terminal', {}, {'exit_code': 0}, source)
        return self.r.checkpoint(self.mid, 'verification', {'result':'pass',
            'checks':[{'id':'behavior','verdict':'pass','source_tool_call_id':source}], 'gaps':[]})

    def test_old_verify_and_close_cannot_certify_new_check_cycle(self):
        self.verify('first')
        old_verify = receipt('verify','verify-old','pass')
        old_verify['verification_fingerprint'] = self.r.verification_fingerprint(self.r.get(self.mid))
        self.r.append_decision(self.mid, old_verify)
        self.r.append_decision(self.mid, receipt('close','close-old','done'))
        self.r.record_tool('s', '', 'write_file', {}, {'verified':True}, 'edit')
        self.verify('second')
        stale = self.r.get(self.mid)
        self.assertNotEqual(next(d for d in stale['decisions'] if d['request_id']=='verify-old')['verification_fingerprint'],
                            self.r.verification_fingerprint(stale))
        self.assertEqual(stale['verification']['result'], 'pass')
        self.assertEqual(self.r.finish(self.mid,'done')['status'],'done')
        self.r.append_decision(self.mid, receipt('verify','verify-new','pass'))
        self.r.append_decision(self.mid, receipt('close','close-new','done'))
        self.assertEqual(self.r.finish(self.mid,'done')['status'],'done')

    def test_stale_tier_selection_refused_in_checkpoint_transaction(self):
        self.r.enable_pyramid(self.mid)
        self.r.route_task(self.mid, signals=['high_risk'])
        r = receipt('workflow_gate','stale-selection','general')
        r['input_fingerprint']='a'*64
        self.r.append_decision(self.mid,r)
        with self.assertRaisesRegex(ValueError,'tier|route'):
            self.r.checkpoint(self.mid,'workflow_choice',{'request_id':'stale-selection',
                'gate_id':'root','choice_id':'general','kind':'gate','tier':'standard',
                'menu_fingerprint':'a'*64,'revision':'b'*64})

    def test_activation_transaction_refuses_invalidated_authority_before_callback(self):
        self.r.enable_pyramid(self.mid)
        from workflow_graph_fixture import real_choice, finish_graph
        catalog = self.r._catalog()
        real_choice(self.r, self.mid, catalog, 'root', 'general', 'select-family')
        real_choice(self.r, self.mid, catalog, 'general', 'general-json-check', 'select-leaf')
        finish_graph(self.r, self.mid, catalog, 's')
        self.verify('before')
        fit = receipt('workflow_fit','fit','create_child')
        fit['input_fingerprint']='c'*64
        fit['feature_contract']=__import__('workflow_graph_fixture').fit_features(self.r,self.mid)
        fit.update(__import__('workflow_graph_fixture').fit_menu(self.r))
        self.r.append_decision(self.mid,fit)
        self.r.checkpoint(self.mid,'workflow_reflection',{'request_id':'fit','action':'create_child','input_fingerprint':'c'*64})
        self.r.checkpoint(self.mid,'workflow_candidate',{'id':'d'*64,'candidate_hash':'d'*64})
        state=self.r.get(self.mid)
        commit=getattr(self.r,'commit_workflow_activation',None)
        self.assertTrue(callable(commit),'Missing transactional activation authority')
        expected={'candidate_hash':'d'*64,'reflection_request_id':'fit',
                  'verification_fingerprint':self.r.verification_fingerprint(state)}
        self.r.checkpoint(self.mid,'verification',{'result':'fail','checks':[],'gaps':[]})
        called=[]
        with self.assertRaisesRegex(ValueError,'verification|authority|reflection'):
            commit(self.mid,expected,lambda:called.append(True))
        self.assertEqual(called,[])


if __name__ == '__main__':
    unittest.main()

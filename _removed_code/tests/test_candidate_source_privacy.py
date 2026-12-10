"""Reusable candidate privacy is refusal-only and precedes persistence."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import test_workflow_integration as integration
from test_workflow_learning import LearningFixture, bound


def key_fixture():
    return 'AI'+'za'+'X'*35


class CandidateSourcePrivacy(LearningFixture):
    def spec(self, **values):
        return {'node_id':'learned-public-check','title':'Local check',
                'guide':'Perform a neutral local check.', 'executable':False, **values}

    def test_every_new_reusable_body_rejects_credential_before_proposal(self):
        variants=[{'guide':'Use '+key_fixture()+' locally.'},
                  {'title':key_fixture()},
                  {'source':'check.txt','content':json.dumps({'password':'synthetic-'+'ordinary-passphrase-value'})},
                  {'source':'check.py','content':'VALUE = '+repr(key_fixture()),'executable':True}]
        for variant in variants:
            with self.subTest(fields=sorted(variant)):
                candidate=self.candidate(new_nodes=[self.spec(**variant)])
                before=copy.deepcopy(candidate)
                with self.assertRaisesRegex(ValueError,'privacy|secret|credential'):
                    self.cat.propose(candidate)
                self.assertEqual(candidate,before)
                self.assertEqual(self.activation_paths(),([],[]))

    def test_task_specific_home_path_and_identifier_are_not_reusable_source(self):
        examples=['Read /home/'+'analyst/input.json.',
                  'Read C:/Users/'+'Example/input.json.',
                  'Task '+'m-'+'f'*12+' owns this guide.']
        for text in examples:
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError,'privacy|private|runtime'):
                    self.cat.propose(self.candidate(new_nodes=[self.spec(guide=text)]))

    def test_reused_node_source_credential_is_checked_before_new_proposal(self):
        path=self.root/'nodes/contract/guide.md'
        path.write_text('Read '+key_fixture()+' locally.',encoding='utf-8')
        candidate=self.candidate()
        with self.assertRaisesRegex(ValueError,'privacy|secret|credential'):
            self.cat.propose(candidate)

    def test_restored_internal_candidate_is_rechecked_before_prepare(self):
        candidate=self.candidate(new_nodes=[self.spec(source='check.py',
            content='print('+repr(key_fixture())+')',executable=True)])
        # Explicit pre-gate legacy internal record, not a public bypass assertion.
        content={k:v for k,v in candidate.items() if k!='candidate_hash'}
        ch=self.mod.digest(content);ph=self.mod.digest({'candidate_hash':ch,'class':'learned','content':content})
        self.cat._proposals[ph]={'candidate_hash':ch,'class':'learned','content':self.mod._canonical(content)}
        with self.assertRaisesRegex(ValueError,'privacy|secret|credential'):
            self.cat.prepare(ph)
        self.assertEqual(self.activation_paths(),([],[]))

    def test_neutral_proposal_retains_exact_hash_and_idempotent_activation(self):
        candidate=self.candidate(new_nodes=[self.spec()]);before=copy.deepcopy(candidate)
        p=self.cat.propose(candidate)
        self.assertEqual(candidate,before)
        self.assertEqual(p['candidate_hash'],self.mod.digest({k:v for k,v in candidate.items() if k!='candidate_hash'}))
        active=self.cat.activate(p['proposal_hash'],bound(p))
        self.assertTrue(active['activated'])
        self.assertTrue(self.cat.activate(p['proposal_hash'],bound(p))['idempotent'])


class ServicePersistencePrivacy(unittest.TestCase):
    def setUp(self):
        self.c=integration.WorkflowIntegration(methodName='test_menu_is_compact_and_root_has_ten_families')
        self.c.setUp();self.addCleanup(self.c.doCleanups)
        self.c.select_path();self.c.walk();self.c.verify()
        with patch.object(self.c.host.helper(),'choose_options',integration.fake_choice('create_child','fit-privacy')):
            self.c.call('reflect')

    def test_bad_guide_is_refused_before_any_candidate_file(self):
        self.c.fail_call('propose','privacy|secret|credential',node_sequence=['contract','test'],title='Reusable check path',
            new_nodes=[{'node_id':'learned-secret-guide','title':'Local check','guide':'Use '+key_fixture()+' here.','executable':False}])
        self.assertFalse(list((self.c.host.root()/'missions'/self.c.mid).glob('workflow-candidate*.json')))
        self.assertFalse(self.c.state_now()['pyramid'].get('candidate'))

    def test_scope_secret_with_no_pattern_is_refused_before_persistence(self):
        value='synthetic-'+'unrecognized-private-body'
        svc=self.c.host.service({'CUSTOM_SECRET':value})
        with self.assertRaisesRegex(ValueError,'privacy|secret|credential'):
            svc.propose(self.c.state_now(),{'node_sequence':['contract','test'],'title':'Reusable check path',
                'new_nodes':[{'node_id':'learned-scope-secret','title':'Local check','guide':'Value '+value+' here.','executable':False}]})
        self.assertFalse(list((self.c.host.root()/'missions'/self.c.mid).glob('workflow-candidate*.json')))

    def test_privacy_discovery_works_with_registry_subclasses(self):
        base=type(self.c.r)
        class ScopedRegistry(base):
            pass
        reg=ScopedRegistry(self.c.host.root(),bundle_root=self.c.bundle)
        svc=integration.WS(self.c.bundle,self.c.host.root(),reg,self.c.host.helper(),
                           {'CUSTOM_SECRET':'synthetic-'+'subclass-private-value'})
        with self.assertRaisesRegex(ValueError,'privacy|secret|credential'):
            svc.propose(self.c.state_now(),{'node_sequence':['contract','test'],'title':'Reusable check path',
                'new_nodes':[{'node_id':'learned-subclass-secret','title':'Local check',
                    'guide':'Value synthetic-'+'subclass-private-value here.','executable':False}]})

    def test_service_rechecks_new_scope_secret_on_activation(self):
        value='synthetic-'+'later-scoped-value'
        p=self.c.call('propose',node_sequence=['contract','test'],title='Reusable check path',
            new_nodes=[{'node_id':'learned-later-scope','title':'Local check','guide':'Value '+value+' here.','executable':False}])
        svc=self.c.host.service({'CUSTOM_SECRET':value})
        with self.assertRaisesRegex(ValueError,'privacy|secret|credential'):
            svc.activate(self.c.state_now(),{})
        self.assertFalse((self.c.bundle/'nodes/learned-later-scope').exists())


if __name__=='__main__':unittest.main()

"""A late proposal must not overwrite source activation committed meanwhile."""
import unittest
import test_workflow_service_concurrency as fixtures


class CandidateStateMonotonicity(unittest.TestCase):
    setUp = fixtures.ServiceConcurrencyIntegration.setUp
    state = fixtures.ServiceConcurrencyIntegration.state
    choose = fixtures.ServiceConcurrencyIntegration.choose
    select_path = fixtures.ServiceConcurrencyIntegration.select_path
    observe = fixtures.ServiceConcurrencyIntegration.observe
    walk = fixtures.ServiceConcurrencyIntegration.walk
    verified = fixtures.ServiceConcurrencyIntegration.verified
    activate_evidence = fixtures.ServiceConcurrencyIntegration.activate_evidence

    def ready_candidate(self):
        self.verified(self.walk(self.select_path()))
        self.choose('create_child','same-candidate-fit','reflect')
        stale=self.state()
        args={'node_sequence':['contract','test'],'title':'Immutable candidate'}
        proposal=self.service.propose(stale,args)
        evidence=self.activate_evidence(proposal['candidate_hash'])
        activated=self.service.activate(self.state(),{'evidence':evidence})
        self.assertTrue(activated['activated'],activated)
        return stale,args

    def test_late_same_id_proposal_cannot_erase_committed_activation(self):
        stale,args=self.ready_candidate()
        before=self.state()
        with self.assertRaisesRegex(ValueError,'candidate|activation|Only one'):
            self.service.propose(stale,args)
        after=self.state()
        self.assertEqual(after['checkpoint_version'],before['checkpoint_version'])
        self.assertEqual(after['pyramid']['candidate'],before['pyramid']['candidate'])
        self.assertTrue(after['pyramid']['candidate']['activated'])
        self.assertTrue(self.service.catalog.validate()['valid'])

    def test_public_same_id_checkpoint_cannot_replace_frozen_proposal_fields(self):
        self.verified(self.walk(self.select_path()))
        self.choose('create_child','frozen-candidate-fit','reflect')
        self.service.propose(self.state(),{'node_sequence':['contract','test'],'title':'Frozen candidate'})
        before=self.state()
        changed=dict(before['pyramid']['candidate'],proposal_hash='0'*64)
        with self.assertRaisesRegex(ValueError,'candidate|frozen|Only one'):
            self.r.checkpoint(self.mid,'workflow_candidate',changed)
        self.assertEqual(self.state()['pyramid']['candidate'],before['pyramid']['candidate'])
        self.assertEqual(self.state()['checkpoint_version'],before['checkpoint_version'])


if __name__=='__main__':
    unittest.main()

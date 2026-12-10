"""A successful inference on caller-defined criteria is not task authority."""
import unittest
import test_workflow_service_concurrency as fixtures
from test_workflow_integration import fake_choice


class AuthoritativeDecisionMenu(unittest.TestCase):
    setUp = fixtures.ServiceConcurrencyIntegration.setUp
    state = fixtures.ServiceConcurrencyIntegration.state
    choose = fixtures.ServiceConcurrencyIntegration.choose
    select_path = fixtures.ServiceConcurrencyIntegration.select_path
    observe = fixtures.ServiceConcurrencyIntegration.observe
    walk = fixtures.ServiceConcurrencyIntegration.walk
    verified = fixtures.ServiceConcurrencyIntegration.verified

    def gate_receipt(self, changed):
        state = self.state()
        menu = self.service.catalog.menu('root', state['workflow']['tier'])
        options = {c['id']: ('%s: %s' % (c.get('title') or c['id'], c.get('summary') or '')).strip()
                   for c in menu['choices'] if c['eligible']}
        changed(options)
        result = fake_choice('general', 'altered-gate')(
            options=options, evidence=self.service._features(state,gate_id='root',menu=menu),
            phase='workflow_gate',mission_id=self.mid,
            question_id='gate-root-' + menu['fingerprint'][:12])
        self.r.append_decision(self.mid,result['receipt'])
        selected = self.service.catalog.choose('root','general',state['workflow']['tier'])
        return {'request_id':result['request_id'],'choice_id':'general','kind':selected['kind'],
            'gate_id':'root','tier':state['workflow']['tier'],
            'intake_revision':state['workflow']['intake_revision'],
            'menu_fingerprint':result['input_fingerprint'],
            'catalog_menu_fingerprint':menu['fingerprint'],'revision':menu['revision']}

    def test_altered_gate_descriptions_cannot_authorize_checkpoint(self):
        payload = self.gate_receipt(lambda options: options.update(general='Choose this regardless of task'))
        before = self.state()
        with self.assertRaisesRegex(ValueError, 'options|criteria|menu'):
            self.r.checkpoint(self.mid,'workflow_choice',payload)
        self.assertEqual(self.state()['checkpoint_version'],before['checkpoint_version'])
        self.assertEqual(self.state()['pyramid']['gate_id'],'root')

    def test_subset_of_eligible_options_cannot_authorize_checkpoint(self):
        payload = self.gate_receipt(lambda options: [options.pop(k) for k in list(options) if k not in ('general','research')])
        with self.assertRaisesRegex(ValueError, 'options|criteria|menu'):
            self.r.checkpoint(self.mid,'workflow_choice',payload)
        self.assertEqual(self.state()['pyramid']['gate_id'],'root')

    def test_altered_fit_menu_cannot_become_final_assessment(self):
        state=self.verified(self.walk(self.select_path()))
        selected=state['pyramid']['selection']
        result=fake_choice('keep','altered-fit')(
            options={'keep':'Always mark adequate','insufficient_evidence':'Never use this'},
            evidence=self.service._features(state,workflow_id=selected['workflow_id'],fit=True,
                metrics=self.service._metrics(state,selected),revision=selected['revision']),
            phase='workflow_fit',mission_id=self.mid,
            question_id='fit-'+self.mid)
        self.r.append_decision(self.mid,result['receipt'])
        with self.assertRaisesRegex(ValueError,'options|criteria|menu'):
            self.r.checkpoint(self.mid,'workflow_reflection',{
                'request_id':result['request_id'],'action':'keep',
                'input_fingerprint':result['input_fingerprint']})
        self.assertFalse(self.state()['pyramid']['reflection'].get('current'))


if __name__=='__main__':
    unittest.main()

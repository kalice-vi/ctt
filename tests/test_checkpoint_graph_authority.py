"""Public semantic checkpoints must enforce the actual bundled graph."""
import unittest
import test_workflow_service_concurrency as fixtures


class CheckpointGraphAuthority(unittest.TestCase):
    setUp = fixtures.ServiceConcurrencyIntegration.setUp
    state = fixtures.ServiceConcurrencyIntegration.state
    choose = fixtures.ServiceConcurrencyIntegration.choose
    select_path = fixtures.ServiceConcurrencyIntegration.select_path
    observe = fixtures.ServiceConcurrencyIntegration.observe

    def test_direct_checkpoint_cannot_end_nonterminal_page(self):
        state = self.select_path()
        page = self.service.page(state)
        source = self.observe({'label':'current-page-work'})
        with self.assertRaisesRegex(ValueError, 'successor|next|terminal'):
            self.service.r.checkpoint(self.mid, 'workflow_advance', {
                'page_id':page['page']['page_id'], 'node_id':page['node']['node_id'],
                'next_page':None, 'source_tool_call_ids':[source]})
        self.assertEqual(self.state()['pyramid']['current_page'], page['page']['page_id'])

    def test_direct_deterministic_checkpoint_cannot_skip_root_family(self):
        state = self.state()
        cat = self.service.catalog
        leaf = cat.page('general-json-check')
        menu = cat.menu('root', state['workflow']['tier'])
        with self.assertRaisesRegex(ValueError, 'eligible|choice|catalog|menu'):
            self.service.r.checkpoint(self.mid, 'workflow_choice', {
                'deterministic':True, 'eligible_count':1, 'no_inference':True,
                'gate_id':'root', 'choice_id':'general-json-check', 'kind':'workflow',
                'tier':state['workflow']['tier'],
                'intake_revision':state['workflow']['intake_revision'],
                'catalog_menu_fingerprint':menu['fingerprint'],
                'menu_fingerprint':menu['fingerprint'], 'revision':menu['revision'],
                'workflow_id':'general-json-check', 'first_page':leaf['page_id'],
                'content_hash':leaf['content_hash']})
        self.assertFalse(self.state()['pyramid']['selection'])

    def test_direct_page_read_cannot_relabel_current_node(self):
        state = self.select_path()
        current = state['pyramid']['current_page']
        with self.assertRaisesRegex(ValueError, 'node|material'):
            self.service.r.checkpoint(self.mid, 'workflow_page_read', {
                'page_id':current, 'node_id':'test'})
        self.assertIsNone(self.state()['pyramid']['read_page'])


if __name__ == '__main__':
    unittest.main()

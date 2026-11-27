"""Deferred process facts retain cross-call ownership and no fake completion."""
import os
from pathlib import Path
import tempfile
import unittest
from test_adaptive_gate_router import module


class BackgroundOperationFacts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(Path(self.tmp.name))
        self.mid=self.reg.ensure('s','Verify artifact','one')['mission_id']
        self.reg.checkpoint(self.mid,'tool_intent',{'tool_call_id':'launch','tool_name':'terminal'})
        self.reg.record_tool('s','','terminal',{'command':'tail -f artifact.txt','background':True},
            {'output':'Background process started','session_id':'proc-owned','exit_code':0,'pid':123},'launch')

    def test_wait_exit_without_session_id_resolves_args_handle(self):
        self.reg.record_tool('s','','process_manage',{'action':'wait','session_id':'proc-owned'},
            {'status':'exited','exit_code':0,'output':'completed'},'wait')
        self.assertNotIn('launch',self.reg.get(self.mid)['unfinished_actions'])

    def test_wrong_echoed_session_cannot_resolve_owned_process(self):
        self.reg.record_tool('s','','process_manage',{'action':'poll','session_id':'other'},
            {'status':'exited','exit_code':0,'session_id':'proc-owned'},'wrong-result')
        self.assertIn('launch',self.reg.get(self.mid)['unfinished_actions'])

    def test_non_process_tool_cannot_resolve_background_handle(self):
        self.reg.record_tool('s','','terminal',{'command':'cat result.json'},
            {'status':'exited','exit_code':0,'session_id':'proc-owned'},'foreign-tool')
        self.assertIn('launch',self.reg.get(self.mid)['unfinished_actions'])

    def test_timeout_or_interruption_does_not_resolve_pending_process(self):
        for status in ('timeout','interrupted','not_found'):
            self.reg.record_tool('s','','process_manage',{'action':'wait','session_id':'proc-owned'},
                {'status':status,'process_running':True},'wait-'+status)
            self.assertIn('launch',self.reg.get(self.mid)['unfinished_actions'])

    def test_rollback_explicitly_resolves_pending_handle(self):
        state=self.reg.checkpoint(self.mid,'tool_rollback',{'tool_call_id':'launch'})
        self.assertNotIn('launch',state['unfinished_actions'])
        self.assertFalse(state.get('background_operations'))


if __name__=='__main__':
    unittest.main()

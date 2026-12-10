"""Runtime tool responses must not replay their own tool-observation history."""
import json
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch
from test_host_integration import HostContext
from test_adaptive_gate_router import module
class Compact(unittest.TestCase):
    def test_status_cost_is_bounded_by_contract_not_observation_history(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as td, patch.dict(os.environ, {'HERMES_HOME':td}):
            host=module('ctt_host');ctx=HostContext();host.register(ctx)
            reg=host.registry();state=reg.ensure('compact','Create JSON','key')
            for i in range(20):
                reg.record_tool('compact','','read_file',{}, {'content':'x'*1000}, 'obs-'+str(i))
            raw=ctx.tools['ctt_task']({'action':'status'},session_id='compact')
            result=json.loads(raw)
            self.assertTrue(result['ok'])
            self.assertEqual(result['state']['mission_id'],state['mission_id'])
            self.assertLess(len(raw),7000,'Tool replays large recursive observation history')
            self.assertNotIn('progress',result['state'])
            self.assertIn('journal_path',result['state'])
if __name__=='__main__':unittest.main()

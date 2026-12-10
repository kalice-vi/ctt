"""Evidence containers and privacy discovery are complete, not prefixes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_adaptive_gate_router import module
from workflow_graph_fixture import real_choice

BUNDLE=Path(__file__).resolve().parents[1]


class CompleteResultTraversal(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(Path(self.tmp.name)/'data')
        self.mid=self.reg.ensure('s','Verify local artifact','one')['mission_id']

    def test_real_custom_report_member_failure_defeats_zero_exit(self):
        code="import json;print(json.dumps({'report':{'verdict':'fail'}}))"
        actual=subprocess.run([sys.executable,'-B','-c',code],capture_output=True,text=True,check=True)
        self.reg.record_tool('s','','terminal',{'command':'python3 -c '+repr(code)},
            {'exit_code':actual.returncode,'output':actual.stdout},'reported-failure')
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertTrue(event['observed_failed']);self.assertFalse(event['observed_check'])
        with self.assertRaisesRegex(ValueError,'failed'):
            self.reg.checkpoint(self.mid,'verification',{'result':'pass','checks':[
                {'id':'result','verdict':'pass','source_tool_call_id':'reported-failure'}],'gaps':[]})

    def test_arbitrary_nested_container_members_are_scanned(self):
        for field in ('report','validation','custom-envelope'):
            with self.subTest(field=field):
                facts=self.runtime.Registry._observed_check_facts('terminal',
                    {'exit_code':0,field:{'another':[{'verdict':'fail'}]}})
                self.assertEqual(facts,{'failed':True,'checked':False})

    def test_container_scan_object_budget_exhaustion_fails_closed(self):
        facts=self.runtime.Registry._observed_check_facts('terminal',
            {'exit_code':0,'unrecognized':{'entries':[{} for _ in range(4097)]}})
        self.assertEqual(facts,{'failed':True,'checked':False})

    def test_secret_after_projection_list_limit_is_scrubbed_from_echo(self):
        secret='synthetic-'+'passphrase-after-list-limit'
        values={'output':secret,
                'results':[{'ordinary':i} for i in range(self.runtime.MAX_LIST)]+[{'password':secret}]}
        path=Path(self.tmp.name)/'authorized-fixture.json';path.write_text(json.dumps(values),encoding='utf-8')
        code='from pathlib import Path;print(Path(%r).read_text())' % str(path)
        actual=subprocess.run([sys.executable,'-B','-c',code],capture_output=True,text=True,check=True)
        self.reg.record_tool('s','','terminal',{'command':'python3 -c '+repr(code)},
            {'exit_code':actual.returncode,'output':actual.stdout},'private-list')
        self.assertNotIn(secret,json.dumps(self.reg.journal(self.mid)))
        self.assertNotIn(secret,json.dumps(self.reg.get(self.mid)))

    def test_secret_beyond_projection_depth_is_discovered_before_echo(self):
        secret='synthetic-'+'passphrase-after-depth-limit';nested={'password':secret}
        for _ in range(10):nested={'container':nested}
        safe=self.runtime.redact({'nested':nested,'echo':secret})
        self.assertNotIn(secret,json.dumps(safe))

    def test_privacy_discovery_exhaustion_refuses_journal_write(self):
        before=self.reg.journal_count(self.mid)
        data={'entries':[{} for _ in range(5000)],'output':'unknown retained text'}
        with self.assertRaisesRegex(ValueError,'Privacy|privacy|discovery'):
            self.reg.record_tool('s','','terminal',{'command':'cat private.json'},data,'too-large')
        self.assertEqual(self.reg.journal_count(self.mid),before)


class StatusIsNotPageWork(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.home=Path(self.tmp.name)/'home';self.root=self.home/'plugin-data/ctt'
        self.runtime=module('ctt_runtime');self.reg=self.runtime.Registry(self.root,bundle_root=BUNDLE)
        self.service=module('ctt_workflow_service').WorkflowService(BUNDLE,self.root,self.reg,module('ctt_host').helper())
        self.mid=self.reg.ensure('s','Create and verify a JSON artifact','one')['mission_id']
        self.reg.record_intake(self.mid,'Create and verify a JSON artifact');state=self.reg.enable_pyramid(self.mid)
        # Explicit legacy graph fixture; no native inference assertion.
        self.reg.append_decision(self.mid,{'request_id':'fixture-gate','step':'gate','status':'succeeded',
            'actual_model':'fixture-only','inference_succeeded':True,'decision_valid':True,
            'intake_revision':state['workflow']['intake_revision'],
            'result':{'decision':'NEW','needs_review':False}})
        self.reg.route_task(self.mid)
        for i in range(4):
            state=self.reg.get(self.mid);cat=self.reg._catalog();gate=state['pyramid']['gate_id']
            menu=cat.menu(gate,state['workflow']['tier']);choice=next(c for c in menu['choices'] if c['eligible'])
            state=real_choice(self.reg,self.mid,cat,gate,choice['id'],'fixture-choice-'+str(i))
            if state['pyramid'].get('selection'):break
        self.service.page(state)

    def test_real_current_task_status_cannot_complete_page(self):
        cli=BUNDLE/'skills/ctt/scripts/task_cli.py'
        cmd='python3 "%s" status --mission-id "%s"' % (cli,self.mid)
        actual=subprocess.run([sys.executable,'-B',str(cli),'status','--mission-id',self.mid],
            env=dict(os.environ,HERMES_HOME=str(self.home)),capture_output=True,text=True,timeout=30,check=True)
        self.assertTrue(json.loads(actual.stdout)['ok'])
        self.reg.record_tool('s','','terminal',{'command':cmd},
            {'exit_code':actual.returncode,'output':actual.stdout},'status-read')
        event=json.loads(self.reg.journal(self.mid)[-1]['payload_json'])
        self.assertTrue(event.get('observed_bookkeeping'))
        with self.assertRaisesRegex(ValueError,'bookkeeping'):
            self.service.next(self.reg.get(self.mid),{'source_tool_call_ids':['status-read']})

    def test_status_classification_is_exact_and_not_mutation_permission(self):
        cli=BUNDLE/'skills/ctt/scripts/task_cli.py';state=self.reg.get(self.mid)
        for suffix in ('status --mission-id "%s"'%self.mid,'status --session s'):
            with self.subTest(suffix=suffix):
                payload={'tool_name':'terminal','args':{'command':'python3 "%s" %s'%(cli,suffix)},'summary':'{"exit_code":0}'}
                self.assertTrue(self.runtime._current_task_bookkeeping(payload,state,BUNDLE))
                # Inspection identification must not widen the closure exemption.
                self.assertTrue(self.runtime.tool_observation_may_mutate(payload,state,BUNDLE))
        for suffix in ('status --mission-id foreign','status --mission-id "%s" --force-new'%self.mid):
            payload={'tool_name':'terminal','args':{'command':'python3 "%s" %s'%(cli,suffix)},'summary':'{"exit_code":0}'}
            self.assertFalse(self.runtime._current_task_bookkeeping(payload,state,BUNDLE))


if __name__=='__main__':unittest.main()

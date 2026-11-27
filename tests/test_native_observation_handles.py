"""Native status exposes actual observation handles without SQL execution.
Real Registry and hooks; no provider inference is claimed by these fixtures.
"""
import json
import unittest
import test_workflow_host as host_fixture

class NativeObservationHandles(unittest.TestCase):
    def setUp(self):
        c=host_fixture.WorkflowHost();c.setUp();self.addCleanup(c.doCleanups);self.c=c
        c.ctx.hooks['pre_llm_call'](session_id='s',task_id='host-s',turn_id='first',
            user_message='Create a JSON file')
        self.r=c.host.registry();self.mid=self.r.resolve(session_id='s')['mission_id']
        self.tool=c.ctx.tools['ctt_task']

    def observe(self,cid,tool,args,result):
        self.c.ctx.hooks['post_tool_call'](session_id='s',task_id='host-s',
            tool_name=tool,args=args,result=result,tool_call_id=cid)

    def status(self):
        return json.loads(self.tool({'action':'status','mission_id':self.mid},
                                   session_id='s',task_id='host-s'))

    def test_native_status_returns_actual_check_handle_and_is_nonmutating(self):
        self.observe('write','write_file',{'path':'file.json','content':'{}'},
                     {'verified':True})
        self.observe('check','terminal',{'command':'python3 verify.py'},
                     {'exit_code':0,'output':'{"verdict":"pass"}'})
        before=self.r.get(self.mid);journal=self.r.journal(self.mid)
        self.c.ctx.hooks['pre_tool_call'](session_id='s',task_id='host-s',tool_name='ctt_task',
            args={'action':'status','mission_id':self.mid},tool_call_id='status-read')
        out=self.status()
        self.c.ctx.hooks['post_tool_call'](session_id='s',task_id='host-s',tool_name='ctt_task',
            args={'action':'status'},result=out,tool_call_id='status-read')
        rows=out['state']['observations']['items']
        check=next(x for x in rows if x['tool_call_id']=='check')
        self.assertTrue(check['eligible_for_verification'])
        self.assertTrue(check['observed_check'])
        self.assertEqual(check['tool_name'],'terminal')
        self.assertEqual(self.r.journal(self.mid),journal)
        self.assertEqual(self.r.get(self.mid)['checkpoint_version'],before['checkpoint_version'])
        result=json.loads(self.tool({'action':'verify','mission_id':self.mid,'payload':{
            'result':'pass','checks':[{'id':'file','verdict':'pass','source_tool_call_id':check['tool_call_id']}],
            'gaps':[]}},session_id='s',task_id='host-s'))
        self.assertTrue(result['ok'],result)
        self.assertEqual(result['state']['verification']['result'],'pass')

    def test_stale_handle_is_reported_as_ineligible_until_fresh_check(self):
        self.observe('check-old','terminal',{'command':'python3 verify.py'},
                     {'exit_code':0,'output':'{"verdict":"pass"}'})
        self.observe('sql-inspection','terminal',{'command':'python3 -c "import sqlite3; print(1)"'},
                     {'exit_code':0,'output':'one'})
        old=next(x for x in self.status()['state']['observations']['items'] if x['tool_call_id']=='check-old')
        self.assertFalse(old['eligible_for_verification'])
        rejected=json.loads(self.tool({'action':'verify','payload':{
            'result':'pass','checks':[{'id':'old','verdict':'pass','source_tool_call_id':'check-old'}],
            'gaps':[]}},session_id='s',task_id='host-s'))
        self.assertFalse(rejected['ok'])
        self.assertIn('stale',rejected['error'])
        self.observe('check-new','terminal',{'command':'python3 verify.py'},
                     {'exit_code':0,'output':'{"verdict":"pass"}'})
        new=next(x for x in self.status()['state']['observations']['items'] if x['tool_call_id']=='check-new')
        self.assertTrue(new['eligible_for_verification'])

    def test_compact_status_omits_raw_arguments_results_and_reports_count(self):
        private='local-only-'+('sample-'*10)
        for i in range(20):
            self.observe('read-'+str(i),'read_file',{'path':private},{'content':private})
        out=self.status()['state']['observations']
        self.assertEqual(out['total'],20)
        self.assertEqual(len(out['items']),12)
        self.assertTrue(out['has_more'])
        self.assertEqual(out['items'][-1]['tool_call_id'],'read-19')
        self.assertNotIn(private,json.dumps(out))

    def test_native_status_refuses_cross_session_without_leaking_handles(self):
        self.observe('owner-only','read_file',{'path':'local.json'},{'content':'{}'})
        out=json.loads(self.tool({'action':'status','mission_id':self.mid},
                                 session_id='other',task_id='other-host'))
        self.assertFalse(out['ok'])
        self.assertNotIn('owner-only',json.dumps(out))

    def test_actual_bundled_status_exit_zero_cannot_certify_an_artifact(self):
        import subprocess
        cli=host_fixture.B/'skills/ctt/scripts/task_cli.py'
        actual=subprocess.run(['python3','-B',str(cli),'status','--mission-id',self.mid],
                              capture_output=True,text=True,timeout=30)
        self.assertEqual(actual.returncode,0,actual.stderr)
        self.assertTrue(json.loads(actual.stdout)['ok'])
        command='python3 "'+cli.as_posix()+'" status --mission-id '+self.mid
        self.observe('actual-status','terminal',{'command':command},
                     {'exit_code':actual.returncode,'output':actual.stdout,'error':None})
        row=next(x for x in self.status()['state']['observations']['items']
                 if x['tool_call_id']=='actual-status')
        self.assertTrue(row['bookkeeping'])
        self.assertFalse(row['eligible_for_verification'])
        result=json.loads(self.tool({'action':'verify','payload':{
            'result':'pass','checks':[{'id':'not-an-artifact-check','verdict':'pass',
                                     'source_tool_call_id':'actual-status'}],'gaps':[]}},
                                     session_id='s',task_id='host-s'))
        self.assertFalse(result['ok'],result)
        self.assertIn('bookkeeping',result['error'])
        self.assertEqual(self.r.get(self.mid)['verification']['result'],'pending')

    def test_direct_observation_cannot_hide_bookkeeping_classification(self):
        cli=host_fixture.B/'skills/ctt/scripts/task_cli.py'
        command='python3 "'+cli.as_posix()+'" status --mission-id '+self.mid
        self.r.checkpoint(self.mid,'tool_observed',{
            'tool_name':'terminal','tool_call_id':'direct-status',
            'args':{'command':command},'summary':'{"exit_code":0}',
            'observed_bookkeeping':False,'observed_check':True})
        event=json.loads(self.r.journal(self.mid)[-1]['payload_json'])
        self.assertTrue(event['observed_bookkeeping'])
        with self.assertRaisesRegex(ValueError,'bookkeeping'):
            self.r.checkpoint(self.mid,'verification',{'result':'pass','checks':[
                {'id':'not-a-check','verdict':'pass','source_tool_call_id':'direct-status'}],'gaps':[]})

    def test_failed_or_plain_write_observation_is_not_verification(self):
        self.observe('write-only','write_file',{'path':'file.json'}, {'verified':True})
        self.observe('bad-check','terminal',{'command':'python3 verify.py'},
                     {'exit_code':1,'output':'{"verdict":"fail"}'})
        rows=self.status()['state']['observations']['items']
        self.assertTrue(all(not x['eligible_for_verification'] for x in rows))
        self.assertTrue(next(x for x in rows if x['tool_call_id']=='bad-check')['observed_failed'])

if __name__=='__main__':unittest.main()

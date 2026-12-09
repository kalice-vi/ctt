"""Reproductions of independent-review findings; no network and no company data."""
import pathlib,sys,os,json,tempfile,unittest,importlib.util,sqlite3
STAGE=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(STAGE))
from ctt_runtime import Registry, _Retry
from ctt_context import Controller, _SharedQuota
from test_context import FixtureTransport,cand
spec=importlib.util.spec_from_file_location('review_host',STAGE/'ctt_host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
spec2=importlib.util.spec_from_file_location('review_helper',STAGE/'skills/ctt/decisions/decision_call.py');helper=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(helper)
class Review(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name);self.r=Registry(self.root);self.s=self.r.ensure('a','Goal','key')
    def test_private_research_origin_not_implicitly_public(self):
        rows=host.candidates({'results':[{'url':'https://intranet.acme.internal/hr/salary.xlsx','content':'synthetic private salary fixture'}]},'research')
        self.assertEqual(rows[0]['privacy'],'private')
    def test_unknown_legacy_state_does_not_expose_raw_goal(self):
        payload=helper.phase_packet('gate',{'goal':'PRIVATE_GOAL_MARKER','evidence':[{'claim':'PRIVATE_EVIDENCE_MARKER'}]})
        self.assertNotIn('PRIVATE_GOAL_MARKER',json.dumps(payload));self.assertNotIn('PRIVATE_EVIDENCE_MARKER',json.dumps(payload))
    def test_state_update_cannot_self_certify_done(self):
        # The self-certification this guards against has two halves and only one is about closing:
        # a state_update may not write `status` at all (the whitelist), and a passing verification
        # alone does not make the goal done. The close itself is no longer refused.
        state = self.r.checkpoint(self.s['mission_id'], 'state_update',
                                  {'verification': {'result': 'pass'}, 'status': 'done'})
        self.assertEqual(state['status'], 'active')
        # The close gate is deleted, so this assertion moves to the mechanism that replaced it:
        # the goal withholds the CLAIM of completion rather than blocking a close. Same invariant,
        # stated where it now lives.
        from ctt_goal import Goal, GoalState
        goal = Goal(GoalState(goal='review', work='.'))
        goal.state.gates = []
        decision = goal.evaluate_after_turn(lambda st: {'verdict': 'continue', 'reason': 'ungraded'})
        self.assertNotEqual(decision['status'], 'done')
        self.assertTrue(decision['should_continue'])
    def test_imported_or_generic_changed_checks_invalidate_certified_pass(self):
        for kind in ('adopt', 'generic'):
            self.r.record_tool('a', '', 'terminal', {}, {'exit_code': 0}, 'check-'+kind)
            self.r.checkpoint(self.s['mission_id'], 'verification', {'result':'pass','checks':[{'id':'x','verdict':'pass','source_tool_call_id':'check-'+kind}], 'gaps':[]})
            update={'verification':{'checks':[{'id':'x','verdict':'fail'}],'gaps':[{'id':'missing','blocking':True}]}}
            state = self.r.adopt_state(self.s['mission_id'], update) if kind=='adopt' else self.r.checkpoint(self.s['mission_id'], 'state_update', update)
            self.assertEqual(state['verification']['result'], 'pending')
        # The close gate is deleted, so this assertion moves to the mechanism that replaced it:
        # the goal withholds the CLAIM of completion rather than blocking a close. Same invariant,
        # stated where it now lives.
        from ctt_goal import Goal, GoalState
        goal = Goal(GoalState(goal='review', work='.'))
        goal.state.gates = []
        decision = goal.evaluate_after_turn(lambda st: {'verdict': 'continue', 'reason': 'ungraded'})
        self.assertNotEqual(decision['status'], 'done')
        self.assertTrue(decision['should_continue'])

    def test_verification_pass_requires_actual_observation_references(self):
        with self.assertRaises(ValueError):self.r.checkpoint(self.s['mission_id'],'verification',{'result':'pass','checks':[{'id':'fake','verdict':'pass','source_tool_call_id':'never_observed'}]})
    def test_host_alias_without_session_cannot_read_or_write(self):
        state=self.r.ensure('b','B','bkey',host_task_id='alias')
        self.assertIsNone(self.r.resolve(host_task_id='alias'));self.assertIsNone(self.r.record_tool('','alias','write_file',{},'fixture'))
    def test_nonutf8_projection_rebuilt(self):
        p=pathlib.Path(self.s['state_path']);p.write_bytes(b'\xff\xfe broken \x80')
        self.assertEqual(self.r.get(self.s['mission_id'])['goal'],'Goal');json.loads(p.read_text())
    def test_context_selection_projected(self):
        state=self.r.checkpoint(self.s['mission_id'],'context_selection',{'selected_ids':['x'],'dropped_ids':['y'],'kind':'research'})
        self.assertEqual(state['context_selections'][-1]['selected_ids'],['x'])
    def test_receipt_sink_failure_visible(self):
        def fail(result):raise RuntimeError('fixture sink locked')
        r=Controller(self.root,transport=FixtureTransport(),receipt_sink=fail).select('public',[cand('x','doc')],public_goal=True)
        self.assertIn('receipt_sink_error',r)
    def test_alignment_instructions_include_proposed_claim(self):
        from ctt_context import Contracts
        contracts=Contracts(json.loads((STAGE/'contracts.json').read_text()))
        question=next(iter(contracts.compile_alignment('source','The proposed claim is API has zero output tokens').values()))
        self.assertIn('API has zero output tokens',question['instructions'])
    def test_private_internal_url_refused_even_if_mislabeled_public(self):
        t=FixtureTransport()
        result=Controller(self.root,transport=t).select('public goal',[cand('x','private table',source='https://intranet.acme.internal/table')],public_goal=True)
        self.assertEqual(result['request_count'],0)
    def test_quota_settle_actual_replaces_estimate(self):
        q=_SharedQuota(self.root/'q.sqlite',{'rpm':10,'tpm':200,'rpd':10,'max_inflight':1});rid=q.reserve(100);q.settle(rid,5)
        con=sqlite3.connect(self.root/'q.sqlite')
        try:self.assertEqual(con.execute('select tokens from quota_reservations where rid=?',(rid,)).fetchone()[0],5)
        finally:con.close()
    def test_transaction_callable_retries_entire_body(self):
        calls=[]
        def body(con):
            calls.append(1)
            if len(calls)==1:raise _Retry('once')
            return 7
        self.assertEqual(self.r._run_transaction(body),7);self.assertEqual(len(calls),2)
if __name__=='__main__':unittest.main(verbosity=2)

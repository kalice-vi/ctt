import importlib.util,json,pathlib,sys,tempfile,unittest,os
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));from ctt_runtime import Registry
spec=importlib.util.spec_from_file_location('phase_authority',ROOT/'skills/ctt/decisions/decision_call.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
class AuthoritativePhase(unittest.TestCase):
    def test_helper_reads_db_not_agent_modified_projection(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as temp:
            reg=Registry(pathlib.Path(temp));s=reg.ensure('s','goal','k');p=pathlib.Path(s['state_path']);s['verification']={'result':'pass','checks':[{'verdict':'pass'}]};p.write_text(json.dumps(s))
            actual=helper.load_state(p);self.assertEqual(actual['verification']['result'],'pending')
    def test_verify_without_observed_checks_rejected_before_network(self):
        with self.assertRaisesRegex(ValueError,'verification'):
            helper.phase_packet('verify',{'goal':'clock','checkpoint_version':1,'privacy':'private','verification':{'result':'pending','checks':[]}})
    def test_public_phase_packet_declares_public_to_transport(self):
        packet=helper.phase_packet('gate',{'goal':'public clock','privacy':'public'})
        self.assertEqual(packet['privacy'],'public')
    def test_public_legacy_phase_retains_goal_and_allowed_routes(self):
        packet=helper.phase_packet('close',{'goal':'public clock','privacy':'public','verification':{'result':'pass','checks':[{'id':'clock','verdict':'pass'}]}})
        self.assertEqual(packet['goal'],'public clock');self.assertIn('done',packet['criteria'])
if __name__=='__main__':unittest.main(verbosity=2)

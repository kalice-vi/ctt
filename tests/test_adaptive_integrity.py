import os,tempfile,unittest
from test_adaptive_gate_router import module,receipt

class PolicyIntegrity(unittest.TestCase):
 def test_intake_event_cannot_launder_goal_risk_to_lite(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);s=r.ensure('s','Transfer money to supplier','k');r.append_decision(s['mission_id'],receipt('gate'))
   r.checkpoint(s['mission_id'],'intake_features',{'features':{'lite_candidate':True,'high_risk':False,'external_effect':False}})
   self.assertEqual(r.route_task(s['mission_id'])['workflow']['tier'],'controlled')
 def test_new_context_risk_escalates_before_unexpected_lite_tool(self):
  with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
   r=module('ctt_runtime').Registry(t);s=r.ensure('s','Create JSON file','k');r.append_decision(s['mission_id'],receipt('gate'));s=r.route_task(s['mission_id']);self.assertEqual(s['workflow']['tier'],'lite')
   r.record_intake(s['mission_id'],'Then upload to external API')
   stale=r.route_task(s['mission_id'])['workflow']
   self.assertEqual(stale['route_source'],'main_fallback')
   self.assertTrue(stale['needs_review'])
   self.assertNotEqual(stale['tier'],'lite')
   new=receipt('gate');new['request_id']='new-gate';r.append_decision(s['mission_id'],new)
   self.assertEqual(r.route_task(s['mission_id'])['workflow']['tier'],'controlled')
 def test_invalid_feature_types_do_not_declare_lite(self):
  p=module('ctt_policy')
  w=p.select_tier({'lite_candidate':'false','high_risk':False,'external_effect':False});self.assertNotEqual(w['tier'],'lite')

if __name__=='__main__':unittest.main()

"""Standalone workflow flags retain their documented meaning."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import test_main_owned_learning as main_review

ROOT=Path(__file__).resolve().parents[1]


class StandaloneProposalFlags(unittest.TestCase):
    def setUp(self):
        self.fx=main_review.MainOwnedReview(methodName='test_review_is_authoritative_without_native_fit_inference')
        self.fx.setUp();self.addCleanup(self.fx.doCleanups)

    def test_propose_preserves_explicit_node_sequence_and_title(self):
        self.fx.reviewed('improve',findings=[{'weakness':'Repeated instruction',
            'change':'Use shorter tested sequence', 'source_tool_call_ids':['review-guide-read']}])
        cli=ROOT/'skills/ctt/scripts/task_cli.py'
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
        p=subprocess.run([sys.executable,'-B',str(cli),'workflow','--workflow-action','propose',
            '--mission-id',self.fx.mid,'--node-sequence','["contract","test"]','--title','CLI explicit guide'],
            capture_output=True,text=True,timeout=30,env=env)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        out=json.loads(p.stdout);self.assertTrue(out['ok'])
        svc=self.fx.host.service();record=svc._load_candidate(self.fx.mid,self.fx.state_now())
        self.assertEqual(record['candidate']['title'],'CLI explicit guide')
        self.assertEqual(record['candidate']['node_sequence'],['contract','test'])


if __name__=='__main__':unittest.main()

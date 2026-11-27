"""Integration safety regressions. Fixture transport is never actual inference."""
import json, pathlib, sys, tempfile, unittest, gc, warnings, shutil, os

import os
tempfile.tempdir = os.environ.get("TMPDIR") or str(pathlib.Path(__file__).resolve().parents[2])
STAGE=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(STAGE))
from ctt_context import Controller
from test_context import FixtureTransport, cand
class Safety(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'));self.root=pathlib.Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        for n in ['contracts.json','context_config.json']:shutil.copyfile(STAGE/n,self.root/n)
    def test_private_goal_blocks_even_public_candidate_upload(self):
        t=FixtureTransport({'*':{'choice':'include'}})
        r=Controller(self.root,transport=t).select('Private employer salary audit',[cand('a','public information')],public_goal=False)
        self.assertEqual(r['request_count'],0);self.assertEqual(len(t.calls),0)
    def test_local_mode_never_calls_any_transport(self):
        t=FixtureTransport({'*':{'choice':'include'}})
        r=Controller(self.root,transport=t).select('public question',[cand('a','doc')],public_goal=True,mode='local')
        self.assertEqual(r['request_count'],0);self.assertEqual(len(t.calls),0)
    def test_active_requires_explicit_enable(self):
        t=FixtureTransport({'a':{'choice':'exclude','confidence':.99}})
        r=Controller(self.root,transport=t).select('public question',[cand('a','doc')],public_goal=True,mode='active')
        self.assertEqual([x['id'] for x in r['selected']],['a']);self.assertEqual(r['dropped_ids'],[])
    def test_invalid_probability_range_retains_candidate(self):
        class Bad(FixtureTransport):
            def __call__(self,p):
                r=super().__call__(p)
                for a in r['answers'].values():a.update(choice='exclude',confidence=.99,probabilities={'include':-1,'exclude':2,'unclear':0})
                return r
        cfg=json.loads((STAGE/'context_config.json').read_text());cfg['active']['enabled']=True
        r=Controller(self.root,transport=Bad(),config=cfg).select('public q',[cand('a','doc')],public_goal=True,mode='active')
        self.assertEqual(r['dropped_ids'],[]);self.assertIn('a',r['uncertain_ids'])
    def test_unknown_answer_name_invalidates_request_before_drop(self):
        class Extra(FixtureTransport):
            def __call__(self,p):
                r=super().__call__(p);r['answers']['unexpected']={'type':'choice','choice':'exclude','confidence':.99,'probabilities':{}};return r
        cfg=json.loads((STAGE/'context_config.json').read_text());cfg['active']['enabled']=True
        r=Controller(self.root,transport=Extra({'*':{'choice':'exclude','confidence':.99}}),config=cfg).select('q',[cand('a','doc')],public_goal=True,mode='active')
        self.assertEqual(r['dropped_ids'],[]);self.assertTrue(r['invalid_answers'])
    def test_source_revision_change_invalidates_cache(self):
        t=FixtureTransport({'*':{'choice':'include'}});c=Controller(self.root,transport=t)
        c.select('q',[cand('a','doc',source='https://example.com/a',revision='v1')],public_goal=True)
        r=c.select('q',[cand('a','doc',source='https://example.com/b',revision='v2')],public_goal=True)
        self.assertEqual(r['request_count'],1)
    def test_connections_closed_after_selection(self):
        with warnings.catch_warnings(record=True) as emitted:
            warnings.simplefilter('always',ResourceWarning)
            Controller(self.root,transport=FixtureTransport()).select('q',[cand('a','doc')],public_goal=True);gc.collect()
        self.assertFalse([w for w in emitted if 'unclosed database' in str(w.message)])
if __name__=='__main__':unittest.main(verbosity=2)

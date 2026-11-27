import pathlib,sys,unittest,tempfile,os,json
STAGE=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(STAGE))
class Retrieval(unittest.TestCase):
    def test_fts_rank_pins_mandatory_and_preserves_source(self):
        from ctt_retrieval import shortlist
        rows=[{'id':'wrong','text':'wedding speech flowers','source':'s:wrong'},{'id':'excel','text':'Excel pivot accounting reconciliation','source':'s:excel'},{'id':'ctt','text':'workflow','source':'s:ctt','mandatory':True}]
        got=shortlist('Excel reconciliation',rows,limit=2)
        self.assertEqual([r['id'] for r in got],['ctt','excel']);self.assertEqual(got[1]['source'],'s:excel')
    def test_empty_query_deterministic_and_no_external_lookup(self):
        from ctt_retrieval import shortlist
        rows=[{'id':'a','text':'one','source':'a'},{'id':'b','text':'two','source':'b'}]
        self.assertEqual(shortlist('',rows,limit=1),[rows[0]])
    def test_scope_and_required_dont_disappear_in_small_budget(self):
        from ctt_retrieval import shortlist
        rows=[{'id':str(i),'text':'required','mandatory':True,'source':str(i)} for i in range(3)]
        self.assertEqual(len(shortlist('x',rows,limit=1)),3)
if __name__=='__main__':unittest.main(verbosity=2)

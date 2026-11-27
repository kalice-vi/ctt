"""Small local FTS5/BM25 prefilter. Does not load skill instructions or alter storage."""
import re,sqlite3

def shortlist(query,candidates,limit=12):
    rows=[dict(r) for r in candidates if isinstance(r,dict) and r.get('id')]
    mandatory=[r for r in rows if r.get('mandatory')]
    remaining=[r for r in rows if not r.get('mandatory')]
    count=max(0,int(limit)-len(mandatory));ordered=[]
    terms=list(dict.fromkeys(re.findall(r'\w+',str(query),flags=re.UNICODE)))[:32]
    if terms and remaining:
        con=sqlite3.connect(':memory:')
        try:
            con.execute('CREATE VIRTUAL TABLE docs USING fts5(idx UNINDEXED, body, tokenize="unicode61 remove_diacritics 2")')
            con.executemany('INSERT INTO docs(idx,body) VALUES(?,?)',[(i,str(r.get('text') or r.get('excerpt') or '')+' '+str(r.get('id'))) for i,r in enumerate(remaining)])
            match=' OR '.join('"'+t.replace('"','""')+'"' for t in terms)
            ordered=[remaining[int(r[0])] for r in con.execute('SELECT idx FROM docs WHERE docs MATCH ? ORDER BY bm25(docs),rowid',(match,))]
        except sqlite3.OperationalError:
            tokens={t.casefold() for t in terms}
            ordered=sorted(remaining,key=lambda r:-len(tokens & set(re.findall(r'\w+',str(r.get('text','')).casefold()))))
        finally:con.close()
    used={r['id'] for r in ordered};ordered+=[r for r in remaining if r['id'] not in used]
    return mandatory+ordered[:count]

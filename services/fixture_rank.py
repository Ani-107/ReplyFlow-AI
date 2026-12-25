"""Isolated synthetic snapshot for offline replay. No databases or API clients."""
from evidence import SEED,focus,rank,resolve,valid
from ingestion import vector,parts
from rag import ground
from intelligence.extract import minimize

def index():
    rows=[]
    for code,d in SEED.items():
        if d['state']!='Approved' or d['effective']>'2026-12-24' or (d.get('expires') or '9999')<='2026-12-24':continue
        for pos,(title,content) in enumerate(parts(d)):
            v=vector(title+'\n'+content,1536)
            rows.append(dict(code=code,version=d['version'],heading=title,title=d['title'],chunk_id=code+str(pos),
                section=d['section'],effective=d['effective'],expires=d.get('expires'),content=content,embedding=v))
    return rows

def draft(items,row,result):
    q=minimize(row)['body']
    query,codes=focus(q,result)
    ranking=rank(items,query,vector(query,1536))
    e=resolve(q,ranking,codes,result)
    ground(dict(row,_rag=e),result)
    return valid(e['citations'],e['sources'],q) and all(c['claim'] in result['response_body'] for c in e['citations'])

"""Isolated development benchmark. No runtime import of answers or Phase 2 split files."""
from pathlib import Path
from time import perf_counter
from statistics import mean,median
import json,os,psycopg2,uuid
from contextlib import closing
import postgres,rag
from intelligence.store import session
from seed_postgres import load
from ingestion import embed
from evidence import focus,rank,resolve,valid

root=Path(__file__).resolve().parents[1]
def connect():return psycopg2.connect(host='127.0.0.1',port=55487,user='postgres',dbname='postgres',sslmode='disable')
def evaluate():
    org,user=str(uuid.uuid4()),str(uuid.uuid4())
    os.environ.update(REPLYFLOW_ORG_ID=org,EMBEDDING_MODE='mock',RAG_TOP_K='5',RAG_CANDIDATES='10')
    postgres.connect=connect
    with closing(connect()) as db,db,db.cursor() as c:
        c.execute("insert into auth.users values(%s)",(user,))
        load(c,org,user,slug=org,limit=0)
    questions=[]
    for line in (root/'evaluation/rag-cases.txt').read_text(encoding='utf8').splitlines():
        codes,kind,q=line.split('|')
        questions.append(([f'BN-{int(x):02}' for x in codes.split(',') if x!='-'],kind,q))
    with session(user,None) as s:
        rag.ensure(s)
        rag.publish(s,rag.rows(s))
        for i,title,text,expiry in [(17,'Travel waiver','Old travel waiver for all customers.','2026-01-02'),(18,'Cancellation exception','Cancellation always incurs a fee.',None)]:
            d=dict(id=f'BN-{i}',title=title,section='Fixture',version=1,state='Approved',text=text,author='Tester',effective='2026-01-01',expires=expiry)
            rag.save(s,d)
            rag.publish(s,[d])
        all_items=rag.chunks(s,rag.rows(s))
        assert not any(x['code']=='BN-17' for x in all_items)
        results={}
        details={}
        for method in ('keyword','vector','hybrid'):
            data=[]
            for i,(gold,kind,q) in enumerate(questions):
                items=[x for x in all_items if x['code']!='BN-18' or kind=='conflict']
                start=perf_counter()
                query,codes=focus(q)
                v=[] if method=='keyword' else embed([query or 'clarification'],{'tokens':0})[0]
                ranking=rank(items,query,v,method,rag.pg_rank(s,items,method))
                ms=(perf_counter()-start)*1000
                result=resolve(q,ranking,codes,conflict=rag.conflicts(items,q,codes))
                total=(perf_counter()-start)*1000
                hits=[x['code'] for x in result['sources']]
                correct=[j+1 for j,x in enumerate(hits) if x in gold]
                citations=result['citations']
                supported=[valid([c],result['sources'],q) and c['code'] in gold and c['claim'] in result['answer'] for c in citations]
                expected={'fact':'Grounded','clarify':'Needs clarification','conflict':'Policy conflict','manager':'Manager review required'}.get(kind,'Insufficient evidence')
                data.append(dict(id=i+1,relevant=len(gold),hits=len(correct),rr=1/min(correct) if correct else 0,
                    cited=len(citations),valid=sum(valid([c],result['sources'],q) for c in citations),supported=sum(supported),
                    manager=(result['state'] in ('Policy conflict','Manager review required'))==(kind in ('manager','conflict')),
                    stop=kind in ('stop','manager','conflict','expired'),state=result['state'],expected=expected,
                    latency=ms,total=total))
                if method=='hybrid' and i==7:
                    (root/'docs/rag-example.json').write_text(json.dumps(result,indent=2),encoding='utf8')
            details[method]=data
            for split,group in [('development',data[:40]),('validation',data[40:]),('combined',data)]:
                pos=[d for d in group if d['relevant']]
                neg=[d for d in group if d['stop']]
                ans=[d for d in group if d['cited']]
                supported=sum(d['supported'] for d in ans)
                claims=sum(d['cited'] for d in ans)
                results[method+'_'+split]=dict(n=len(group),recall5=mean(d['hits']/d['relevant'] for d in pos),
                    precision5=mean(d['hits']/5 for d in pos),mrr=mean(d['rr'] for d in pos),
                    citation_validity=sum(d['valid'] for d in ans)/claims,citation_accuracy=supported/claims,
                    citation_coverage=sum(d['cited']>0 for d in group if not d['stop'])/sum(not d['stop'] for d in group),
                    groundedness_proxy=mean(d['supported']==d['cited'] and not d['stop'] for d in ans),
                    unsupported_claim_rate=1-supported/claims,abstention=mean(not d['cited'] for d in neg),
                    escalation_accuracy=mean(d['manager'] for d in group),median_retrieval_ms=median(d['latency'] for d in group),
                    median_end_to_end_ms=median(d['total'] for d in group),embedding_tokens=0,generation_tokens=0,
                    state_errors=[d['id'] for d in group if d['state']!=d['expected']],
                    missed=[d['id'] for d in pos if d['hits']<d['relevant']])
        (root/'evaluation/rag-audit-results.json').write_text(json.dumps(details,indent=2),encoding='utf8')
        from bench9 import digest,sources
        from datetime import datetime,timezone
        proof=dict(hash=digest(sources()+[root/'evaluation/rag-audit-results.json']),at=datetime.now(timezone.utc).isoformat())
        (root/'evaluation/retrieval-proof.json').write_text(json.dumps(proof))
        (root/'docs/rag-results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
        for k,v in results.items():
            if 'combined' in k: print(k,v)
if __name__=='__main__':evaluate()

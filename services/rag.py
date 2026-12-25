import json, time, os, re
from datetime import datetime,timezone,date
from zoneinfo import ZoneInfo
from fastapi import HTTPException,Depends
from pydantic import BaseModel, Field, ConfigDict
from ingestion import settings,parts,clean,digest,embed,parse,Upload,words
from evidence import rank,focus,resolve,SEED,valid,topics
from intelligence.store import session,Store
from knowledge import library

def today():
    return datetime.now(ZoneInfo('America/Los_Angeles')).date().isoformat()

def ensure(s):
    if s.repo:
        s.sql("select pg_advisory_xact_lock(hashtext(?))",'kb'+s.org)
        return
    s.sql("create table if not exists document_ingestion_jobs(org_id,code,version,status,expires,indexed,actor, primary key(org_id,code,version))")
    s.sql("create table if not exists knowledge_chunks(org_id,code,version,chunk_id,position,heading,content,digest,model,dims,embedding, primary key(org_id,chunk_id))")
    s.sql("create table if not exists retrieval_logs(org_id,actor,started,latency,hits,tokens)")
    if not s.sql('select 1 from document_ingestion_jobs where org_id=?',s.org).fetchone() and settings()[0].startswith('local'):
        publish(s,[d for d in library(s.c,s.org) if d['state']=='Approved'])

def rows(s):
    jobs={(x['code'],x['version']):dict(x) for x in s.sql('select * from document_ingestion_jobs where org_id=?',s.org).fetchall()}
    docs=s.repo.docs() if s.repo else library(s.c,s.org)
    counts={(x['code'],x['version']):x for x in s.sql('select code,version,count(*) as n,min(model) as m,min(dims) as d from knowledge_chunks where org_id=? group by code,version',s.org).fetchall()}
    active=set()
    for d in docs:
        key=(d['id'],d['version'])
        j=jobs.get(key,{})
        count=counts.get(key)
        status=j.get('status','Outdated' if d['state']=='Approved' else 'Draft')
        d.update(expires=j.get('expires'),indexed=j.get('indexed'),chunks=count['n'] if count else 0,active=False)
        if d['effective']:d['effective']=str(d['effective'])
        if d['state']=='Approved' and d['effective']<=today():
            if d['id'] in active or (d['expires'] and d['expires']<=today()) or not count or (count['m'],count['d'])!=settings():
                if status=='Indexed':status='Outdated'
            active.add(d['id'])
            d['active']=status=='Indexed'
        d['index_status']=status
    return docs

def fingerprint(docs):
    return digest(str([(x['id'],x['version'],x['indexed'],x['expires']) for x in docs if x['active']]))

def job(s,d,status):
    s.sql("""insert into document_ingestion_jobs(org_id,code,version,status,expires,indexed,actor) values(?,?,?,?,?,?,?)
    on conflict(org_id,code,version) do update set status=excluded.status,expires=excluded.expires,indexed=excluded.indexed,actor=excluded.actor""",
    s.org,d['id'],d['version'],status,d.get('expires'),datetime.now(timezone.utc).isoformat() if status=='Indexed' else None,s.user)
    if s.repo:s.repo.audit('knowledge_'+status,d['id'],d['version'])

def publish(s,docs,paid=False):
    model,dims=settings()
    meter={'tokens':0}
    cache={r['digest']:r['embedding'] for r in s.sql("select digest,embedding from knowledge_chunks where org_id=? and model=? and dims=?",s.org,model,dims).fetchall()}
    pending=[]
    for d in docs:
        for i,(title,text) in enumerate(parts(d)):
            if len(text)>8000:raise HTTPException(422,'Divide this long clause into smaller sections before indexing')
            key=digest(title+'\n'+text)
            cid=digest(f"{s.org}:{d['id']}:{d['version']}:{i}:{key}")
            pending.append((d,i,title,text,key,cid))
    new={k:t+'\n'+x for _,_,t,x,k,_ in pending if k not in cache}
    if new:
        vectors=embed(list(new.values()),meter,paid)
        cache.update({k:json.dumps(v) for k,v in zip(new,vectors)})
    for d in docs:
        job(s,d,'Indexed')
        s.sql('delete from knowledge_chunks where org_id=? and code=? and version=?',s.org,d['id'],d['version'])
    for d,i,title,text,key,cid in pending:
        s.sql("""insert into knowledge_chunks(org_id,code,version,chunk_id,position,heading,content,digest,model,dims,embedding)
         values(?,?,?,?,?,?,?,?,?,?,?)""",s.org,d['id'],d['version'],cid,i,title,text,key,model,dims,cache[key])
    return dict(chunks=len(pending),embedded=len(new),**meter)

def chunks(s,docs):
    active={(d['id'],d['version']):d for d in docs if d['active']}
    result=[]
    for row in s.sql("select * from knowledge_chunks where org_id=? order by code,position",s.org).fetchall():
        d=active.get((row['code'],row['version']))
        if not d:continue
        x=dict(row)
        if not s.repo:x['embedding']=json.loads(x['embedding'])
        x.update({k:d.get(k) for k in ('title','section','effective','expires')})
        result.append(x)
    return result

def pg_rank(s,items,method='hybrid'):
    def search(query,v,n):
        if not items:return [],[]
        ids=[x['chunk_id'] for x in items]
        base=" from knowledge_chunks where org_id=? and chunk_id=any(?) "
        a=[] if method=="keyword" else s.sql("select chunk_id"+base+"order by embedding operator(extensions.<=>) ?::extensions.vector,code,position limit ?",s.org,ids,json.dumps(v),n).fetchall()
        terms=' | '.join(dict.fromkeys(words(query))) or 'unknown'
        b=[] if method=="vector" else s.sql("select chunk_id,ts_rank_cd(setweight(to_tsvector('english',heading),'A') || setweight(to_tsvector('english',content),'D'),to_tsquery('english',?)) as score"+base+"and keywords @@ to_tsquery('english',?) order by score desc,code,position limit ?",terms,s.org,ids,terms,n).fetchall()
        return [r['chunk_id'] for r in a],[r['chunk_id'] for r in b]
    return search

def limit(s):
    n=s.sql('select count(*) as n from retrieval_logs where org_id=? and actor=? and started>?',s.org,s.user,time.time()-60).fetchone()['n']
    if n>=int(os.getenv("RAG_MINUTE_LIMIT","30")):raise HTTPException(429,"Wait before searching again")

def record(s,ms,hits,tokens):
    s.sql('insert into retrieval_logs values(?,?,?,?,?,?)',s.org,s.user,time.time(),ms,hits,tokens)

def retrieve(s,q,ai=None,paid=False,category=None,method='hybrid'):
    start=time.perf_counter()
    ensure(s)
    limit(s)
    docs=rows(s)
    items=chunks(s,docs)
    if category: items=[x for x in items if x['section']==category]
    query,codes=focus(q,ai)
    meter={'tokens':0}
    v=[] if method=='keyword' else embed([query or 'clarification'],meter,paid)[0]
    r=rank(items,query,v,method,pg_rank(s,items,method) if s.repo else None)
    conflict=conflicts(items,q,codes)
    out=resolve(q,r,codes,ai,conflict)
    ms=round((time.perf_counter()-start)*1000,2)
    out.update(latency=ms,tokens=meter['tokens'],model=settings()[0],fingerprint=fingerprint(docs))
    record(s,ms,len(r['sources']),meter['tokens'])
    return out

def check(s,row,body):
    evidence=row.get('evidence')
    if not evidence:return None
    ensure(s)
    docs=rows(s)
    if fingerprint(docs)!=evidence['fingerprint']:return 'Outdated'
    if body.strip()!=row.get('supported_body','').strip():return 'Validation failed'
    current={x['chunk_id']:x for x in chunks(s,docs)}
    for x in evidence['sources']:
        actual=current.get(x['chunk_id'])
        if not actual or x['excerpt']!=actual['content'][:2200] or any(x[k]!=actual[k] for k in ('code','version','heading','title')):return 'Validation failed'
    if not valid(evidence['citations'],evidence['sources'],row['body']):return 'Validation failed'
    if any(c['claim'] not in body for c in evidence['citations']):return 'Validation failed'
    if evidence['state']=='Grounded' and not evidence['citations']:return 'Validation failed'
    return evidence['state']

def guard(s,row,action,body):
    if action=='approve' and check(s,row,body) in ('Outdated','Validation failed','Policy conflict'):
        raise HTTPException(409,'Draft evidence changed. Regenerate or escalate before approval.')

class Question(BaseModel):
    model_config=ConfigDict(extra='forbid')
    question:str=Field(min_length=1,max_length=1500)
    category:str|None=None
    method:str=Field(default='hybrid',pattern='^(keyword|vector|hybrid)$')

class Operation(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action:str=Field(pattern='^(create|submit|approve|archive|reindex)$')
    code:str=''
    version:int=0
    title:str=Field(default='',max_length=120)
    section:str=Field(default='',max_length=60)
    text:str=Field(default='',max_length=12000)
    effective:date|None=None
    expires:date|None=None

def manager(s):
    if s.repo and not s.repo.manager:raise HTTPException(403,'Manager access required')

def save(s,d):
    if s.repo:
        if d['version']==1:s.sql('insert into knowledge_documents(org_id,code,title,section) values(?,?,?,?)',s.org,d['id'],d['title'],d['section'])
        s.sql("""insert into knowledge_document_versions(org_id,document_id,version,body,author,state,effective)
        select org_id,id,?,?,?,?,? from knowledge_documents where org_id=? and code=?""",d['version'],d['text'],d['author'],d['state'],d['effective'],s.org,d['id'])
    else:s.sql("insert into knowledge values(?,?,?,?)",s.org,d['id'],d['version'],json.dumps(d))

def manage(s,b):
    manager(s)
    docs=rows(s)
    if b.action=='create':
        key='BN-'+str(max([int(x['id'][3:]) for x in docs]+[16])+1)
        d=dict(id=key,title=clean(b.title),section=clean(b.section),text=clean(b.text),version=1,state='Draft',effective=None,synthetic=True)
    elif b.action=='reindex':
        targets=[x for x in docs if x['state']=='Approved' and x['index_status']!='Archived' and (not b.code or x['id']==b.code)]
        if not targets:raise HTTPException(404,'No approved versions')
        return publish(s,targets)
    else:
        d=next((x for x in docs if x['id']==b.code),None)
        if not d or d['version']!=b.version:raise HTTPException(409,'Refresh this document')
        if b.action=='archive':
            for x in docs:
                if x['id']==b.code:job(s,x,'Archived')
            return {'status':'Archived'}
        if d['state']!='Draft':raise HTTPException(409,'Draft required')
        if b.action=='submit' and d['index_status']=='Draft':
            job(s,d,'Pending approval')
            return {'status':'Pending approval'}
        if b.action!='approve' or d['index_status']!='Pending approval' or not b.effective or (b.expires and b.expires<=b.effective):
            raise HTTPException(422,'Submit for review and check the effective dates')
        job(s,d,'Outdated')
        d.update(state='Approved',version=d['version']+1,effective=str(b.effective),expires=str(b.expires) if b.expires else None)
    d.update(author=s.repo.account['name'] if s.repo else 'Demo manager',created=datetime.now(timezone.utc).isoformat())
    save(s,d)
    if d['state']=='Approved':publish(s,[d])
    else:job(s,d,'Draft')
    return {'id':d['id']}

def install_rag(app,auth,local):
    @app.post('/api/knowledge/upload')
    def upload(b:Upload,user=Depends(auth)):
        with session(user,local) as s:
            manager(s)
            return {'text':parse(b)}
    @app.post('/api/knowledge/ingest')
    @app.post('/api/knowledge/reindex')
    def ingest(b:Operation,user=Depends(auth)):
        with session(user,local) as s:
            ensure(s)
            return manage(s,b)
    @app.get('/api/knowledge/indexing-status')
    @app.get('/api/knowledge/documents')
    def documents(user=Depends(auth)):
        with session(user,local) as s:
            ensure(s)
            return rows(s)
    @app.get('/api/knowledge/documents/{code}')
    def document(code:str,user=Depends(auth)):
        found=[d for d in documents(user) if d['id']==code]
        if not found:raise HTTPException(404,'Unknown document')
        return found
    @app.get('/api/knowledge/documents/{code}/chunks')
    def sections(code:str,user=Depends(auth)):
        with session(user,local) as s:
            ensure(s)
            return [{k:v for k,v in x.items() if k not in ('embedding','keywords','org_id')} for x in chunks(s,rows(s)) if x['code']==code]
    @app.post('/api/knowledge/search')
    @app.post('/api/rag/retrieve')
    @app.post('/api/rag/generate')
    def ask(b:Question,user=Depends(auth)):
        with session(user,local) as s:
            return retrieve(s,clean(b.question),category=b.category,method=b.method)
    @app.get('/api/rag/citations/{email}')
    def citations(email:str,user=Depends(auth)):
        if not re.fullmatch('M[0-9]{4}',email):raise HTTPException(404)
        with session(user,local) as s:
            row=s.get(email)
            return dict(evidence=row.get('evidence'),state=check(s,row,row['draft']))
    @app.get('/api/rag/metrics')
    def metrics(user=Depends(auth)):
        with session(user,local) as s:
            ensure(s)
            return dict(s.sql('select count(*) as requests,sum(tokens) as embedding_tokens,avg(latency) as mean_ms from retrieval_logs where org_id=? and actor=?',s.org,s.user).fetchone())

def ground(row,result):
    e=row['_rag']
    result['evidence']=e
    from intelligence.scope import scope,clarify
    if 'extracted_fields' in result:
        e['requirements']=scope(row,result)
        if e['state'] not in ('Policy conflict','Validation failed'):
            clarify(row,result,e['requirements'])
    if result['classification']=='Spam' or result['escalation_required']:
        # A scope limit can accompany a refusal. Never release a held request.
        if (result['classification']=='Pricing' and e['state']=='Manager review required'
                and re.search(r'warehouse|industrial',row['body'],re.I)
                and 'cannot confirm a price' in (result['response_body'] or '')):
            source=next((x for x in e['sources'] if x['code']=='BN-06'),None)
            from evidence import public_fact
            fact=public_fact(source,row['body']) if source else ''
            if fact and fact in source['excerpt']:
                cite={k:source[k] for k in ('code','version','title','heading','chunk_id')}
                e.update(citations=[dict(cite,excerpt=fact,claim=fact)],answer=fact)
                result['response_body']=result['response_body'].replace('A manager',fact+' A manager')
                return
        e.update(state='Manager review required',citations=[],answer='')
        return
    if e['state'] in ('Manager review required','Policy conflict','Validation failed'):
        result.update(escalation_required=True,escalation_reason=e['state'],recommended_action='Manager review required')
    if e['citations']:
        from intelligence.generate import NEXT
        facts=' '.join(c['claim'] for c in e['citations'])
        result['response_body']=result['response_body'].replace(NEXT,facts+' '+NEXT)

def conflicts(items,q,codes):
    return any((x['code'] in codes and x['content']!=SEED[x['code']]['text']) or
        (x['code'] not in SEED and set(topics(x['title']+' '+x['content']))&set(topics(q))) for x in items)

"""Manager-only storage of redacted evaluation outputs. No reference labels."""
import json,os,subprocess,sys
from pathlib import Path
from typing import Literal
from uuid import uuid4,UUID
from datetime import datetime,timezone
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field,ConfigDict
from intelligence.store import session,decode

worker=Path(__file__).with_name('bench9.py')

class Run(BaseModel):
    model_config=ConfigDict(extra='forbid')
    split:Literal['development','validation','both']

class Review(BaseModel):
    model_config=ConfigDict(extra='forbid')
    item:str=Field(max_length=32)
    revision:int=Field(ge=0)
    decision:Literal['Confirmed defect','Dispute label','Needs expert review','Accepted behavior']

def now():
    return datetime.now(timezone.utc).isoformat()

def ensure(s):
    if s.repo:
        if not s.repo.manager:raise HTTPException(403,'Manager access required')
    else:
        s.sql('create table if not exists evaluation_reports(org_id,id,actor,created,summary,payload,primary key(org_id,id))')
        s.sql('create table if not exists evaluation_reviews(org_id,report_id,actor,created,item,revision,decision,primary key(org_id,report_id,item,revision))')

def detail(s,key):
    ensure(s)
    x=s.sql('select * from evaluation_reports where org_id=? and id=?',s.org,key).fetchone()
    if not x:raise HTTPException(404,'Run not found')
    reviews=s.sql('select actor,created,item,revision,decision from evaluation_reviews where org_id=? and report_id=? order by created,revision',s.org,key).fetchall()
    return dict(id=key,created=x['created'],actor=x['actor'],summary=decode(x['summary']),cases=decode(x['payload']),reviews=list(map(dict,reviews)))

def execute(split):
    if not worker.is_file() or not (worker.parent.parent/"evaluation/policy-9.1.json").is_file():raise HTTPException(503,'Install the offline validation overlay on an isolated test server.')
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','PATH','TEMP','TMP','LOCALAPPDATA','USERPROFILE','APPDATA')}
    env.update(AI_MODE='mock',EMBEDDING_MODE='mock',REPLYFLOW_MODE='mock',PYTHONUTF8='1')
    try:
        job=subprocess.run([sys.executable,str(worker),split],env=env,capture_output=True,timeout=50,check=True)
        return json.loads(job.stdout)
    except (subprocess.SubprocessError,ValueError,OSError):
        raise HTTPException(503,'Offline run failed. Verify the benchmark and rerun the validation scripts.')

def install(app,auth,local):
    path='/api/evaluations'
    @app.get(path)
    def history(user=Depends(auth)):
        with session(user,local) as s:
            ensure(s)
            rows=s.sql('select id,created,summary from evaluation_reports where org_id=? order by created desc',s.org).fetchall()
            return [dict(id=r['id'],created=r['created'],summary=decode(r['summary'])) for r in rows]

    @app.post(path)
    def run(req:Run,user=Depends(auth)):
        with session(user,local) as s:ensure(s)
        result=execute(req.split)
        key=str(uuid4())
        with session(user,local) as s:
            ensure(s)
            s.sql('insert into evaluation_reports(org_id,id,actor,created,summary,payload) values(?,?,?,?,?,?)',s.org,key,s.user,now(),json.dumps(result['summary']),json.dumps(result['cases']))
            if s.repo:s.repo.audit('evaluation_created',key,1)
            return detail(s,key)

    @app.get(path+'/{key}')
    def read(key:UUID,user=Depends(auth)):
        with session(user,local) as s:return detail(s,str(key))

    @app.post(path+'/{key}')
    def review(key:UUID,req:Review,user=Depends(auth)):
        with session(user,local) as s:
            k=str(key)
            report=detail(s,k)
            if req.item not in {c['id'] for c in report['cases']}:raise HTTPException(404,'Unknown case')
            revision=sum(r['item']==req.item for r in report['reviews'])
            if revision!=req.revision:raise HTTPException(409,'Reload this review')
            cursor=s.sql('insert into evaluation_reviews(org_id,report_id,actor,created,item,revision,decision) values(?,?,?,?,?,?,?) on conflict do nothing',s.org,k,s.user,now(),req.item,revision+1,req.decision)
            if cursor.rowcount!=1:raise HTTPException(409,'Concurrent review')
            if s.repo:s.repo.audit('evaluation_reviewed',k,revision+1)
            return detail(s,k)

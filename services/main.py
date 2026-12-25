import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from core import transition
from simulation import GUIDE, seed, read
from intelligence.routes import install,DEMO,demo_user
from fastapi import Response,Depends
import knowledge
from runtime import session_path

app = FastAPI(docs_url=None, redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost","127.0.0.1","testserver",os.getenv("BACKEND_URL","").removeprefix("https://") or "localhost"])
DB = os.getenv("REPLYFLOW_DB", str(Path(__file__).with_name("simulation-v2.sqlite")))
TENANT="brightnest"


def normalized(data):
    row=json.loads(data)
    if "sent" in row:
        row["approved"]=row.pop("sent")
    return row

def connect():
    db = sqlite3.connect(session_path.get() or DB, timeout=10)
    db.row_factory=sqlite3.Row
    db.execute("BEGIN IMMEDIATE")
    db.execute("CREATE TABLE IF NOT EXISTS threads (tenant text,id integer,data text,primary key(tenant,id))")
    if not db.execute("SELECT 1 FROM threads WHERE tenant=?", (TENANT,)).fetchone():
        db.executemany("INSERT INTO threads VALUES(?,?,?)", [(TENANT,r["id"],json.dumps(r)) for r in seed()])
        db.execute("INSERT INTO threads VALUES('other',501,'{}')")
    knowledge.initialize(db,TENANT)
    return db


class Change(BaseModel):
    checks:list[str]=Field(default_factory=list,max_length=20)
    note:str=Field(default='',max_length=600)
    category:str='Other' 
    action: str
    value: str = Field(default="", max_length=4000)
    version: int


@app.get("/api/state")
def state(response:Response):
    if not session_path.get():response.set_cookie('rf_demo',DEMO,httponly=True,samesite='strict',path='/api')
    with closing(connect()) as db, db:
        rows=db.execute("SELECT data FROM threads WHERE tenant=? ORDER BY id",(TENANT,))
        return dict(demo=bool(session_path.get()),rows=[normalized(r[0]) for r in rows],guide=GUIDE,documents=knowledge.library(db,TENANT),summary=read('summary.json'),now=datetime.now(timezone.utc))


@app.post("/api/threads/{key}")
def change(key:int, body:Change,user=Depends(demo_user)):
    with closing(connect()) as db, db:
        record=db.execute("SELECT data FROM threads WHERE tenant=? AND id=?",(TENANT,key)).fetchone()
        if not record:
            raise HTTPException(404,"Unknown inquiry")
        row=normalized(record[0])
        if row["version"]!=body.version:
            raise HTTPException(409,"This inquiry changed. Reload before continuing.")
        try:
            from rag import guard, Store
            guard(Store(db,TENANT,"local-reviewer",None),row,body.action,body.value)
            import reviews
            s=Store(db,TENANT,user,None)
            s.tid=key
            old,p,handled=reviews.prepare(s,row,body)
            if not handled:
                if row['hold'] and body.action in ('approve','reject'):
                    from postgres import HOLD_REPLY
                    reviews.need(row['kind']!='Spam' and row['status']=='Escalated')
                    row.update(approved=body.action=='approve',status='Approved' if body.action=='approve' else 'Rejected',version=row['version']+1,draft=HOLD_REPLY,due='')
                    row['history'].append(dict(action=body.action,actor=user,at=reviews.now().isoformat(),revision=row['version']))
                else:transition(row,body.action,body.value)
            reviews.finish(s,row,body,old,p)
        except ValueError as error:
            raise HTTPException(422,str(error)) from error
        db.execute("UPDATE threads SET data=? WHERE tenant=? AND id=?",(json.dumps(row),TENANT,key))
        return row

@app.post("/api/knowledge/{key}")
def update_document(key:str, body:knowledge.Revision):
    with closing(connect()) as db, db:
        return knowledge.revise(db,TENANT,key,body)

from fastapi import Depends
from uuid import UUID

class Management(BaseModel):
    action: str
    value: str = Field(default="",max_length=100)
    target: UUID | None = None

def database_app():
    from identity import identity
    from postgres import workspace
    live=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    live.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","testserver",os.getenv("BACKEND_URL","").removeprefix("https://") or "localhost"])

    @live.get("/api/state")
    def live_state(user=Depends(identity)):
        with workspace(user) as repo:
            return repo.state()

    @live.post("/api/threads/{key}")
    def live_change(key:int,body:Change,user=Depends(identity)):
        with workspace(user) as repo:
            return repo.change(key,body)

    @live.post("/api/knowledge/{key}")
    def live_document(key:str,body:knowledge.Revision,user=Depends(identity)):
        with workspace(user) as repo:
            return repo.revise(key,body)

    @live.post("/api/manage")
    def live_manage(body:Management,user=Depends(identity)):
        with workspace(user) as repo:
            return repo.manage(body)
    install(live,identity)
    return live

mode=os.getenv("REPLYFLOW_MODE","mock")
if mode=="supabase":
    if not all(os.getenv(k) for k in ["SUPABASE_URL","SUPABASE_PUBLISHABLE_KEY","DATABASE_URL","REPLYFLOW_ORG_ID","PGSSLROOTCERT"]) or not os.environ["SUPABASE_URL"].startswith("https://"):
        raise RuntimeError("Missing or invalid Supabase configuration. Mock fallback disabled.")
    UUID(os.environ["REPLYFLOW_ORG_ID"])
    app=database_app()
elif mode=="mock":
    install(app,demo_user,connect)
else:
    raise RuntimeError("Unknown REPLYFLOW_MODE")

@app.middleware("http")
async def prevent_cache(request,call_next):
    if request.headers.get("x-replyflow-mode",mode)!=mode:
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail":"Frontend and backend mode mismatch."},status_code=503)
    response=await call_next(request)
    response.headers["Cache-Control"]="private, no-store"
    return response

import runtime
runtime.install(app,connect)

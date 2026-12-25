"""Test-only Auth protocol double. No real accounts or hosted database access."""
import os
from contextlib import closing
from uuid import uuid4
import psycopg2
import uvicorn
from fastapi import FastAPI,Request,HTTPException
from fastapi.middleware.cors import CORSMiddleware
import postgres
from main import database_app
from seed_postgres import load

def start():
    user,org=str(uuid4()),str(uuid4())
    token=str(uuid4())
    def local():
        return psycopg2.connect("host=127.0.0.1 port=55487 dbname=postgres user=postgres sslmode=disable connect_timeout=4")
    with closing(local()) as db,db,db.cursor() as c:
        c.execute("insert into auth.users values(%s)",(user,))
        load(c,org,user,slug=org)
        c.execute("update organizations set name='BrightNest' where id=%s",(org,))
    os.environ.update(REPLYFLOW_ORG_ID=org,SUPABASE_URL="http://127.0.0.1:8136",SUPABASE_PUBLISHABLE_KEY="sb_publishable_fixture")
    postgres.connect=local
    # The disposable PGlite socket has one underlying connection.
    import threading
    from contextlib import contextmanager
    lock=threading.Lock()
    original=postgres.workspace
    @contextmanager
    def sequential(user):
        with lock,original(user) as repo:
            yield repo
    postgres.workspace=sequential
    app=FastAPI()
    app.add_middleware(CORSMiddleware,allow_origins=["http://127.0.0.1:3011"],allow_methods=["*"],allow_headers=["*"])
    record=dict(id=user,email="tester@example.com",role="authenticated",aud="authenticated",app_metadata={},user_metadata={},created_at="2026-01-01T00:00:00Z",is_anonymous=False)
    @app.api_route("/auth/v1/{route}",methods=["GET","POST","PUT"])
    def auth(route:str,request:Request):
        if route=="token":
            return dict(access_token=token,token_type="bearer",refresh_token=str(uuid4()),expires_in=3600,user=record)
        if route=="signup":
            return record
        if route in ("recover","logout"):
            return {}
        if route=="user" and request.headers.get("authorization")=="Bearer "+token:
            return record
        raise HTTPException(401)
    app.mount("/",database_app())
    uvicorn.run(app,host="127.0.0.1",port=8136,access_log=False)

if __name__=="__main__":
    start()

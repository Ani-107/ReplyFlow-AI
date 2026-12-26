"""Run only against disposable tests/postgres.mjs. Never uses a hosted URL."""
from uuid import uuid4
from contextlib import closing
import os
import psycopg2
from fastapi.testclient import TestClient
from main import database_app
import postgres
from identity import identity
from seed_postgres import load

DSN="host=127.0.0.1 port=55487 dbname=postgres user=postgres sslmode=disable connect_timeout=5"
def conn():
    return psycopg2.connect(DSN)
admin,manager,employee,other,org,borg,outsider=[str(uuid4()) for _ in range(7)]
os.environ["AI_MODE"]="mock"
os.environ["REPLYFLOW_ORG_ID"]=org
postgres.connect=conn
server=database_app()
client=TestClient(server)
def as_user(user):
    server.dependency_overrides[identity]=lambda:user
def post(path,action,version=1,value="",**more):
    if action=='approve' and path.startswith('threads/') and 'checks' not in more:
        more['checks']=ok(client.get('/api/reviews/M'+path.split('/')[1].zfill(4)))['assessment']['checks']
    return client.post("/api/"+path,json=dict(action=action,version=version,value=value,**more))
def ok(response):
    assert response.status_code==200,(response.status_code,response.text[:160])
    return response.json()
def state():
    return ok(client.get("/api/state"))
with closing(conn()) as db,db,db.cursor() as c:
    c.execute("select count(*) from pg_tables where schemaname='public' and rowsecurity")
    assert c.fetchone()[0]==35
    c.executemany("insert into auth.users(id) values (%s)",[(p,) for p in (admin,manager,employee,other,outsider)])
    for _ in range(2):
        load(c,org,admin,employee,manager,slug=org)
    load(c,borg,other,slug=borg,limit=2)
    for table,n in [("email_threads",500),("customers",500),("emails",640),("knowledge_documents",16),("knowledge_document_versions",16),("inquiry_classifications",500),("extracted_requirements",500)]:
        c.execute(f"select count(*) from {table} where org_id=%s",(org,))
        assert c.fetchone()[0]==n,table
    print("35 RLS tables, two imports, 500 customers, 500 threads, 640 messages, 16 documents, organization B")
    db.commit()
    for user,n in [(admin,500),(manager,500),(employee,500),(other,2),(outsider,0)]:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub',%s,true)",(user,))
        c.execute("select count(*) from email_threads")
        assert c.fetchone()[0]==n
        c.execute("select count(*) from email_threads where org_id=%s",(org if user==other else borg,))
        assert c.fetchone()[0]==0
        db.commit()
    for role,query in [("anon","select * from customers"),("authenticated","update organization_members set role='ADMIN'"),("authenticated","delete from audit_logs"),("authenticated","update audit_logs set action='x'")]:
        c.execute("set local role "+role)
        try:
            c.execute(query)
            raise AssertionError(query)
        except psycopg2.errors.InsufficientPrivilege:
            db.rollback()
    print("Authenticated organization visibility, outsider, anonymous access, mutation denial")
assert client.get("/api/state").status_code==401
as_user(other)
assert client.get("/api/state").status_code==403
as_user(outsider)
assert client.get("/api/state").status_code==403
as_user(admin)
from pathlib import Path
from unittest.mock import patch
if (Path(__file__).resolve().parents[1]/'evaluation').exists():
    report=ok(client.post('/api/evaluations',json={'split':'validation'}))
else:
    # Exercise access controls on a synthetic report without exposing the private suite.
    assert client.post('/api/evaluations',json={'split':'validation'}).status_code==503
    print('Public checkout: private worker unavailable as expected. Using a report fixture for RLS.')
    fixture=dict(summary={'split':'validation'},cases=[dict(id='PUBLIC01',issues=['Safety'])])
    with patch('evaluation_center.execute',return_value=fixture):
        report=ok(client.post('/api/evaluations',json={'split':'validation'}))
url='/api/evaluations/'+report['id']
as_user(employee)
assert client.get(url).status_code==403
assert client.post('/api/evaluations',json={'split':'both'}).status_code==403
as_user(manager)
vote=dict(item=report['cases'][0]['id'],revision=0,decision='Needs expert review')
assert ok(client.post(url,json=vote))['reviews'][0]['actor']==manager
assert client.post(url,json=vote).status_code==409
os.environ['REPLYFLOW_ORG_ID']=borg
as_user(other)
assert client.get(url).status_code==404
assert client.post(url,json=vote).status_code==404
assert ok(client.get('/api/evaluations'))==[]
os.environ['REPLYFLOW_ORG_ID']=org
print('Manager history, employee denial, foreign report read and review denial, stale vote passed')
as_user(admin)
rev=ok(client.get('/api/follow-ups'))['revision']
sim=ok(client.post('/api/follow-ups/schedule',json=dict(id='M0001',revision=rev)))
assert sim['cases']['M0001']['status']=='Upcoming'
for command in ['advance-time','next-window','process-jobs','approve','deliver','reply']:
    case=sim['cases']['M0001']
    args=dict(id='M0001',revision=sim['revision'],value='168' if command=='advance-time' else '')
    if command=='approve':args['checks']=case['draft']['checks']
    sim=ok(client.post('/api/follow-ups/'+command,json=args))
assert sim['cases']['M0001']['sent']==1 and sim['cases']['M0001']['status']=='Cancelled'
as_user(other)
assert client.get('/api/follow-ups').status_code==403
assert client.get('/api/reviews/M0001').status_code==403
print('PostgreSQL simulated job, checklist, approved delivery, reply, and foreign tenant denials passed')

as_user(employee)
assert not ok(client.get('/api/follow-ups'))['cases']
assert client.post('/api/reviews/settings',json={}).status_code==403
as_user(admin)
assert ok(client.post("/api/knowledge/reindex",json={"action":"reindex"}))["chunks"]==16
as_user(employee)
assert client.post("/api/knowledge/reindex",json={"action":"reindex"}).status_code==403
assert client.post("/api/rag/retrieve",json={"question":"cancel","org_id":borg}).status_code==422
ev=ok(client.post("/api/rag/retrieve",json={"question":"cancellation policy"}))
assert ev["citations"][0]["code"]=="BN-08" and ev['keyword'] and ev['semantic']
with closing(conn()) as db,db,db.cursor() as c:
    c.execute("set local role replyflow_runtime")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)",(other,))
    for table in ['knowledge_chunks','document_ingestion_jobs','retrieval_logs']:
        c.execute(f"select count(*) from {table} where org_id=%s",(org,))
        assert c.fetchone()[0]==0
print("pgvector, FTS, scoped RLS and manager indexing passed")
with closing(conn()) as db,db,db.cursor() as c:
    c.execute("update knowledge_documents set reader_roles=array['ADMIN'] where org_id=%s and code='BN-08' returning id",(org,))
    doc_id=c.fetchone()[0]
    c.execute("set local role replyflow_runtime")
    for user,expected in [(employee,0),(manager,0),(admin,1),(other,0)]:
        c.execute("select set_config('request.jwt.claim.sub',%s,true)",(user,))
        for table in ['knowledge_documents','knowledge_chunks','document_ingestion_jobs']:
            c.execute(f"select count(*) from {table} where org_id=%s and code='BN-08'",(org,))
            assert c.fetchone()[0]==expected,table
        c.execute("select count(*) from knowledge_document_versions where org_id=%s and document_id=%s",(org,doc_id))
        assert c.fetchone()[0]==expected
    db.rollback()
print("Role-restricted documents, versions, jobs and chunks passed")
as_user(admin)
ok(post("manage","member",target=outsider,value="EMPLOYEE"))
as_user(outsider)
assert state()["rows"]==[]
as_user(admin)
ok(post("manage","member",target=outsider,value="DISABLED"))
as_user(outsider)
assert client.get("/api/state").status_code==403
print("Unassigned profile, admin membership grant and revocation passed")
as_user(employee)
rows=state()["rows"]
assert len(rows)==500 and not any("sent" in r for r in rows)
assert post("manage","member",target=employee,value="ADMIN").status_code==403
assert post("manage","evaluate").status_code==403
assert client.post("/api/knowledge/BN-01",json=dict(version=1,text="edit")).status_code==403
ok(post("threads/1","open"))
draft=rows[0]["draft"].replace("Hi ","Hello ")
ok(post("threads/1","save",1,draft))
assert post("threads/1","approve",1,draft).status_code==409
assert ok(post("threads/1","approve",2,draft))["approved"]
ok(post("threads/1","schedule",3,"2099-01-01T12:00:00Z"))
ok(post("threads/1","reply",4))
ok(post("threads/2","reject"))
ok(post("threads/3","escalate"))
assert post("threads/3","approve",2).status_code==403
print("Draft revisions, simulated approval, duplicate denial, reminder, inbound cancellation, rejection and escalation")
as_user(manager)
assert ok(post("threads/3","approve",2))["approved"]
assert ok(client.get("/api/reviews/M0003"))["history"][-1]["decision"]["role"]=="MANAGER"
with closing(conn()) as db,db,db.cursor() as c:
    c.execute("set local role replyflow_runtime")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)",(other,))
    for table in ['workflow_events','simulation_sessions','scheduler_jobs','follow_up_attempts']:
        c.execute(f"select count(*) from {table} where org_id=%s",(org,))
        assert c.fetchone()[0]==0
    try:
        c.execute("delete from workflow_events where false")
        raise AssertionError("unexpected audit permission")
    except psycopg2.errors.InsufficientPrivilege:db.rollback()
print("Manager approval binding, organization RLS and immutable audit checks passed")
assert ok(client.post("/api/knowledge/BN-01",json=dict(version=1,text="Manager draft")))["version"]==2
assert client.post("/api/knowledge/BN-01",json=dict(version=1,text="again")).status_code==409
ok(post("manage","evaluate"))
assert state()["account"]["runs"][0]["total"]==500
as_user(admin)
assert post("manage","member",target=admin,value="EMPLOYEE").status_code==403
ok(post("manage","profile",value="Coordinator"))
ok(post("manage","organization",value="Synthetic team"))
ok(post("threads/4","assign",1,manager))
a=state()["account"]
assert a["organization"]=="Synthetic team" and a["name"]=="Coordinator" and len(a["events"])>=12
as_user(employee)
assert len(state()["rows"])==499
assert post("threads/4","open").status_code==404
assert len(state()["documents"])==16
print("Manager decision, document revisions, evaluation, profile, settings, assignments, audits and employee isolation")
with closing(conn()) as db,db,db.cursor() as c:
    c.execute("set local role replyflow_runtime")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)",(employee,))
    c.execute("select id from email_threads where org_id=%s and local_id=5",(org,))
    tid=c.fetchone()[0]
    c.execute("insert into response_drafts(org_id,thread_id,revision,body) values(%s,%s,2,'test')",(org,tid))
    try:
        c.execute("insert into approval_history(org_id,thread_id,revision,reviewer,decision) values(%s,%s,2,%s,'approve')",(org,tid,employee))
        raise AssertionError("sensitive approval bypass")
    except psycopg2.errors.InsufficientPrivilege:
        db.rollback()
print("Database sensitive-approval denial passed")
as_user(employee)
assert client.get("/api/ai/history/M0004").status_code==404
for url,v in [("analyze",1),("generate-draft",2),("regenerate",3)]:
    a=ok(client.post("/api/ai/"+url,json=dict(email_id="M0014",version=v)))
    assert a["version"]==v+1 and a["ai"]["review_required"]
assert len(ok(client.get("/api/ai/history/M0014")))==3
as_user(other)
assert client.get("/api/ai/history/M0014").status_code==403
print("Scoped AI history, versioned analysis, generation and regeneration passed")

# No network calls. Stub the provider boundary for the explicit live gate.
from intelligence import routes
from intelligence.analyze import simulate
from intelligence.client import Failure
as_user(manager)
os.environ.update(AI_MODE="live",OPENAI_MODEL="gpt-5.4-mini",REPLYFLOW_MODE="supabase",OPENAI_API_KEY="offline-placeholder")
calls=[]
async def offline(row,model,meter):
    calls.append(row["email_id"])
    meter.update(attempts=1,input_tokens=100,output_tokens=50)
    if row["email_id"]=="M0005":
        raise Failure("refused")
    return simulate(row)
routes.request_plan=offline
def analyze(key,v,confirm):
    return client.post("/api/ai/analyze",json={"email_id":key,"version":v,"confirm_live":confirm})
assert analyze("M0004",2,False).status_code==403
assert analyze("M0014",4,True).status_code==403
assert calls==[]
assert ok(analyze("M0004",2,True))["ai_meta"]["input_tokens"]==100
assert analyze("M0005",1,True).status_code==502
assert ok(client.get("/api/ai/history/M0005"))[0]["status"]=="failed"
assert "ai" not in state()["rows"][4]
assert ok(client.get("/api/ai/usage"))["input_tokens"]==200
print("Explicit opt-in, five-input scope, refusal preservation and usage accounting passed with a provider double")

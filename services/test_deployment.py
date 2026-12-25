import pytest,sqlite3
from fastapi import FastAPI
from fastapi.testclient import TestClient
import runtime,main

@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv('DEMO_MODE','true')
    monkeypatch.setenv('APP_ENV','test')
    monkeypatch.setenv('DEMO_AI_LIMIT','1')
    monkeypatch.setenv('REQUESTS_PER_MINUTE','15')
    app=FastAPI()
    app.include_router(main.app.router)
    runtime.install(app,main.connect)
    return app

def enter(app):
    c=TestClient(app)
    assert c.get('/api/state').status_code==401
    assert c.post('/api/demo/enter',json={}).status_code==200
    return c

def test_sessions(demo):
    a,b=enter(demo),enter(demo)
    assert a.cookies['rf_visit']!=b.cookies['rf_visit']
    def row(c):return c.get('/api/state').json()['rows'][0]
    x=row(a)
    assert a.post('/api/threads/1',json=dict(action='escalate',version=x['version'])).status_code==200
    assert row(a)['hold'] and not row(b)['hold']
    old=a.cookies['rf_visit']
    assert a.post('/api/demo/reset',json={}).status_code==200
    assert not row(a)['hold']
    assert TestClient(demo).get('/api/state',headers={'cookie':'rf_visit='+old}).status_code==401
    assert a.get('/api/demo/results').json()['metrics']['Safety'][1]==400

@pytest.mark.parametrize('path',['manage','reviews/settings','knowledge/upload','knowledge/ingest','knowledge/BN-01','evaluations','system'])
def test_public_denials(demo,path):
    assert enter(demo).post('/api/'+path,json={}).status_code==403

def test_limits(demo):
    c=enter(demo)
    assert c.post('/api/ai/analyze',json={'email_id':'M0001','version':1}).status_code==200
    assert c.post('/api/ai/analyze',json={}).status_code==429
    assert c.post('/api/ai/analyze',json={'x':'a'*70000}).status_code==413
    for _ in range(16):r=c.get('/api/demo/results')
    assert r.status_code==429

@pytest.mark.parametrize('flag',['GMAIL_INTEGRATION_ENABLED','GMAIL_SEND_ENABLED','FOLLOW_UP_SCHEDULER_ENABLED','LIVE_AI_EVALUATION_ENABLED'])
def test_disabled(monkeypatch,flag):
    monkeypatch.setenv(flag,'true')
    with pytest.raises(RuntimeError):runtime.configure()

def test_expiry(monkeypatch,demo):
    c=enter(demo)
    from types import SimpleNamespace
    monkeypatch.setattr(runtime,'time',SimpleNamespace(monotonic=lambda:1e12,time=lambda:1e12))
    assert c.get('/api/state').status_code==401

def test_health():
    c=TestClient(main.app)
    for p in ('/health','/health/live','/health/ready','/version'):
        r=c.get(p)
        assert r.status_code==200 and len(r.content)<150 and r.headers['x-request-id']
    assert c.get('/api/system').status_code==403
    assert c.get('/api/system/dashboard').status_code==403

def test_hosted(monkeypatch):
    monkeypatch.setenv('APP_ENV','demo')
    monkeypatch.setenv('DEMO_MODE','true')
    monkeypatch.setenv('FRONTEND_URL','https://demo.example.com')
    monkeypatch.setenv('BACKEND_URL','https://api.example.com')
    monkeypatch.setenv('PROXY_SECRET','x'*40)
    a=FastAPI()
    runtime.install(a,None)
    c=TestClient(a,base_url='https://api.example.com')
    p='/api/demo/enter'
    assert c.post(p,json={}).status_code==403
    c.headers['x-rf-proxy']='x'*40
    assert c.post(p,json={}).status_code==403
    c.headers['origin']='https://demo.example.com'
    assert 'Secure' in c.post(p,json={}).headers['set-cookie']

@pytest.mark.parametrize('flag,value',[('K_SERVICE','demo'),('DEMO_MODE','TRUE'),('AI_DISABLED','yes'),('DEMO_AI_LIMIT','0')])
def test_bad_startup(monkeypatch,flag,value):
    monkeypatch.setenv('APP_ENV','local')
    monkeypatch.setenv(flag,value)
    with pytest.raises(RuntimeError):runtime.install(FastAPI(),None)

def test_operator_and_switch(monkeypatch,demo):
    c=enter(demo)
    monkeypatch.setenv('OPERATOR_TOKEN','z'*40)
    r=c.get('/api/system/dashboard',headers={'x-operator':'z'*40})
    assert r.status_code==200 and 'System Health' in r.text
    monkeypatch.setenv('AI_DISABLED','true')
    for name in ('knowledge/search','rag/retrieve','ai/analyze'):
        assert c.post('/api/'+name,json={}).status_code==503

def test_dependency_failure(monkeypatch,demo):
    c=TestClient(demo)
    def broken(*args):raise RuntimeError('private storage details')
    monkeypatch.setattr(sqlite3,'connect',broken)
    assert c.get('/health/live').status_code==200
    r=c.get('/health/ready')
    assert r.status_code==503 and 'private storage' not in r.text

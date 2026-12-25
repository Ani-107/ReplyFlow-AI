"""Exercise the hosted profile in-process, on synthetic data, with ephemeral keys only."""
import os,sys,secrets
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'services'))
for k in ('OPENAI_API_KEY','DATABASE_URL','SUPABASE_PUBLISHABLE_KEY'):
    if os.environ.get(k):raise SystemExit('Use an isolated environment without credentials.')
os.environ.update(APP_ENV='demo',DEMO_MODE='true',AI_MODE='mock',EMBEDDING_MODE='mock',REPLYFLOW_MODE='mock',
    FRONTEND_URL='https://web.example.com',BACKEND_URL='https://api.example.com',K_SERVICE='fixture',
    PROXY_SECRET=secrets.token_urlsafe(32),OPERATOR_TOKEN=secrets.token_urlsafe(32))
from main import app
from fastapi.testclient import TestClient
def browser():
    c=TestClient(app,base_url=os.environ['BACKEND_URL'])
    assert c.get('/health/ready').status_code==200
    assert c.get('/api/state').status_code==403
    c.headers['x-rf-proxy']=os.environ['PROXY_SECRET']
    assert c.get('/api/state').status_code==401
    assert c.post('/api/demo/enter',json={},headers={'origin':'https://untrusted.invalid'}).status_code==403
    c.headers['origin']=os.environ['FRONTEND_URL']
    res=c.post('/api/demo/enter',json={})
    assert res.status_code==200
    assert all(t in res.headers['set-cookie'].lower() for t in ('secure','httponly','samesite=strict','path=/api'))
    assert c.get('/api/system/dashboard').status_code==403
    assert c.get('/api/system/dashboard',headers={'x-operator':os.environ['OPERATOR_TOKEN']}).status_code==200
    assert c.get('/api/evaluations').status_code==403
    assert c.get('/api/demo/results').json()['metrics']['Safety']==[400,400]
    return c
a,b=browser(),browser()
def first(c):
    data=c.get('/api/state').json()
    assert data['demo'] and len(data['rows'])==500
    return data['rows'][0]
assert a.post('/api/threads/1',json={'action':'escalate','version':first(a)['version']}).status_code==200
assert first(a)['hold'] and not first(b)['hold']
assert a.post('/api/demo/reset',json={}).status_code==200 and not first(a)['hold']
print('PASS hosted demo configuration, two isolated sessions, cookie, operator, origin, reset and offline summary')

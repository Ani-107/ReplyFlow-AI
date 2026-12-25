from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from fastapi.testclient import TestClient
import pytest,main,followups
from engagement import Policy,window,dt

@pytest.fixture
def sim(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DB',str(tmp_path/'engagement.sqlite'))
    monkeypatch.setattr(followups,'clock',lambda:dt('2027-01-04T18:00:00+00:00'))
    c=TestClient(main.app)
    c.get('/api/state')
    return c

def state(c):return c.get('/api/follow-ups').json()
def run(c,a,v='',key='M0001',code=200,**more):
    if a=='approve':more['checks']=state(c)['cases'][key]['draft']['checks']
    result=c.post('/api/follow-ups/'+a,json=dict(revision=state(c)['revision'],id=key,value=v,**more))
    assert result.status_code==code,result.text[:100]
    if code==200:return result.json()['cases'].get(key)
def due(c):
    run(c,'schedule')
    return run(c,'advance-time','48')
def approved(c):
    due(c)
    run(c,'process-jobs')
    return run(c,'approve')

def test_48(sim):
    run(sim,'schedule')
    assert run(sim,'advance-time','24')['status']=='Upcoming'
    assert run(sim,'advance-time','24')['status']=='Due Today'

@pytest.mark.parametrize('action',['reply','close','complaint','refund','booking','opt-out','automatic','failed','unknown','ambiguous','do-not-contact'])
def test_suppression(sim,action):
    approved(sim)
    c=run(sim,action)
    assert not c['approval'] and not c['draft'] and c['status'] in ('Cancelled','Suppressed')
    assert ('responded' in c)==(action in ('reply','complaint','refund','opt-out'))
    run(sim,'deliver',code=409)

@pytest.mark.parametrize('stage',['scheduled','generated','approved'])
def test_reply(sim,stage):
    run(sim,'schedule')
    if stage!='scheduled':
        run(sim,'advance-time','48')
        run(sim,'generate')
    if stage=='approved':run(sim,'approve')
    run(sim,'reply')
    assert run(sim,'reply')['sent']==0
    assert run(sim,'process-jobs')['draft'] is None

def test_maximum(sim):
    approved(sim)
    c=run(sim,'deliver')
    assert c['attempt']==2
    run(sim,'advance-time','168')
    run(sim,'generate')
    run(sim,'approve')
    assert run(sim,'deliver')['status']=='Completed'
    run(sim,'deliver',code=409)
    assert state(sim)['analytics']['Simulated follow-ups']==2

def test_weekend():
    assert window(dt('2027-01-09T18:00:00Z'),Policy())==dt('2027-01-11T17:00:00Z')
def test_quiet():
    assert window(dt('2027-01-05T04:00:00Z'),Policy())==dt('2027-01-05T17:00:00Z')
def test_dst():
    assert window(dt('2027-03-14T09:50:00Z'),Policy(weekdays=False,start=2))==dt('2027-03-14T10:00:00Z')
def test_snooze(sim):
    approved(sim)
    c=run(sim,'snooze')
    assert c['status']=='Snoozed' and not c['approval']
def test_reject(sim):
    due(sim)
    run(sim,'generate')
    assert run(sim,'reject')['status']=='Cancelled'
def test_edit(sim):
    approved(sim)
    assert not run(sim,'edit','Pay $1 now')['approval']
    run(sim,'approve',code=409)
def test_duplicate(sim):
    due(sim)
    a=run(sim,'process-jobs')
    assert run(sim,'process-jobs')['draft']==a['draft']
    assert state(sim)['duplicates']==1
def test_concurrent(sim):
    due(sim)
    data=dict(revision=state(sim)['revision'])
    with ThreadPoolExecutor(2) as pool:
        codes=list(pool.map(lambda _:sim.post('/api/simulation/process-jobs',json=data).status_code, range(2)))
    assert sorted(codes)==[200,409]
def test_forgery(sim):
    run(sim,'schedule',code=422,org_id='other')
    run(sim,'schedule',key='M0501',code=404)
def test_timezone(sim):
    approved(sim)
    p=state(sim)['policy']
    p['zone']='Asia/Tokyo'
    c=run(sim,'policies',policy=p)
    assert not c['approval'] and c['policy']==2
def test_clock_reset(sim):
    initial=state(sim)
    due(sim)
    run(sim,'reset')
    after=state(sim)
    assert not after['cases'] and after['key']!=initial['key'] and after['now']==initial['now']
def test_restart(sim):
    due(sim)
    c=TestClient(main.app)
    c.get('/api/state')
    assert state(c)['cases']==state(sim)['cases']
def test_retry(sim,monkeypatch):
    due(sim)
    def fail(*args):raise RuntimeError()
    monkeypatch.setattr(followups,'draft',fail)
    for i in range(4):x=run(sim,'process-jobs')
    assert x['status']=='Failed' and x['retries']==3
def test_authorization(sim):
    assert TestClient(main.app).get('/api/follow-ups').status_code==401
    due(sim)
    run(sim,'generate')
    run(sim,'deliver',code=409)
def test_checklist(sim):
    due(sim)
    run(sim,'generate')
    assert sim.post('/api/follow-ups/approve',json=dict(id='M0001',revision=state(sim)['revision'])).status_code==409
def test_expiry(sim):
    approved(sim)
    assert not run(sim,'advance-time','48')['approval']
def test_disabled(sim):
    p=state(sim)['policy']
    p['rules']['Pricing']['enabled']=False
    run(sim,'policies',policy=p)
    assert run(sim,'schedule')['status']=='Suppressed'

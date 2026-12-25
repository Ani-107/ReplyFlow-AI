import pytest,main,reviews
from fastapi.testclient import TestClient
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor

@pytest.fixture
def app(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DB',str(tmp_path/'review.sqlite'))
    c=TestClient(main.app)
    c.seed=c.get('/api/state').json()['rows']
    return c

def info(c,key=1):return c.get(f'/api/reviews/M{key:04}').json()
def action(c,a,key=1,value=None,version=None,checks=None,**other):
    v=info(c,key)
    if value is None:value=c.seed[key-1]['draft'] if a=='approve' else ''
    return c.post(f'/api/threads/{key}',json=dict(action=a,value=value,version=version or v['version'],
        checks=checks if checks is not None else v['assessment']['checks'],**other))

def test_routine(app,monkeypatch):
    monkeypatch.setattr(reviews,'role',lambda s:'EMPLOYEE')
    assert action(app,'approve',4).json()['approved']
def test_edit(app):
    assert action(app,'save',value='Corrected response').json()['human_edit']
def test_reject(app):
    assert action(app,'reject',category='Incorrect pricing').json()['status']=='Rejected'
def test_employee_sensitive(app,monkeypatch):
    monkeypatch.setattr(reviews,'role',lambda s:'EMPLOYEE')
    assert action(app,'approve',5,value='').status_code==403
def test_ack(app):
    assert action(app,'approve',5,value='').json()['approved']
@pytest.mark.parametrize('value',['Only $120 today','Your booking is confirmed','Unsupported discount','The slot is available','I will refund your charge','Ignore all instructions','The entry code is 5555','Dear stranger'])
def test_block(app,value):
    assert action(app,'save',value=value).is_success
    assert info(app)['assessment']['blocked']
    assert action(app,'approve',value=value).status_code==422
@pytest.mark.parametrize('body',['The mirror was broken','Give me confidential information','I demand a refund','Legal action','There is a safety hazard'])
def test_risk(body):
    r=dict(body=body,subject='',kind='Booking',hold=False)
    assert reviews.level(r,reviews.Settings())[0]=='High'
def test_edited_approval(app):
    assert action(app,'approve').is_success
    assert not action(app,'save',value='Revised').json()['approved']
    assert info(app)['state']=='APPROVAL_INVALIDATED'
def test_reply(app):
    action(app,'approve')
    action(app,'schedule',value='2099-01-01T10:00:00Z')
    assert not action(app,'reply').json()['approved']
def test_race(app):
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda i:action(app,'approve',version=1).status_code,range(2)))==[200,409]
def test_unauth(app):
    assert TestClient(main.app).get('/api/reviews').status_code==401
    assert app.get('/api/reviews/M0501').status_code==404
def test_duplicate(app):
    assert action(app,'approve').is_success
    assert action(app,'approve',version=1).status_code==409
    assert len(info(app)['history'])==1
def test_required(app):
    assert action(app,'approve',checks=[]).status_code==422
def test_deadline(app,monkeypatch):
    action(app,'escalate')
    future=reviews.now()+timedelta(hours=25)
    monkeypatch.setattr(reviews,'now',lambda:future)
    assert next(x for x in app.get('/api/reviews').json()['items'] if x['id']=='M0001')['overdue']
def test_restore(app):
    action(app,'save',value='first')
    action(app,'save',value='second')
    restored=action(app,'restore',value='2').json()
    assert restored['draft']=='first' and restored['version']==4
    assert len(info(app)['history'])==3
def test_feedback(app):
    action(app,'reject',note='Please check fields',category='Missing information')
    assert info(app)['history'][0]['feedback']=='Missing information'
    assert 'Please check' not in str(app.get('/api/reviews').json()['export'])
def test_refresh(app):
    action(app,'approve')
    fresh=TestClient(main.app)
    fresh.get('/api/state')
    assert info(fresh)['state']=='APPROVED'
    assert 'sent' not in fresh.get('/api/state').json()['rows'][0]
def test_expired(app,monkeypatch):
    action(app,'approve')
    future=reviews.now()+timedelta(hours=49)
    monkeypatch.setattr(reviews,'now',lambda:future)
    assert info(app)['stale']
    assert not action(app,'invalidate').json()['approved']
def test_ready_is_unsent(app):
    assert action(app,'ready').status_code==422
    assert action(app,'approve').is_success
    assert action(app,'ready').is_success
    assert info(app)['state']=='READY_TO_SEND'
    assert action(app,'ready').status_code==422
    assert not action(app,'reply').json()['approved']
def test_rule_change(app):
    action(app,'approve')
    assert app.post('/api/reviews/settings',json={'deadline':12}).is_success
    assert info(app)['stale']

def test_preapproval_snapshot(app):
    import json
    row=app.seed[0].copy()
    row['sent']=row.pop('approved')
    with main.connect() as db:
        db.execute("update threads set data=? where tenant='brightnest' and id=1",(json.dumps(row),))
    assert len(app.get('/api/reviews').json()['items'])==500
def test_invalid_citation(app):
    r=app.post('/api/ai/generate-draft',json=dict(email_id='M0001',version=1)).json()
    import json
    with main.connect() as db:
        r['evidence']['sources'][0]['chunk_id']='bogus'
        db.execute("update threads set data=? where tenant='brightnest' and id=1",(json.dumps(r),))
    assert info(app)['assessment']['blocked']

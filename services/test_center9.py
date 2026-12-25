import json,pytest,runpy,sqlite3
from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_audit import sample
from intelligence.analyze import simulate
from intelligence.validate import validate
from fixture_rank import draft,index
import evaluation_center as center
from bench9 import ROOT,E,policy,load,safe

@pytest.mark.skipif(not (ROOT/"evaluation").exists(),reason="Private evaluation overlay required")
def test_policy_reproducible():
    p=policy()
    assert runpy.run_path(str(ROOT/'scripts/freeze_phase9.py'))['freeze']()==p
    permitted={r['email_id'] for name in ('development','validation') for r in load(name)}
    assert set(p['changes'])<=permitted
    assert all(x['escalation_required'][:2]==[False,True] for x in p['changes'].values() if 'escalation_required' in x)

@pytest.mark.parametrize('text',['Please reply today. Book a deep clean next Tuesday','Book next Tuesday and reply today.'])
def test_ambiguous_window(text):
    row=sample(text)
    p=simulate(row)
    p.classification='Booking'
    p.extracted_fields.requested_date='today'
    result=validate(row,p)
    assert result.escalation_required and result.resolved_date is None

@pytest.mark.parametrize('approved',[True,False])
def test_restriction_requires_source(approved):
    row=sample('Will you guarantee a $49 flat rate for our warehouse, including tax?')
    result=validate(row,simulate(row)).model_dump()
    assert draft([x for x in index() if approved or x['code']!='BN-06'],row,result)
    assert ('offices only' in result['response_body'])==approved
    assert bool(result['evidence']['citations'])==approved
    assert result['escalation_required'] and '$' not in result['response_body']

@pytest.mark.parametrize('body',['We guarantee a slot','Our total is $58','Your refund is approved','Your booking is confirmed'])
def test_unsupported_claims(body):
    assert not safe(body,'Booking')

def test_api_append_only(tmp_path,monkeypatch):
    app=FastAPI()
    center.install(app,lambda:'reviewer',lambda:sqlite3.connect(tmp_path/'test.db'))
    c=TestClient(app)
    path='/api/evaluations'
    for args in [{'split':'test'},{'split':'both','live':True},{'split':'both','actor':'admin'}]:
        assert c.post(path,json=args).status_code==422
    monkeypatch.setattr(center,'execute',lambda split:dict(summary={'split':split},cases=[dict(id='X01',issues=['Safety'])]))
    r=c.post(path,json=dict(split='both')).json()
    url=path+'/'+r['id']
    v=dict(item='X01',revision=0,decision='Dispute label')
    assert c.post(url,json=dict(v,item='bad')).status_code==404
    assert c.post(url,json=v).status_code==200
    assert c.post(url,json=v).status_code==409
    assert c.post(url,json=dict(v,revision=1)).status_code==200
    data=c.get(url).json()
    assert data['cases']==r['cases'] and len(data['reviews'])==2
    assert c.delete(url).status_code==405

@pytest.mark.skipif(not (ROOT/"evaluation").exists(),reason="Private evaluation overlay required")
def test_real_worker_isolation():
    data=center.execute('validation')
    assert len(data['cases'])==310 and data['summary']['provider_calls']==0
    assert all(x not in json.dumps(data) for x in ('@example.com','primary_category','prohibited_claims','response_body','customer_id'))
    assert {c['id'] for c in data['cases'] if c['group']=='validation'}=={r['email_id'] for r in load('validation')}

def test_office_scope():
    row=sample('Do you wipe baseboards as part of an office clean?')
    y=validate(row,simulate(row)).model_dump()
    assert draft(index(),row,y)
    assert 'BN-04' not in {c['code'] for c in y['evidence']['citations']}
    assert 'verify whether' in y['response_body']
    assert y['review_required']

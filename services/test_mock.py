import pytest
from fastapi.testclient import TestClient
import main

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(main,"DB",str(tmp_path/"test.sqlite"))
    c=TestClient(main.app)
    c.get("/api/state")
    return c

def post(c,id,action,v=1,value=""):
    checks=c.get(f"/api/reviews/M{id:04}").json()["assessment"]["checks"] if action=="approve" else []
    return c.post(f"/api/threads/{id}",json=dict(action=action,value=value,version=v,checks=checks))

def test_dataset(client):
    rows=client.get("/api/state").json()["rows"]
    assert len(rows)==len({r["body"] for r in rows})==500
    assert len({r["kind"] for r in rows})==11
    assert post(client,501,"close").status_code==404

def test_replay(client):
    text=client.get("/api/state").json()["rows"][0]["draft"]
    assert post(client,1,"approve",1,text+" Only $50").status_code==422
    assert post(client,1,"save",1,text).is_success
    assert post(client,1,"approve",1,text).status_code==409
    assert post(client,1,"approve",2,text).json()["approved"]
    assert post(client,1,"approve",3,text).status_code==422
    assert post(client,1,"approve",2,text).status_code==409

def test_reminder(client):
    assert post(client,1,"schedule",1,"2000-01-01T00:00:00Z").status_code==422
    assert post(client,1,"schedule",1,"2099-01-01T00:00:00Z").is_success
    assert post(client,1,"schedule",1,"2099-01-01T00:00:00Z").status_code==409
    assert not post(client,1,"reply",2).json()["due"]
    assert post(client,1,"approve",3,"Hi").status_code==422

def test_decisions(client):
    assert post(client,2,"reject").json()["status"]=="Rejected"
    assert post(client,3,"escalate").json()["hold"]
    assert post(client,5,"approve",1,"ok").status_code==422
    assert post(client,3,"review",2).status_code==422

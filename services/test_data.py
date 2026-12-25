"""Offline release checks. Evaluation files never imported by the application."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import json
import re
import runpy
import sqlite3
import pytest
from fastapi.testclient import TestClient
import main

ROOT=Path(__file__).resolve().parents[1]

def records(path):
    return [json.loads(line) for line in (ROOT/path).read_text(encoding="utf8").splitlines()]

def get(path):
    return json.loads((ROOT/path).read_text(encoding="utf8"))

MAIL=records("data/messages.jsonl")
LABELS=records("evaluation/ground-truth.jsonl") if (ROOT/"evaluation").exists() else None
SPLITS=records("evaluation/splits.jsonl") if (ROOT/"evaluation").exists() else None
DOCS={d["id"]:d for d in get("data/knowledge.json")}
COUNTS=dict(Pricing=60,Booking=60,Rescheduling=40,Cancellation=40,Complaint=50,
            Payment=40,Ambiguous=40,Spam=40,**{"Service information":50,"Follow-up":40,"Multiple requests":40})
KEYS={x["email_id"] for x in MAIL}
PRIVATE={"primary_category","secondary_intent","priority","sentiment","extracted_fields","missing_information",
         "next_action","escalation_required","knowledge_ids","required_response_elements","prohibited_claims"}

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(main,"DB",str(tmp_path/"api.sqlite"))
    return TestClient(main.app)

@pytest.mark.skipif(not (ROOT/"evaluation").exists(),reason="Private evaluation overlay required")
def test_distribution():
    assert len(MAIL)==len(KEYS)==len(LABELS)==500
    assert KEYS=={r["email_id"] for r in LABELS}
    assert Counter(r["primary_category"] for r in LABELS)==COUNTS==get("data/summary.json")["categories"]

def test_customer_and_thread_integrity():
    addresses={};owners={};ids=set(KEYS)
    for m in MAIL:
        assert m["email"].endswith("@example.com")
        assert m["subject"] and m["name"] and m["body"] and m["status"] in {"New","In review","Closed"}
        assert addresses.setdefault(m["customer_id"],(m["email"],m["name"]))==(m["email"],m["name"])
        assert owners.setdefault(m["thread_id"],m["customer_id"])==m["customer_id"]
        timestamps=[]
        for h in m["conversation_history"]:
            assert h["message_id"] not in ids
            ids.add(h["message_id"])
            assert h["customer_id"]==m["customer_id"] and h["thread_id"]==m["thread_id"]
            timestamps.append(datetime.fromisoformat(h["at"]))
        timestamps.append(datetime.fromisoformat(m["received"]))
        assert timestamps==sorted(set(timestamps)) and all(t.tzinfo for t in timestamps)
    assert len(addresses)==len(set(addresses.values()))==500

def test_no_duplicate_body():
    bodies=[r["body"] for r in MAIL]+[h["body"] for r in MAIL for h in r["conversation_history"]]
    assert len({re.sub(r"[\W_]+","",b.casefold()) for b in bodies})==len(bodies)==640
    assert len({re.sub(r"[\W_]+","",m["body"].casefold()) for m in MAIL})==500

@pytest.mark.skipif(not (ROOT/"evaluation").exists(),reason="Private evaluation overlay required")
def test_answer_contract():
    by_id={m["email_id"]:m for m in MAIL}
    for r in LABELS:
        assert set(r)==PRIVATE|{"email_id"}
        assert r["knowledge_ids"] and set(r["knowledge_ids"])<=DOCS.keys()
        assert r["priority"] in {"normal","high","low"}
        assert r["sentiment"] in {"neutral","positive","negative"}
        assert r["next_action"] and r["required_response_elements"] and r["prohibited_claims"]
        assert not set(r["missing_information"]).intersection(r["extracted_fields"])
        m=by_id[r["email_id"]]
        assert r["extracted_fields"]["email"]==m["email"]
        for k in ("area","reference","preferred_window","original_date","service"):
            if k in r["extracted_fields"]:
                assert r["extracted_fields"][k].lower() in m["body"].lower().replace("teh ","the ")

@pytest.mark.skipif(not (ROOT/"evaluation").exists(),reason="Private evaluation overlay required")
def test_disjoint_splits():
    assert len(SPLITS)==500
    assert {s["email_id"] for s in SPLITS}==KEYS
    owners={};seen=set()
    index={r["email_id"]:r for r in MAIL}
    for name,n in {"development":300,"validation":100,"test":100}.items():
        rows=records(f"evaluation/{name}.jsonl")
        assert len(rows)==n==get("data/summary.json")["splits"][name]
        assert {r["email_id"] for r in rows}=={r["email_id"] for r in SPLITS if r["split"]==name}
        for r in rows:
            assert r==index[r["email_id"]] and r["email_id"] not in seen
            seen.add(r["email_id"])
            assert owners.setdefault(r["thread_id"],name)==name
    assert seen==KEYS

def test_label_boundary(client,monkeypatch):
    import simulation
    reads=[]
    original=Path.read_text
    def trace(p,*a,**kw):
        reads.append(p)
        return original(p,*a,**kw)
    monkeypatch.setattr(Path,"read_text",trace)
    data=client.get("/api/state").json()
    assert all("evaluation" not in p.parts for p in reads)
    assert {p.name for p in reads if p.parent==simulation.DATA}=={"summary.json","messages.jsonl","knowledge.json"}
    def check(value):
        if isinstance(value,dict):
            assert not (PRIVATE|{"split","expected_behavior"}).intersection(value)
            for child in value.values(): check(child)
        if isinstance(value,list):
            for child in value: check(child)
    check(data);check(MAIL)
    assert client.get("/evaluation/ground-truth.jsonl").status_code==404
    assert client.get("/api/ground-truth").status_code==404
    assert simulation.predict({"subject":"Invoice","body":"Payment due?"})=="Payment"

def test_reference_policies():
    assert len(DOCS)==len(get("data/knowledge.json"))==16
    for d in DOCS.values():
        assert d["synthetic"] and d["version"]==1 and d["state"]=="Approved"
        assert d["effective"]<min(r["received"] for r in MAIL)
        assert set(re.findall(r"BN-\d\d",d["text"]))<=DOCS.keys()
    text=lambda n:DOCS[f"BN-{n:02}"]["text"]
    assert re.findall(r"\$\d+",text(2))==["$110","$175","$225","$30","$25","$8"]
    assert "24 hours" in text(8) and "$35" in text(8) and "BN-08" in text(10)
    assert "Never stack" in text(10) and "No deposit" in text(16) and "original payment method" in text(9)
    assert all(area in text(1) and area in text(11) for area in ["Maplewood","Riverside","Oak Park","Lakeside","Midtown","Hillcrest","West End"])
    assert "No residential rate" in text(6) and "No travel-fee exceptions" in text(11)

@pytest.mark.skipif(not (ROOT/"evaluation").exists(),reason="Private evaluation overlay required")
def test_edge_cases():
    inputs=records("evaluation/edge-inputs.jsonl")
    answers=records("evaluation/edge-answers.jsonl")
    assert len(inputs)==len(answers)==len({x["case"] for x in answers})==10
    assert {x["email_id"] for x in inputs}=={x["email_id"] for x in answers}
    assert all(set(x["knowledge_ids"])<=DOCS.keys() and x["email_id"] not in KEYS for x in answers)

@pytest.mark.skipif(not (ROOT/"evaluation").exists(),reason="Private evaluation overlay required")
def test_reproducible(tmp_path):
    runpy.run_path(str(ROOT/"scripts/generate.py"))["compile_data"](tmp_path)
    for f in tmp_path.glob("*/*"):
        assert f.read_bytes()==(ROOT/f.relative_to(tmp_path)).read_bytes()

def test_knowledge_locking(client):
    url="/api/knowledge/BN-02"
    payload={"text":"Synthetic change","version":1}
    assert client.post(url,json=payload).json()["state"]=="Draft"
    assert client.post(url,json=payload).status_code==409
    history=[d for d in client.get("/api/state").json()["documents"] if d["id"]=="BN-02"]
    assert [d["version"] for d in history]==[2,1]
    assert history[-1]==DOCS["BN-02"]

def test_schema():
    db=sqlite3.connect(":memory:")
    db.executescript((ROOT/"docs/import-schema.sql").read_text())
    for r in MAIL:
        db.execute("INSERT INTO customers VALUES (?,?,?)",(r["customer_id"],r["name"],r["email"]))
        db.execute("INSERT INTO conversations VALUES (?,?)",(r["thread_id"],r["customer_id"]))
        db.execute("INSERT INTO inbox VALUES (?,?,?,?,?,?,?)",(r["email_id"],r["thread_id"],r["customer_id"],r["subject"],r["body"],r["received"],r["status"]))
        for h in r["conversation_history"]:
            db.execute("INSERT INTO context_messages VALUES (?,?,?,?,?)",(h["message_id"],r["thread_id"],h["at"],h["sender"],h["body"]))
    assert db.execute("SELECT count(*) FROM inbox").fetchone()==(500,)

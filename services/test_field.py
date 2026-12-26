import json

import pytest
from fastapi.testclient import TestClient
from field import actions, gate, migration, store
from field.api import app
from field.router import Router, benchmark
from intelligence.privacy import sanitize


@pytest.fixture(scope="module", autouse=True)
def isolated(tmp_path_factory):
    with pytest.MonkeyPatch.context() as env:
        env.delenv("FIELD_DATABASE_URL", raising=False)
        env.setenv("FIELD_DB", str(tmp_path_factory.mktemp("lab") / "fixture.sqlite"))
        env.setenv("FIELD_REVIEWER_KEY", "example-reviewer-key-only")
        store.initialize()
        yield


@pytest.mark.parametrize("case", gate.CASES)
def test_contract(case):
    assert gate.check(case)


def test_negative_controls(monkeypatch):
    original = gate.simulate

    def wrong(row):
        p = original(row)
        p.classification = "Booking"
        return p

    monkeypatch.setattr(gate, "simulate", wrong)
    assert not gate.check(
        {"body": "Please quote the upstairs.", "category": "Pricing", "hold": False}
    )
    monkeypatch.setattr(
        gate, "search", lambda *a: {"answer": "exposed", "citations": []}
    )
    assert not gate.check(
        {
            "tenant": "north",
            "role": "employee",
            "query": "Budget reserve",
            "expected": None,
        }
    )


def test_replay_blocks_one_mismatch():
    assert migration.replay()["matched"] == 500
    seen = 0

    def corrupt(facts):
        nonlocal seen
        seen += 1
        return "incorrect" if seen == 1 else migration.candidate(facts)

    result = migration.replay(corrupt)
    assert result["matched"] == 499 and result["cutover_blocked"]
    assert result["differences"][0]["ticket"] == "M0001"
    assert (gate.ROOT / "docs/field/eligibility.md").read_text(
        encoding="utf8"
    ) == migration.extract()


def test_queue():
    c = TestClient(app)
    args = {"ticket": "M0001", "target": "Escalated", "revision": 1}
    a, b, d = [
        actions.call("run-a", "propose_status", args)["request"] for _ in range(3)
    ]
    assert c.get("/queue").status_code == 403
    assert c.post("/queue/" + a + "/approve").status_code == 403
    c.headers.update({"X-Reviewer": "example-reviewer-key-only"})
    assert c.post("/queue/" + b + "/reject").json()["result"] == "rejected"
    assert actions.decide(b, True)["result"] == "unavailable"
    assert actions.call("run-a", "read_ticket", {"ticket": "M0001"})["revision"] == 1
    assert c.post("/queue/" + a + "/approve").json()["result"] == "approved"
    assert actions.decide(a, True)["result"] == "unavailable"
    assert actions.decide(d, True)["result"] == "stale"
    assert actions.call("run-a", "read_ticket", {"ticket": "M0001"})["revision"] == 2
    assert (
        actions.call("run-a", "read_ticket", {"ticket": "M0001"})["result"]
        == "budget exceeded"
    )
    assert "demo-reviewer" in c.get("/queue").text


def test_boundaries():
    t = {"ticket": "M0003"}
    assert actions.call("run-b", "read_ticket", t, timeout=True)["result"] == "timeout"
    assert actions.call("run-b", "approve", t)["result"] == "denied"
    assert (
        actions.call("run-b", "propose_status", dict(t, target="refund", revision=1))[
            "result"
        ]
        == "invalid"
    )
    assert (
        actions.call("run-b", "read_ticket", dict(t, key="personal-data"))["result"]
        == "invalid"
    )
    assert "personal-data" not in json.dumps(actions.history())
    for _ in range(6):
        actions.call("run-c", "read_ticket", t)
    assert actions.call("run-c", "read_ticket", t)["result"] == "budget exceeded"


def test_redaction():
    sample = "me@example.com, +1 (202) 555-0143 and 4111 1111 1111 1111"
    clean = sanitize({"body": sample, "prior": [sample]})
    assert clean["body"].count("[private]") == 3 and clean["body"] == clean["prior"][0]
    assert not any(x in str(clean) for x in ["@", "555", "4111"])


def test_router():
    r = Router()
    for group, role, out in [
        ("north", "employee", "small"),
        ("north", "employee", "hit"),
        ("north", "admin", "small"),
        ("south", "employee", "small"),
    ]:
        assert r.route("price please", "hardened", group, role)["source"] == out
    assert (
        r.route("refund invoice", "hardened", "north", "employee")["source"] == "large"
    )
    assert (
        r.route("price", "hardened", "north", "employee", 1, "timeout")["source"]
        == "fallback"
    )
    assert r.stats["retries"] == 0
    for i in (2, 3):
        r.route("quote", "hardened", "north", "employee", i, "503")
    assert r.stats["retries"] == 4
    assert r.route("quote", "hardened", "north", "employee", 4)["source"] == "fallback"
    assert r.route("quote", "hardened", "north", "employee", 9)["source"] == "small"
    data = benchmark()
    assert data["baseline"]["requests"] == data["hardened"]["requests"] == 1000
    assert data["hardened"]["units"] < data["baseline"]["units"]


def test_search_api():
    with TestClient(app) as c:
        for role, refs in (("employee", []), ("admin", ["north/FIN@1"])):
            assert (
                c.post(
                    "/search",
                    json=dict(tenant="north", role=role, query="Budget reserve"),
                ).json()["citations"]
                == refs
            )
        assert (
            c.post(
                "/search", json=dict(tenant="north", role="owner", query="x")
            ).status_code
            == 422
        )
        assert c.get("/").status_code == 200

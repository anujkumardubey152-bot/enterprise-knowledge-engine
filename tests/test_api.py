from fastapi.testclient import TestClient

from src.api.app import app


def test_health_and_query(engine):
    c = TestClient(app)
    assert c.get("/health").json()["status"] == "ok"
    r = c.post("/query", json={"question": "Who must approve a release of Inventory-Service?", "role": "engineer"})
    d = r.json()
    assert r.status_code == 200 and d["citations"] and d["graph_path"] and d["trace_id"]
    assert c.get(f"/trace/{d['trace_id']}").status_code == 200
    assert "X-Process-Time-Ms" in r.headers


def test_rejects_bad_input(engine):
    c = TestClient(app)
    assert c.post("/query", json={"question": "hi", "role": "engineer"}).status_code == 422
    assert c.post("/query", json={"question": "valid question here", "role": "admin"}).status_code == 422
    assert c.get("/trace/nope").status_code == 404


def test_api_enforces_role_filter(engine):
    c = TestClient(app)
    q = {"question": "What was the root cause of INC-015?"}
    assert c.post("/query", json={**q, "role": "engineer"}).json()["abstained"]
    assert not c.post("/query", json={**q, "role": "sre_lead"}).json()["abstained"]

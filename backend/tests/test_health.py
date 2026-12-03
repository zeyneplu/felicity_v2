from fastapi.testclient import TestClient

from app.main import create_app


def test_health_ok_and_carries_disclaimer():
    res = TestClient(create_app()).get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "not a medical device" in body["disclaimer"]


def test_cors_origins_from_env(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://a.test, http://b.test")
    client = TestClient(create_app())
    res = client.get("/health", headers={"Origin": "http://b.test"})
    assert res.headers["access-control-allow-origin"] == "http://b.test"
    res = client.get("/health", headers={"Origin": "http://evil.test"})
    assert "access-control-allow-origin" not in res.headers

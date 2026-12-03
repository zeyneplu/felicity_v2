"""Serving the built front end from the API (used by the Docker image)."""
from fastapi.testclient import TestClient

from app.main import create_app


def _site(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>Felicity</title>")
    (tmp_path / "assets" / "app.js").write_text("console.log('hi')")
    return tmp_path


def test_serves_index_and_assets_when_static_dir_is_set(tmp_path, monkeypatch):
    monkeypatch.setenv("STATIC_DIR", str(_site(tmp_path)))
    client = TestClient(create_app())
    res = client.get("/")
    assert res.status_code == 200 and "<title>Felicity</title>" in res.text
    assert client.get("/assets/app.js").text == "console.log('hi')"


def test_api_routes_still_win_over_static_files(tmp_path, monkeypatch):
    monkeypatch.setenv("STATIC_DIR", str(_site(tmp_path)))
    client = TestClient(create_app())
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/api/emotions").status_code == 200


def test_no_static_site_without_static_dir(monkeypatch):
    monkeypatch.delenv("STATIC_DIR", raising=False)
    assert TestClient(create_app()).get("/").status_code == 404


def test_missing_static_dir_does_not_crash_the_api(tmp_path, monkeypatch):
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "nope"))
    client = TestClient(create_app())
    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 404

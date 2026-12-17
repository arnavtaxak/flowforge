from fastapi.testclient import TestClient
from test_accounts import signup

from app.core.limits import Limits
from app.main import app


def test_limits(client):
    assert client.post("auth/login", content=b"x" * 262145).status_code == 413
    assert client.post("auth/register", content=b'{"n":NaN}').status_code == 400
    signup(client)
    result = client.post(
        "credentials", json={"name": "x", "provider": "bad", "secret": "dont-echo-me"}
    )
    assert result.status_code == 422 and "dont-echo-me" not in result.text
    assert result.headers["cache-control"] == "no-store"


def test_throttle(monkeypatch):
    monkeypatch.setattr("app.core.limits.monotonic", lambda: 10000)
    with TestClient(Limits(app), client=("another", 1234)) as client:
        for _ in range(30):
            client.post("/api/v1/auth/login", json={})
        assert client.post("/api/v1/auth/login", json={}).status_code == 429


def test_draft_rejects_sensitive_fields(client):
    from test_graph import graph, node

    signup(client)
    data = graph(
        [node("t", "manual_trigger", payload={"authorization": "private"})], []
    )
    response = client.post(
        "workflows", json={"name": "secret", "draft_definition": data}
    )
    assert response.status_code == 422
    assert "private" not in response.text

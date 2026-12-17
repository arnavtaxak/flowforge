import pytest
from test_accounts import signup
from test_graph import graph, node

from app.db.session import Session
from app.engine.context.values import Context, Failure
from app.engine.nodes import actions, config
from app.models.entities import Credential
from app.services.vault import reveal
from app.workers.tasks import run


def test_vault(client):
    signup(client)
    secret = "example-value"
    row = client.post(
        "credentials", json=dict(name="demo", provider="openai", secret=secret)
    ).json()
    assert set(row) == {"name", "provider", "id"}
    assert secret not in client.get("credentials").text
    with Session() as db:
        saved = db.get(Credential, row["id"])
        assert secret not in saved.encrypted_data
        assert reveal(saved.user_id, row["id"], "openai") == secret
    signup(client, "other")
    assert client.delete("credentials/" + row["id"]).status_code == 404
    with pytest.raises(Failure):
        reveal(client.get("auth/me").json()["id"], row["id"], "openai")


def test_webhook(client, monkeypatch):
    signup(client)
    monkeypatch.setattr(run, "apply_async", lambda args, retry: run(*args))
    definition = graph([node("t", "webhook_trigger"), node("a")], ["ta"])
    path = (
        "workflows/"
        + client.post(
            "workflows", json=dict(name="Demo", draft_definition=definition)
        ).json()["id"]
    )
    info = client.post(path + "/activate").json()
    hook = info["path"].split("/api/v1/")[1]
    assert client.post(hook, json={}).status_code == 404
    headers = {"X-FlowForge-Secret": info["secret"]}
    result = client.post(
        hook, json={"password": "sensitive", "value": 2}, headers=headers
    )
    assert result.status_code == 202
    data = client.get("executions/" + result.json()["id"]).json()
    assert data["trigger_payload"]["body"] == {"password": "[redacted]", "value": 2}
    assert data["workflow_version_id"]
    client.post(path + "/deactivate")
    assert client.post(hook, json={}, headers=headers).status_code == 404


def test_mock_providers(monkeypatch):
    ctx = Context("id", {}, lambda *args: "placeholder")
    monkeypatch.setattr(actions, "request", lambda *a, **kw: {"status": 204})
    assert actions.discord(ctx, config.Discord(credential_id="x", message="text")) == {
        "delivered": True
    }
    monkeypatch.setattr(
        actions,
        "request",
        lambda *a, **kw: {
            "status": 200,
            "body": {
                "output": [{"content": [{"type": "output_text", "text": "short"}]}]
            },
        },
    )
    assert actions.summarize(ctx, config.Summary(credential_id="y", text="long")) == {
        "summary": "short"
    }

from test_accounts import signup
from test_engine import simple

from app.db.session import Session
from app.models.entities import Execution
from app.workers.tasks import run


def test_queue(client, monkeypatch):
    signup(client)
    pending = []
    monkeypatch.setattr(run, "apply_async", lambda args, retry: pending.extend(args))
    path = (
        "workflows/"
        + client.post(
            "workflows", json={"name": "test", "draft_definition": simple()}
        ).json()["id"]
    )
    for n in [4, 8]:
        assert client.post(path + "/execute", json={"n": n}).status_code == 202
    client.patch(
        path, json={"draft_definition": dict(schemaVersion=1, nodes=[], edges=[])}
    )
    link = "executions/" + pending[0]
    assert client.post("executions/" + pending[1] + "/cancel").status_code == 200
    run(pending[0])
    with Session() as db:
        end = db.get(Execution, pending[0]).finished_at
    run(pending[0])
    run(pending[1])
    with Session() as db:
        assert db.get(Execution, pending[0]).finished_at == end
    assert client.get(link).json()["status"] == "SUCCEEDED"
    assert client.get(link + "/nodes").json()[-1]["output_data"]["count"] == 4
    assert client.get(path + "/executions").json()[0]["status"] == "CANCELLED"
    signup(client, "another")
    assert (
        client.get(link).status_code == client.get(link + "/nodes").status_code == 404
    )

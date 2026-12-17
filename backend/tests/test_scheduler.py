from datetime import timedelta

from test_accounts import signup
from test_graph import graph, node

from app.db.session import Session
from app.models.entities import Execution, Schedule, now
from app.workers.scheduler import cleanup, tick
from app.workers.tasks import run


def test_schedule(client, monkeypatch):
    signup(client)
    calls = []
    monkeypatch.setattr(run, "apply_async", lambda args, retry: calls.extend(args))
    data = graph(
        [
            node("t", "schedule_trigger", cron="* * * * *", timezone="Asia/Kolkata"),
            node("o"),
        ],
        ["to"],
    )
    path = (
        "workflows/"
        + client.post(
            "workflows", json=dict(name="Clock", draft_definition=data)
        ).json()["id"]
    )
    assert client.post(path + "/activate").status_code == 200
    with Session.begin() as db:
        db.query(Schedule).one().next_run_at = now() - timedelta(minutes=1)
    assert tick() and not tick()
    assert len(calls) == 1
    run(calls[0])
    with Session.begin() as db:
        item = db.query(Execution).one()
        assert item.status == "SUCCEEDED"
        item.finished_at = now() - timedelta(days=30)
    cleanup()
    assert not client.get("executions").json()


def test_templates(client):
    signup(client)
    rows = client.get("templates").json()
    assert len(rows) == 3
    for t in rows:
        url = "templates/" + t["id"] + "/instantiate"
        copy = client.post(url).json()
        client.patch("workflows/" + copy["id"], json=dict(name="edit"))
        assert client.post(url).json()["name"] == t["name"]
        if not t["requires"]:
            assert (
                client.post("workflows/" + copy["id"] + "/validate").status_code == 200
            )

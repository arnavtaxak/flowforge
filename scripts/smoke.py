"""Exercise a real Compose stack with a disposable random account."""

import secrets
import time
import httpx

with httpx.Client(base_url="http://127.0.0.1:8000/api/v1/", timeout=20) as client:
    user = dict(
        email=secrets.token_hex(10) + "@example.com",
        password=secrets.token_urlsafe(20),
        display_name="Local smoke",
    )
    token = (
        client.post("auth/register", json=user)
        .raise_for_status()
        .json()["access_token"]
    )
    client.headers["Authorization"] = "Bearer " + token

    def node(key, kind, **config):
        return dict(
            id=key,
            type=kind,
            position=dict(x=0, y=0),
            data=dict(label=key, config=config),
        )

    graph = dict(
        schemaVersion=1,
        nodes=[
            node("t", "manual_trigger"),
            node("a", "transform", mapping={"value": "{{ trigger.count }}"}),
            node("b", "output"),
        ],
        edges=[
            dict(id="1", source="t", target="a"),
            dict(id="2", source="a", target="b"),
        ],
    )
    path = (
        "workflows/"
        + client.post("workflows", json=dict(name="Smoke", draft_definition=graph))
        .raise_for_status()
        .json()["id"]
    )
    job = client.post(path + "/execute", json=dict(count=42)).raise_for_status().json()
    link = "executions/" + job["id"]
    for _ in range(60):
        status = client.get(link).raise_for_status().json()["status"]
        if status not in ["QUEUED", "RUNNING"]:
            break
        time.sleep(0.5)
    assert status == "SUCCEEDED", status
    assert client.get(link + "/nodes").json()[-1]["output_data"] == {"value": 42}
    print("Real worker passed 42 to Output")
    client.delete(path).raise_for_status()
    client.post("auth/logout").raise_for_status()

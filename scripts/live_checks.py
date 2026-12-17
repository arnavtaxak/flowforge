"""Local acceptance checks. Makes one GET to the Data Fetcher public endpoint."""

from secrets import token_hex
from time import sleep
import httpx


def wait(client, id):
    url = "executions/" + id
    for _ in range(60):
        state = client.get(url).raise_for_status().json()["status"]
        if state == "SUCCEEDED":
            return client.get(url + "/nodes").raise_for_status().json()
        if state in ("FAILED", "CANCELLED"):
            raise AssertionError(state)
        sleep(1)
    raise TimeoutError("Execution did not finish")


def trigger_graph(kind, config):
    return dict(
        schemaVersion=1,
        nodes=[
            dict(
                id="t",
                type=kind,
                position=dict(x=0, y=0),
                data=dict(label="Start", config=config),
            ),
            dict(
                id="output",
                type="output",
                position=dict(x=280, y=0),
                data=dict(label="Output", config={}),
            ),
        ],
        edges=[dict(id="edge", source="t", target="output")],
    )


def check(client):
    account = dict(
        email=token_hex(12) + "@example.com",
        display_name="Acceptance",
        password=token_hex(20),
    )
    token = (
        client.post("auth/register", json=account)
        .raise_for_status()
        .json()["access_token"]
    )
    client.headers["Authorization"] = "Bearer " + token
    path = (
        "workflows/"
        + client.post("templates/fetch/instantiate").raise_for_status().json()["id"]
    )
    try:
        run = client.post(path + "/execute").raise_for_status().json()
        output = wait(client, run["id"])[-1]["output_data"]
        assert {"title", "done"} == set(output)
        print("Public HTTP template passed", flush=True)
        for kind, config in [
            ("webhook_trigger", {}),
            ("schedule_trigger", dict(cron="* * * * *", timezone="Asia/Kolkata")),
        ]:
            client.patch(
                path, json=dict(draft_definition=trigger_graph(kind, config))
            ).raise_for_status()
            activation = client.post(path + "/activate").raise_for_status().json()
            if kind == "webhook_trigger":
                # Keep the one-time endpoint and secret out of diagnostics.
                url = activation["path"].split("/api/v1/")[1]
                assert client.post(url, json={}).status_code == 404
                result = client.post(
                    url,
                    json=dict(value=7),
                    headers={"X-FlowForge-Secret": activation["secret"]},
                )
                assert result.status_code == 202
                assert wait(client, result.json()["id"])[-1]["output_data"]["body"] == {
                    "value": 7
                }
                print("Webhook authentication and worker passed", flush=True)
            else:
                for _ in range(76):
                    scheduled = [
                        run
                        for run in client.get(path + "/executions").json()
                        if run["trigger_type"] == "schedule"
                    ]
                    if scheduled:
                        break
                    sleep(1)
                assert len(scheduled) == 1
                assert (
                    "scheduled_at"
                    in wait(client, scheduled[0]["id"])[-1]["output_data"]
                )
                print("Real cron tick passed", flush=True)
            client.post(path + "/deactivate").raise_for_status()
    finally:
        client.delete(path).raise_for_status()
        client.post("auth/logout").raise_for_status()


if __name__ == "__main__":
    with httpx.Client(base_url="http://127.0.0.1:8000/api/v1/", timeout=15) as client:
        check(client)

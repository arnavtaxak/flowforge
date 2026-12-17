def test_health(client):
    assert client.get("health").json() == {"status": "ok"}
    assert client.get("ready").status_code == 503

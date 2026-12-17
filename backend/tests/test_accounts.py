from app.db.session import Session
from app.models.entities import Login, now


def signup(client, name="student"):
    body = dict(
        email=name + "@example.com", password="test-password", display_name=name
    )
    response = client.post("auth/register", json=body)
    assert response.status_code == 201, response.text
    client.headers["Authorization"] = "Bearer " + response.json()["access_token"]
    return body


def test_auth(client):
    assert client.get("workflows").status_code in (401, 403)
    form = signup(client)
    assert "password_hash" not in client.get("auth/me").text
    assert client.post("auth/register", json=form).status_code == 409
    assert client.post("auth/logout").status_code == 204
    assert client.get("auth/me").status_code == 401
    form.pop("display_name")
    client.headers["Authorization"] = (
        "Bearer " + client.post("auth/login", json=form).json()["access_token"]
    )
    with Session.begin() as db:
        db.query(Login).update({"expires_at": now()})
    assert client.get("auth/me").status_code == 401
    assert (
        client.post(
            "auth/login", json={**form, "password": "wrong-password"}
        ).status_code
        == 401
    )


def test_ownership(client):
    signup(client)
    assert client.post("workflows", json={"name": " "}).status_code == 422
    item = client.post("workflows", json={"name": "private"}).json()
    path = "workflows/" + item["id"]
    assert client.patch(path, json={"name": "updated"}).json()["name"] == "updated"
    token = client.headers["Authorization"]
    signup(client, "other")
    assert client.get("workflows").json() == []
    assert (
        client.get(path).status_code
        == client.delete(path).status_code
        == client.patch(path, json={"name": "stolen"}).status_code
        == 404
    )
    client.headers["Authorization"] = token
    assert client.delete(path).status_code == 204

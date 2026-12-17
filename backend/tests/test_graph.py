import pytest
from test_accounts import signup

from app.engine.graph.plan import Invalid, validate
from app.schemas.contracts import Graph


def node(id, kind="output", **config):
    return dict(
        id=id, type=kind, position=dict(x=1, y=1), data=dict(label=id, config=config)
    )


def graph(nodes=None, pairs=None):
    if nodes is None:
        nodes = [node("t", "manual_trigger"), node("a"), node("b"), node("m", "merge")]
    if pairs is None:
        pairs = ["ta", "tb", "am", "bm"]
    return dict(
        schemaVersion=1,
        nodes=nodes,
        edges=[
            dict(id=str(i), source=p[0], target=p[1], sourceHandle=p[2:] or None)
            for i, p in enumerate(pairs)
        ],
    )


def test_order():
    plan = validate(Graph(**graph()))
    assert [n.id for n in plan.order] == list("tabm")
    assert len(plan.incoming["m"]) == 2


@pytest.mark.parametrize(
    "edges,reason",
    [
        (["ta", "ab", "ba"], "cycle"),
        (["ta", "ab"], "unreachable"),
        (["ta", "ta"], "Duplicate"),
        (["tx"], "unknown"),
        (["at"], "incoming"),
        (["tatrue"], "handle"),
    ],
)
def test_edges(edges, reason):
    with pytest.raises(Invalid, match=reason):
        validate(Graph(**graph(pairs=edges)))


@pytest.mark.parametrize(
    "extra,reason",
    [
        (node("a"), "Duplicate"),
        (node("c", "invalid"), "Unknown"),
        (node("x", "webhook_trigger"), "trigger"),
        (node("x", "transform"), "mapping"),
    ],
)
def test_nodes(extra, reason):
    value = graph()
    value["nodes"].append(extra)
    with pytest.raises(Invalid, match=reason):
        validate(Graph(**value))


def test_limit(monkeypatch):
    monkeypatch.setenv("MAX_NODES", "3")
    with pytest.raises(Invalid, match="limit"):
        validate(Graph(**graph()))


def test_publish(client):
    signup(client)
    path = "workflows/" + client.post("workflows", json={"name": "Demo"}).json()["id"]
    assert client.post(path + "/validate").status_code == 422
    client.patch(path, json={"draft_definition": graph()})
    assert client.post(path + "/validate").json()["order"] == list("tabm")
    assert client.post(path + "/publish").status_code == 201
    assert len(client.get(path + "/versions").json()) == 1


def test_unknown_node_cannot_break_editor(client):
    signup(client)
    draft = graph([node("bad", "unknown")], [])
    assert (
        client.post(
            "workflows", json=dict(name="Invalid", draft_definition=draft)
        ).status_code
        == 422
    )

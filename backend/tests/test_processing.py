import socket

import pytest
from test_graph import graph, node

from app.engine.context.values import Context, Failure, Transient
from app.engine.executor.run import execute
from app.engine.graph.plan import validate
from app.integrations.transport import request
from app.schemas.contracts import Graph


@pytest.mark.parametrize("value,active,inactive", [(4, "x", "b"), (1, "b", "x")])
def test_branches(value, active, inactive):
    data = graph(
        [
            node("t", "manual_trigger"),
            node("c", "condition", left="{{ input.n }}", operator="gt", right=2),
            node("a"),
            node("x"),
            node("b"),
            node("m", "merge"),
        ],
        ["tc", "catrue", "cbfalse", "ax", "xm", "bm"],
    )
    events = {}
    result = execute(
        validate(Graph(**data)),
        Context("id", {"n": value}),
        lambda n, i, s, *rest: events.update({n.id: s}),
    )
    assert result["m"]["output"] == {active: {"n": value}}
    assert events[inactive] == "SKIPPED"
    if value == 1:
        assert events["a"] == "SKIPPED"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://169.254.169.254/",
        "http://168.63.129.16/",
        "file:///tmp",
        "http://10.2.3.4",
        "http://[::1]/",
        "http://127.1",
        "https://user@public.com",
        "https://example.com:8080",
    ],
)
def test_restricted(url):
    with pytest.raises(Failure):
        request(url, "GET", 1)


def test_mixed_dns(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **kw: [(0, 0, 0, 0, (ip, 80)) for ip in ["8.8.8.8", "10.0.0.1"]],
    )
    with pytest.raises(Failure):
        request("http://example.org", "GET", 1)


def test_retry(monkeypatch):
    attempts = []

    def fake(**kw):
        attempts.append(kw)
        if len(attempts) == 1:
            raise Transient("temporary")
        return {"status": 200, "body": True}

    monkeypatch.setattr("app.engine.nodes.processing.request", fake)
    monkeypatch.setattr("time.sleep", lambda _: None)
    data = graph(
        [
            node("t", "manual_trigger"),
            node("h", "http_request", url="https://example.com"),
        ],
        ["th"],
    )
    assert (
        execute(validate(Graph(**data)), Context("id", {}))["h"]["output"]["status"]
        == 200
    )
    assert len(attempts) == 2

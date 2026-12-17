import pytest
from test_graph import graph, node

from app.engine.context.values import Context, Failure
from app.engine.executor.run import execute
from app.engine.graph.plan import validate
from app.schemas.contracts import Graph


def simple():
    return graph(
        [
            node("t", "manual_trigger"),
            node(
                "a",
                "transform",
                mapping={
                    "count": "{{ trigger.n }}",
                    "msg": "Got {{ nodes.t.output.n }}",
                },
            ),
            node("b"),
        ],
        ["ta", "ab"],
    )


def test_mapping():
    results = execute(validate(Graph(**simple())), Context("id", {"n": 2}))
    assert results["b"]["output"] == {"count": 2, "msg": "Got 2"}


@pytest.mark.parametrize(
    "expr",
    [
        "{{ trigger.x }}",
        "{{ nodes.later.output }}",
        "{{ trigger.n.name }}",
        "{{ eval(1) }}",
        "{{ trigger.n",
        "{{ trigger.__class__ }}",
    ],
)
def test_bad_reference(expr):
    with pytest.raises(Failure):
        Context("id", {"n": 2}).resolve(expr)


def test_failed_step():
    events = []
    with pytest.raises(Failure):
        execute(
            validate(Graph(**simple())),
            Context("id", {}),
            lambda *args: events.append(args),
        )
    assert events[-1][2] == "FAILED"
    assert events[-1][0].id == "a"

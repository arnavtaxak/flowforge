import os
from collections import deque
from dataclasses import dataclass

from pydantic import ValidationError

from app.engine.nodes.config import schemas
from app.schemas.contracts import Edge, Graph, Node


class Invalid(ValueError):
    pass


@dataclass
class Plan:
    order: list[Node]
    incoming: dict[str, list[Edge]]
    outgoing: dict[str, list[Edge]]


def validate(graph: Graph) -> Plan:
    nodes = {n.id: n for n in graph.nodes}
    if len(nodes) != len(graph.nodes):
        raise Invalid("Duplicate node ID.")
    if len(nodes) > int(os.getenv("MAX_NODES", "100")):
        raise Invalid("Workflow exceeds the node limit.")
    for n in nodes.values():
        if n.type not in schemas:
            raise Invalid(f"Unknown node type {n.type}.")
        try:
            schemas[n.type].model_validate(n.data.config)
        except ValidationError as error:
            problem = error.errors(include_input=False)[0]
            if "credential_id" in problem["loc"]:
                raise Invalid(f"Select a credential for {n.data.label}.")
            raise Invalid(
                f"Node {n.id} needs valid {'.'.join(map(str, problem['loc']))}."
            )
    triggers = [n.id for n in nodes.values() if n.type.endswith("_trigger")]
    if len(triggers) != 1:
        raise Invalid("Add exactly one trigger.")
    root = triggers[0]
    outgoing = {key: [] for key in nodes}
    incoming = {key: [] for key in nodes}
    ids = set()
    connections = set()
    for edge in graph.edges:
        a, b, port = edge.source, edge.target, edge.sourceHandle
        if a not in nodes or b not in nodes:
            raise Invalid(f"Edge {edge.id} references an unknown node.")
        if edge.id in ids or (a, b, port) in connections:
            raise Invalid("Duplicate edge ID or connection.")
        ids.add(edge.id)
        connections.add((a, b, port))
        ports = ("true", "false") if nodes[a].type == "condition" else (None,)
        if port not in ports:
            raise Invalid(f"Invalid branch handle on {a}.")
        outgoing[a].append(edge)
        incoming[b].append(edge)
    if incoming[root]:
        raise Invalid("Triggers cannot have incoming edges.")

    # Each edge removes one dependency exactly once.
    degree = {key: len(edges) for key, edges in incoming.items()}
    queue = deque(key for key in nodes if not degree[key])
    reachable = {root}
    order = []
    while queue:
        key = queue.popleft()
        order.append(nodes[key])
        for edge in outgoing[key]:
            if key in reachable:
                reachable.add(edge.target)
            degree[edge.target] -= 1
            if not degree[edge.target]:
                queue.append(edge.target)
    if len(order) != len(nodes):
        raise Invalid("Workflow contains a cycle.")
    for key in nodes:
        if key not in reachable:
            raise Invalid(f"Node {key} is unreachable from the trigger.")
    return Plan(order, incoming, outgoing)

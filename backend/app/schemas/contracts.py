from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    JsonValue,
    StringConstraints,
    field_validator,
)

from app.engine.context.values import redact


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Id = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,80}$")]


class SignIn(Strict):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class Register(SignIn):
    display_name: str = Field(min_length=1, max_length=80, pattern=r"\S")


class Profile(BaseModel):
    id: str
    email: str
    display_name: str


class Position(Strict):
    x: float
    y: float


class Data(Strict):
    label: Name
    config: dict[str, JsonValue] = {}


class Node(Strict):
    id: Id
    type: Id
    position: Position
    data: Data


class Edge(Strict):
    id: Id
    source: Id
    target: Id
    sourceHandle: str | None = None


class Graph(Strict):
    @field_validator("nodes")
    @classmethod
    def protect_config(cls, nodes):
        for node in nodes:
            config = node.data.config
            if (
                redact(config) != config
                or "discord.com/api/webhooks/" in str(config).lower()
            ):
                raise ValueError("Keep secrets in Credentials.")
        return nodes

    schemaVersion: Literal[1]
    nodes: list[Node] = Field(max_length=500)
    edges: list[Edge] = Field(max_length=2000)


def editable(graph: Graph):
    # Drafts can be incomplete, but must be renderable in the editor.
    from app.engine.nodes.config import schemas

    seen = set()
    for node in graph.nodes:
        if node.type not in schemas or node.id in seen:
            raise ValueError("Unknown node type or duplicate node ID.")
        seen.add(node.id)
    return graph


Draft = Annotated[Graph, AfterValidator(editable)]


class CreateFlow(Strict):
    name: Name
    description: str = Field(default="", max_length=2000)
    draft_definition: Draft = Graph(schemaVersion=1, nodes=[], edges=[])


class PatchFlow(Strict):
    name: Name | None = None
    description: str | None = Field(default=None, max_length=2000)
    draft_definition: Draft | None = None


class WorkflowView(CreateFlow):
    model_config = ConfigDict(from_attributes=True)
    id: str
    updated_at: datetime
    is_active: bool
    active_version_id: str | None

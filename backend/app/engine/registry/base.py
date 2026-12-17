from dataclasses import dataclass
from typing import Callable

from app.engine.nodes.config import schemas


@dataclass(frozen=True)
class Spec:
    type: str
    name: str
    category: str
    execute: Callable
    output: str
    attempts: int = 1
    timeout: int = 15
    dynamic: tuple[str, ...] = ()

    @property
    def schema(self):
        return schemas[self.type]


registry: dict[str, Spec] = {}


def register(kind, name, category, output, **policy):
    def decorate(function):
        if kind in registry:
            raise RuntimeError("Duplicate node registration")
        registry[kind] = Spec(kind, name, category, function, output, **policy)
        return function

    return decorate

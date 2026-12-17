import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable


class Failure(Exception):
    """Safe to show to a workflow owner."""


class Missing(Failure):
    pass


class Transient(Failure):
    pass


MAX_BYTES = 131072
PATH = re.compile(r"(?:trigger|input|nodes\.[\w-]+\.output)(?:\.[\w-]+)*", re.ASCII)
TOKEN = re.compile(r"{{\s*([^{}]*?)\s*}}")
SENSITIVE = re.compile(
    r"authorization|password|passwd|token|cookie|secret|api[-_]?key|private[-_]?key",
    re.I,
)


def bounded(value):
    size = 0
    for chunk in json.JSONEncoder(allow_nan=False).iterencode(value):
        size += len(chunk)
        if size > MAX_BYTES:
            raise Failure("Payload exceeds 128 KiB.")
    return value


def redact(value):
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, dict):
        return {
            k: "[redacted]" if SENSITIVE.search(k) else redact(v)
            for k, v in value.items()
        }
    return value


@dataclass
class Context:
    execution_id: str
    trigger: dict
    credential: Callable | None = None
    nodes: dict = field(default_factory=dict)
    current: Any = None
    metadata: dict = field(default_factory=dict)
    timeout: float = 15

    def lookup(self, path):
        if not PATH.fullmatch(path):
            raise Failure("Invalid variable path.")
        value = {"trigger": self.trigger, "nodes": self.nodes, "input": self.current}
        for key in path.split("."):
            if isinstance(value, dict):
                if key not in value:
                    raise Missing("Missing field or node has not executed.")
                value = value[key]
            elif isinstance(value, list) and key.isdigit() and len(key) < 9:
                if int(key) >= len(value):
                    raise Missing("Index out of bounds.")
                value = value[int(key)]
            else:
                raise Failure("Cannot traverse this value.")
        return value

    def resolve(self, value):
        if isinstance(value, dict):
            return bounded({k: self.resolve(v) for k, v in value.items()})
        if isinstance(value, list):
            return bounded([self.resolve(v) for v in value])
        if not isinstance(value, str):
            return value
        match = TOKEN.fullmatch(value)
        if match:
            return self.lookup(match[1])
        pieces = []
        end = 0
        length = 0
        for match in TOKEN.finditer(value):
            text = value[end : match.start()]
            field = self.lookup(match[1])
            if "{{" in text or "}}" in text or isinstance(field, (dict, list)):
                raise Failure("Invalid text interpolation.")
            rendered = field if isinstance(field, str) else json.dumps(field)
            length += len(text) + len(rendered)
            if length > MAX_BYTES:
                raise Failure("Interpolated text too long.")
            pieces.extend((text, rendered))
            end = match.end()
        tail = value[end:]
        if "{{" in tail or "}}" in tail:
            raise Failure("Malformed expression.")
        return "".join(pieces) + tail

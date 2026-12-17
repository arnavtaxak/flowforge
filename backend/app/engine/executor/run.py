import os
import time

from pydantic import ValidationError

from app.engine.context.values import Context, Failure, Transient, bounded
from app.engine.nodes import actions, basic, processing  # noqa: F401
from app.engine.registry.base import registry


def execute(plan, context: Context, record=lambda *args: None):
    active = set()
    deadline = time.monotonic() + int(os.getenv("RUN_TIMEOUT", "120"))
    for node in plan.order:
        sources = {
            e.source: context.nodes[e.source]["output"]
            for e in plan.incoming[node.id]
            if e.id in active
        }
        if plan.incoming[node.id] and not sources:
            record(node, 1, "SKIPPED", None, None, None)
            continue
        if not sources:
            context.current = context.trigger
        elif len(sources) == 1 and node.type != "merge":
            context.current = next(iter(sources.values()))
        else:
            context.current = sources
        bounded(context.current)
        spec = registry.get(node.type)
        for attempt in range(1, (spec.attempts if spec else 1) + 1):
            record(node, attempt, "RUNNING", context.current, None, None)
            try:
                if not spec:
                    raise Failure("Node implementation unavailable.")
                context.timeout = min(
                    spec.timeout,
                    float(os.getenv("NODE_TIMEOUT", "15")),
                    deadline - time.monotonic(),
                )
                if context.timeout <= 0:
                    raise Failure("Execution timed out.")
                config = dict(node.data.config)
                for key in spec.dynamic:
                    if key in config:
                        config[key] = context.resolve(config[key])
                start = time.monotonic()
                output = bounded(
                    spec.execute(context, spec.schema.model_validate(config))
                )
                if time.monotonic() - start > context.timeout:
                    raise Failure("Node timed out.")
            except Exception as error:
                if isinstance(error, ValidationError):
                    error = Failure(
                        "Resolved configuration has the wrong type or size."
                    )
                safe = (
                    error
                    if isinstance(error, Failure)
                    else Failure("Node execution failed.")
                )
                record(node, attempt, "FAILED", context.current, None, str(safe))
                if isinstance(error, Transient) and attempt < spec.attempts:
                    time.sleep(2 ** (attempt - 1))
                    continue
                raise safe from None
            record(node, attempt, "SUCCEEDED", context.current, output, None)
            context.nodes[node.id] = {"output": output}
            for edge in plan.outgoing[node.id]:
                if (
                    edge.sourceHandle is None
                    or edge.sourceHandle == context.metadata.get("branch")
                ):
                    active.add(edge.id)
            break
    return context.nodes

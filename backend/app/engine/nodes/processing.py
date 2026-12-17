import operator

from app.engine.context.values import Failure, Missing
from app.engine.registry.base import register
from app.integrations.transport import request


@register(
    "http_request",
    "HTTP request",
    "Processing",
    "{status, body}",
    attempts=3,
    dynamic=("url", "query", "headers", "body"),
)
def http(context, config):
    return request(timeout=context.timeout, **config.model_dump())


comparisons = {
    "gt": operator.gt,
    "gte": operator.ge,
    "lt": operator.lt,
    "lte": operator.le,
}


@register("condition", "Condition", "Processing", "Original input on matching port")
def condition(context, config):
    op = config.operator
    if op == "exists":
        try:
            match = context.resolve(config.left) is not None
        except Missing:
            match = False
    else:
        left = context.resolve(config.left)
        right = context.resolve(config.right)
        if op in comparisons:
            if any(type(v) not in (int, float) for v in (left, right)):
                raise Failure("Compare two numbers.")
            match = comparisons[op](left, right)
        elif op == "contains":
            if not isinstance(left, (str, list, dict)) or (
                not isinstance(left, list) and not isinstance(right, str)
            ):
                raise Failure("Invalid contains operands.")
            match = right in left
        else:
            equal = left == right and isinstance(left, bool) == isinstance(right, bool)
            match = equal if op == "eq" else not equal
    context.metadata["branch"] = "true" if match else "false"
    return context.current

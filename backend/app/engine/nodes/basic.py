from app.engine.registry.base import register


@register("schedule_trigger", "Schedule", "Triggers", "Scheduled time")
@register("manual_trigger", "Manual trigger", "Triggers", "Trigger payload")
def trigger(context, config):
    return context.trigger


@register(
    "transform",
    "Transform data",
    "Processing",
    "Mapped JSON object",
    dynamic=("mapping",),
)
def transform(context, config):
    return config.mapping


@register("output", "Output", "Actions", "Unchanged input")
@register("merge", "Merge", "Processing", "Active inputs by source ID")
def passthrough(context, config):
    return context.current

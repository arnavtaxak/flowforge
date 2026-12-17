def node(id, kind, label, x, y=100, **config):
    return dict(
        id=id, type=kind, position=dict(x=x, y=y), data=dict(label=label, config=config)
    )


def template(name, description, nodes, pairs, requires=None):
    edges = [
        dict(id=f"e{i}", source=a, target=b, sourceHandle=handle)
        for i, (a, b, handle) in enumerate(pairs)
    ]
    return dict(
        name=name,
        description=description,
        requires=requires,
        draft_definition=dict(schemaVersion=1, nodes=nodes, edges=edges),
    )


templates = {
    "fetch": template(
        "Data Fetcher",
        "Fetch a public todo and select its title and completion status.",
        [
            node("start", "manual_trigger", "Start", 0, payload={}),
            node(
                "fetch",
                "http_request",
                "Fetch todo",
                280,
                url="https://jsonplaceholder.typicode.com/todos/1",
            ),
            node(
                "select",
                "transform",
                "Select fields",
                560,
                mapping={
                    "title": "{{ input.body.title }}",
                    "done": "{{ input.body.completed }}",
                },
            ),
            node("result", "output", "Result", 840),
        ],
        [
            ("start", "fetch", None),
            ("fetch", "select", None),
            ("select", "result", None),
        ],
    ),
    "notify": template(
        "Smart Notification",
        "Send urgent messages to Discord and log the rest.",
        [
            node("event", "webhook_trigger", "Message received", 0),
            node(
                "urgent",
                "condition",
                "Is it urgent?",
                290,
                left="{{ trigger.body.urgent }}",
                operator="eq",
                right=True,
            ),
            node(
                "send",
                "discord",
                "Notify team",
                600,
                -10,
                credential_id="",
                message="{{ trigger.body.message }}",
            ),
            node("archive", "output", "Log message", 600, 210),
        ],
        [
            ("event", "urgent", None),
            ("urgent", "send", "true"),
            ("urgent", "archive", "false"),
        ],
        "Discord",
    ),
    "summary": template(
        "AI Summary",
        "Turn a block of text into a concise summary.",
        [
            node(
                "input",
                "manual_trigger",
                "Source text",
                0,
                payload={"text": "Replace this text with your notes."},
            ),
            node(
                "summarize",
                "ai_summary",
                "Summarize",
                280,
                credential_id="",
                text="{{ input.text }}",
            ),
            node("result", "output", "Summary", 560),
        ],
        [("input", "summarize", None), ("summarize", "result", None)],
        "OpenAI",
    ),
}

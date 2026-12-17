"""Bound JSON before FastAPI parses it, including chunked request bodies."""

import json
from time import monotonic

from starlette.responses import JSONResponse

MAX_REQUEST = 262144


class Limits:
    def __init__(self, app):
        self.app = app
        self.counts = {}
        self.window = 0

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def reject(status, message):
            await JSONResponse({"detail": message}, status_code=status)(
                scope, receive, send
            )

        path = scope["path"]
        if path.endswith(("/ready", "/health")) and scope["method"] == "GET":
            return await self.app(scope, receive, send)
        window = int(monotonic() / 60)
        if window != self.window:
            self.counts.clear()
            self.window = window
        bucket = (
            "auth"
            if path.endswith(("/login", "/register"))
            else "write"
            if scope["method"] != "GET"
            else "read"
        )
        key = (scope["client"][0], bucket)
        self.counts[key] = self.counts.get(key, 0) + 1
        if self.counts[key] > {"auth": 30, "write": 120, "read": 900}[bucket]:
            return await reject(429, "Too many requests. Retry in a minute.")
        data = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            data.extend(message.get("body", b""))
            if len(data) > MAX_REQUEST:
                return await reject(413, "Request exceeds 256 KiB.")
            if not message.get("more_body"):
                break
        if data:
            try:
                decoded = json.loads(data)
                encoded = json.dumps(
                    decoded, allow_nan=False, ensure_ascii=False
                ).encode()
                if b"\\u0000" in encoded:
                    return await reject(400, "Unsupported JSON character.")
            except (UnicodeError, ValueError, RecursionError):
                return await reject(400, "Invalid JSON.")

        async def replay():
            return {"type": "http.request", "body": bytes(data)}

        async def no_cache(event):
            if event["type"] == "http.response.start":
                event["headers"].extend(
                    [
                        (b"cache-control", b"no-store"),
                        (b"x-content-type-options", b"nosniff"),
                    ]
                )
            await send(event)

        return await self.app(scope, replay, no_cache)

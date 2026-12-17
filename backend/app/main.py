import os

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from redis import Redis
from sqlalchemy import text

from app.api.routes import (
    accounts,
    credentials,
    executions,
    templates,
    triggers,
    versions,
    workflows,
)
from app.core.limits import Limits
from app.db.session import engine
from app.engine.graph.plan import Invalid

app = FastAPI(title="FlowForge", version="1.0")
prefix = "/api/v1"


@app.get(prefix + "/health")
def health():
    return {"status": "ok"}


@app.get(prefix + "/ready")
def ready():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1 FROM users LIMIT 1"))
        Redis.from_url(
            os.environ["REDIS_URL"], socket_connect_timeout=2, socket_timeout=2
        ).ping()
    except Exception:
        raise HTTPException(503, "Storage unavailable")
    return {"status": "ready"}


@app.exception_handler(Invalid)
async def invalid_graph(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.exception_handler(RequestValidationError)
async def bad_form(request, exc):
    return JSONResponse(
        {"detail": "Invalid request. Check the submitted fields."}, status_code=422
    )


app.add_middleware(Limits)
for module in (
    accounts,
    workflows,
    versions,
    executions,
    credentials,
    triggers,
    templates,
):
    app.include_router(module.router, prefix=prefix)

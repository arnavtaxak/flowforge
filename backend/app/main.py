import os
from fastapi import FastAPI, HTTPException
from redis import Redis
from sqlalchemy import text
from app.db.session import engine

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


from app.api.routes import accounts  # noqa: E402

app.include_router(accounts.router, prefix=prefix)
from app.api.routes import workflows  # noqa: E402

app.include_router(workflows.router, prefix=prefix)
from app.api.routes import versions  # noqa: E402

app.include_router(versions.router, prefix=prefix)
from fastapi.responses import JSONResponse  # noqa: E402
from app.engine.graph.plan import Invalid  # noqa: E402


@app.exception_handler(Invalid)
async def invalid_graph(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=422)


from app.api.routes import executions  # noqa: E402

app.include_router(executions.router, prefix=prefix)

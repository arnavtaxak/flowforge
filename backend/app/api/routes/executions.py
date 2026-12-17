from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import JsonValue

from app.core.auth import DB, Flow, Owner
from app.models.entities import Execution, Step
from app.services.jobs import finish, history, prepare, submit

router = APIRouter()


def owned_run(id: str, db: DB, user: Owner):
    job = history(db, user).filter(Execution.id == id).first()
    if not job:
        raise HTTPException(404, "Execution not found")
    return job


Run = Annotated[Execution, Depends(owned_run)]


@router.post("/workflows/{id}/execute", status_code=202)
def start(flow: Flow, db: DB, payload: dict[str, JsonValue] | None = None):
    return submit(db, prepare(db, flow, payload))


def summaries(query):
    return [
        dict(
            id=j.id,
            workflow_id=j.workflow_id,
            status=j.status,
            trigger_type=j.trigger_type,
            created_at=j.created_at,
            started_at=j.started_at,
            finished_at=j.finished_at,
            error_message=j.error_message,
        )
        for j in query.limit(100)
    ]


@router.get("/executions")
def all_runs(db: DB, user: Owner):
    return summaries(history(db, user))


@router.get("/workflows/{id}/executions")
def workflow_runs(flow: Flow, db: DB, user: Owner):
    return summaries(history(db, user).filter(Execution.workflow_id == flow.id))


@router.get("/executions/{id}")
def detail(job: Run):
    return job


@router.get("/executions/{id}/nodes")
def nodes(job: Run, db: DB):
    return (
        db.query(Step)
        .filter_by(execution_id=job.id)
        .order_by(Step.started_at.asc().nullslast(), Step.node_id, Step.attempt_number)
        .all()
    )


@router.post("/executions/{id}/cancel")
def cancel(job: Run, db: DB):
    if not finish(db, job.id, "CANCELLED", allowed=("QUEUED", "RUNNING")):
        raise HTTPException(409, "Already finished")
    return {"status": "CANCELLED"}

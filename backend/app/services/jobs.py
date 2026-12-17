from fastapi import HTTPException
from sqlalchemy import update

from app.engine.context.values import Failure, bounded, redact
from app.engine.graph.plan import Invalid, validate
from app.models.entities import Execution, Step, Workflow, now
from app.schemas.contracts import Graph


def prepare(db, flow, payload=None, version=None, trigger="manual"):
    definition = version.definition if version else flow.draft_definition
    plan = validate(Graph.model_validate(definition))
    if payload is None:
        payload = plan.order[0].data.config.get("payload", {})
    try:
        payload = bounded(redact(payload))
    except Failure as exc:
        raise Invalid(str(exc))
    job = Execution(
        workflow_id=flow.id,
        workflow_version_id=version.id if version else None,
        definition_snapshot=definition,
        trigger_payload=payload,
        trigger_type=trigger,
    )
    db.add(job)
    db.flush()
    for node in plan.order:
        db.add(Step(execution_id=job.id, node_id=node.id, node_type=node.type))
    return job


def finish(db, id, status, message=None, allowed=("RUNNING",)):
    changed = db.execute(
        update(Execution)
        .where(Execution.id == id, Execution.status.in_(allowed))
        .values(status=status, error_message=message, finished_at=now())
    ).rowcount
    if changed:
        for state, new in [
            ("RUNNING", "FAILED" if status == "FAILED" else "SKIPPED"),
            ("PENDING", "SKIPPED"),
        ]:
            db.query(Step).filter_by(execution_id=id, status=state).update(
                dict(
                    status=new,
                    finished_at=now(),
                    error_message=message if state == "RUNNING" else None,
                )
            )
    db.commit()
    return changed


def submit(db, job):
    from app.workers.tasks import run

    db.commit()
    try:
        run.apply_async(args=[job.id], retry=False)
    except Exception:
        finish(db, job.id, "FAILED", "Task broker unavailable.", ("QUEUED",))
        raise HTTPException(503, "Task broker unavailable.")
    return {"id": job.id, "status": "QUEUED"}


def history(db, user):
    return (
        db.query(Execution)
        .join(Workflow, Execution.workflow_id == Workflow.id)
        .filter(Workflow.user_id == user.id)
        .order_by(Execution.created_at.desc())
    )

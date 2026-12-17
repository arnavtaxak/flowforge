import secrets
from fastapi import APIRouter, HTTPException, Header, Request
from pydantic import JsonValue
from app.core.auth import Flow, DB, digest
from app.models.entities import Schedule, Webhook, Workflow, Version
from app.services.versions import publish, check
from app.services.jobs import prepare, submit
from app.workers.scheduler import next_run
from app.models.entities import now

router = APIRouter()


def disable(db, flow):
    for model in (Schedule, Webhook):
        db.query(model).filter_by(workflow_id=flow.id).update({"enabled": False})
    flow.is_active = False
    flow.active_version_id = None


@router.post("/workflows/{id}/deactivate")
def deactivate(flow: Flow, db: DB):
    db.refresh(flow, with_for_update=True)
    disable(db, flow)
    db.commit()
    return {"active": False}


@router.post("/workflows/{id}/activate")
def activate(flow: Flow, db: DB):
    version = publish(db, flow)
    plan = check(flow)
    disable(db, flow)
    flow.active_version_id = version.id
    flow.is_active = True
    result = {"active": True, "version": version.version_number}
    root = plan.order[0]
    if root.type == "webhook_trigger":
        token = secrets.token_urlsafe(32)
        secret = secrets.token_urlsafe(32)
        db.add(
            Webhook(
                workflow_id=flow.id,
                token_hash=digest(token),
                secret_hash=digest(secret),
            )
        )
        result.update(path="/api/v1/webhooks/" + token, secret=secret)
    elif root.type == "schedule_trigger":
        config = root.data.config
        db.add(
            Schedule(
                workflow_id=flow.id,
                schedule_expression=config["cron"],
                timezone=config["timezone"],
                next_run_at=next_run(config["cron"], config["timezone"], now()),
            )
        )
    db.commit()
    return result


@router.post("/webhooks/{token}", status_code=202)
def hook(
    token: str,
    body: dict[str, JsonValue],
    request: Request,
    db: DB,
    x_flowforge_secret: str = Header(default=""),
):
    entry = db.query(Webhook).filter_by(token_hash=digest(token), enabled=True).first()
    if not entry or not secrets.compare_digest(
        entry.secret_hash, digest(x_flowforge_secret)
    ):
        raise HTTPException(404, "Unknown webhook")
    flow = db.get(Workflow, entry.workflow_id, with_for_update=True)
    if (
        not flow
        or not flow.is_active
        or not db.get(Webhook, entry.id, populate_existing=True).enabled
    ):
        raise HTTPException(404, "Inactive webhook")
    payload = {"body": body, "query": dict(request.query_params)}
    return submit(
        db,
        prepare(db, flow, payload, db.get(Version, flow.active_version_id), "webhook"),
    )

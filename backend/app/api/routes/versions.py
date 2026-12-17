from fastapi import APIRouter

from app.core.auth import DB, Flow
from app.models.entities import Version
from app.services.versions import check, publish

router = APIRouter(prefix="/workflows/{id}")


@router.post("/validate")
def validate_flow(flow: Flow):
    return {"order": [node.id for node in check(flow).order]}


@router.post("/publish", status_code=201)
def publish_flow(flow: Flow, db: DB):
    version = publish(db, flow)
    db.commit()
    return version


@router.get("/versions")
def versions(flow: Flow, db: DB):
    return (
        db.query(Version)
        .filter_by(workflow_id=flow.id)
        .order_by(Version.version_number.desc())
        .all()
    )

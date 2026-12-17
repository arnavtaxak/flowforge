from sqlalchemy import func

from app.engine.graph.plan import validate
from app.models.entities import Version
from app.schemas.contracts import Graph


def check(flow):
    return validate(Graph.model_validate(flow.draft_definition))


def publish(db, flow):
    db.refresh(flow, with_for_update=True)
    check(flow)
    latest = (
        db.query(func.max(Version.version_number))
        .filter_by(workflow_id=flow.id)
        .scalar()
    )
    version = Version(
        workflow_id=flow.id,
        version_number=(latest or 0) + 1,
        definition=flow.draft_definition,
    )
    db.add(version)
    db.flush()
    return version

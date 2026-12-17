from fastapi import APIRouter, HTTPException

from app.api.routes.workflows import create
from app.core.auth import DB, Owner
from app.schemas.contracts import CreateFlow, WorkflowView
from app.services.templates import templates

router = APIRouter(prefix="/templates")


@router.get("")
def list_templates(user: Owner):
    return [{**t, "id": key} for key, t in templates.items()]


@router.post("/{id}/instantiate", response_model=WorkflowView, status_code=201)
def instantiate(id: str, user: Owner, db: DB):
    if id not in templates:
        raise HTTPException(404, "Unknown template")
    return create(
        CreateFlow(**{k: v for k, v in templates[id].items() if k != "requires"}),
        db,
        user,
    )

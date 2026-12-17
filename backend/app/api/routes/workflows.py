from fastapi import APIRouter

from app.core.auth import DB, Flow, Owner
from app.models.entities import Workflow
from app.schemas.contracts import CreateFlow, PatchFlow, WorkflowView

router = APIRouter(prefix="/workflows")


@router.get("", response_model=list[WorkflowView])
def workflows(db: DB, user: Owner):
    return (
        db.query(Workflow)
        .filter_by(user_id=user.id)
        .order_by(Workflow.updated_at.desc())
        .all()
    )


@router.post("", response_model=WorkflowView, status_code=201)
def create(form: CreateFlow, db: DB, user: Owner):
    item = Workflow(**form.model_dump(), user_id=user.id)
    db.add(item)
    db.commit()
    return item


@router.get("/{id}", response_model=WorkflowView)
def read(flow: Flow):
    return flow


@router.patch("/{id}", response_model=WorkflowView)
def update(flow: Flow, form: PatchFlow, db: DB):
    for key, value in form.model_dump(exclude_none=True).items():
        setattr(flow, key, value)
    db.commit()
    return flow


@router.delete("/{id}", status_code=204)
def remove(flow: Flow, db: DB):
    db.delete(flow)
    db.commit()

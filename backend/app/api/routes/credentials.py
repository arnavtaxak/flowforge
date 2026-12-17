from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.auth import DB, Owner
from app.models.entities import Credential
from app.schemas.contracts import Name, Strict
from app.services.vault import encrypt

router = APIRouter(prefix="/credentials")


class Create(Strict):
    name: Name
    provider: Literal["discord", "openai"]
    secret: str = Field(min_length=8, max_length=1024)


class Change(Strict):
    name: Name | None = None
    secret: str | None = Field(default=None, min_length=8, max_length=1024)


class Public(BaseModel):
    id: str
    name: str
    provider: str


def owned(db, user, id):
    item = db.query(Credential).filter_by(user_id=user.id, id=id).first()
    if not item:
        raise HTTPException(404, "Credential not found")
    return item


@router.get("", response_model=list[Public])
def credentials(db: DB, user: Owner):
    return db.query(Credential).filter_by(user_id=user.id).all()


@router.post("", status_code=201, response_model=Public)
def create(form: Create, db: DB, user: Owner):
    item = Credential(
        user_id=user.id,
        name=form.name,
        provider=form.provider,
        encrypted_data=encrypt(form.provider, form.secret),
    )
    db.add(item)
    db.commit()
    return item


@router.patch("/{id}", response_model=Public)
def change(id: str, form: Change, db: DB, user: Owner):
    item = owned(db, user, id)
    if form.name:
        item.name = form.name
    if form.secret:
        item.encrypted_data = encrypt(item.provider, form.secret)
    db.commit()
    return item


@router.delete("/{id}", status_code=204)
def delete(id: str, db: DB, user: Owner):
    db.delete(owned(db, user, id))
    db.commit()

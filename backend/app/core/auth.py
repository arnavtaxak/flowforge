import hashlib
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import database
from app.models.entities import Login, User, Workflow, now

DB = Annotated[Session, Depends(database)]
Bearer = Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]


def digest(token: str):
    return hashlib.sha256(token.encode()).hexdigest()


def current(db: DB, auth: Bearer):
    user = (
        db.query(User)
        .join(Login)
        .filter(Login.token_hash == digest(auth.credentials), Login.expires_at > now())
        .first()
    )
    if not user:
        raise HTTPException(401, "Please sign in again")
    return user


Owner = Annotated[User, Depends(current)]


def owned(id: str, db: DB, user: Owner):
    workflow = db.query(Workflow).filter_by(id=id, user_id=user.id).first()
    if not workflow:
        raise HTTPException(404, "Workflow not found")
    return workflow


Flow = Annotated[Workflow, Depends(owned)]

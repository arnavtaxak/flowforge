import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError

from app.core.auth import DB, Bearer, Owner, digest
from app.models.entities import Login, User, now
from app.schemas.contracts import Profile, Register, SignIn

router = APIRouter(prefix="/auth")
hasher = PasswordHasher()
placeholder = hasher.hash(secrets.token_hex(32))


def issue(db, user):
    token = secrets.token_urlsafe(32)
    db.add(
        Login(
            user_id=user.id,
            token_hash=digest(token),
            expires_at=now() + timedelta(hours=12),
        )
    )
    db.commit()
    return {"access_token": token, "token_type": "bearer"}


@router.post("/register", status_code=201)
def register(form: Register, db: DB):
    user = User(
        email=form.email.lower(),
        password_hash=hasher.hash(form.password),
        display_name=form.display_name.strip(),
    )
    db.add(user)
    try:
        db.flush()
        return issue(db, user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")


@router.post("/login")
def login(form: SignIn, db: DB):
    user = db.query(User).filter_by(email=form.email.lower()).first()
    try:
        hasher.verify(user.password_hash if user else placeholder, form.password)
    except VerificationError:
        raise HTTPException(401, "Invalid email or password")
    if not user:
        raise HTTPException(401, "Invalid email or password")
    return issue(db, user)


@router.get("/me", response_model=Profile)
def me(user: Owner):
    return user


@router.post("/logout", status_code=204)
def logout(db: DB, user: Owner, auth: Bearer):
    db.query(Login).filter_by(token_hash=digest(auth.credentials)).delete()
    db.commit()

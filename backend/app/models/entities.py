from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB

from app.db.session import Base


def now():
    return datetime.now(timezone.utc)


def key():
    return Column(String(36), primary_key=True, default=lambda: str(uuid4()))


def link(table):
    return Column(
        String(36),
        ForeignKey(table + ".id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


def document(**kw):
    return Column(JSON().with_variant(JSONB(), "postgresql"), **kw)


def timestamp(**kw):
    return Column(DateTime(timezone=True), **kw)


class Created:
    created_at = timestamp(default=now, nullable=False)


class Audited(Created):
    updated_at = timestamp(default=now, onupdate=now, nullable=False)


class User(Audited, Base):
    __tablename__ = "users"
    id = key()
    email = Column(String(254), nullable=False, unique=True)
    password_hash = Column(String, nullable=False)
    display_name = Column(String(80), nullable=False)


class Login(Base):
    __tablename__ = "sessions"
    token_hash = Column(String(64), primary_key=True)
    user_id = link("users")
    expires_at = timestamp(nullable=False, index=True)


class Workflow(Audited, Base):
    __tablename__ = "workflows"
    id = key()
    user_id = link("users")
    name = Column(String(120), nullable=False)
    description = Column(Text, default="", nullable=False)
    draft_definition = document(nullable=False)
    active_version_id = Column(
        String(36),
        ForeignKey(
            "versions.id", name="fk_active", use_alter=True, ondelete="SET NULL"
        ),
    )
    is_active = Column(Boolean, default=False, nullable=False)


class Version(Created, Base):
    __tablename__ = "versions"
    __table_args__ = (UniqueConstraint("workflow_id", "version_number"),)
    id = key()
    workflow_id = link("workflows")
    version_number = Column(Integer, nullable=False)
    definition = document(nullable=False)


class Execution(Created, Base):
    __tablename__ = "executions"
    id = key()
    workflow_id = link("workflows")
    workflow_version_id = Column(
        String(36), ForeignKey("versions.id", ondelete="SET NULL")
    )
    definition_snapshot = document(nullable=False)
    trigger_type = Column(String, nullable=False)
    status = Column(String, default="QUEUED", nullable=False, index=True)
    trigger_payload = document(nullable=False)
    started_at = timestamp()
    finished_at = timestamp()
    error_message = Column(Text)


class Step(Base):
    __tablename__ = "node_executions"
    __table_args__ = (UniqueConstraint("execution_id", "node_id", "attempt_number"),)
    id = key()
    execution_id = link("executions")
    node_id = Column(String, nullable=False)
    node_type = Column(String, nullable=False)
    status = Column(String, default="PENDING", nullable=False)
    attempt_number = Column(Integer, default=1, nullable=False)
    input_data = document()
    output_data = document()
    started_at = timestamp()
    finished_at = timestamp()
    error_message = Column(Text)


class Credential(Audited, Base):
    __tablename__ = "credentials"
    id = key()
    user_id = link("users")
    name = Column(String(120), nullable=False)
    provider = Column(String, nullable=False)
    encrypted_data = Column(Text, nullable=False)


class Webhook(Created, Base):
    __tablename__ = "webhooks"
    id = key()
    workflow_id = link("workflows")
    token_hash = Column(String(64), unique=True, nullable=False)
    secret_hash = Column(String(64), nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)


class Schedule(Base):
    __tablename__ = "schedules"
    id = key()
    workflow_id = link("workflows")
    schedule_expression = Column(String, nullable=False)
    timezone = Column(String, nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    next_run_at = timestamp(nullable=False, index=True)

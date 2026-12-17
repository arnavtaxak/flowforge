import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

scratch = TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + (Path(scratch.name) / "test.db").as_posix(),
    FERNET_KEY=Fernet.generate_key().decode(),
    TESTING="1",
)
from app.db.session import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    Base.metadata.create_all(engine)
    with TestClient(app, base_url="http://testserver/api/v1/") as client:
        yield client
    Base.metadata.drop_all(engine)
    engine.dispose()

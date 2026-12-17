import os
import re

from cryptography.fernet import Fernet, InvalidToken

from app.db.session import Session
from app.engine.context.values import Failure
from app.engine.graph.plan import Invalid
from app.models.entities import Credential


def cipher():
    try:
        return Fernet(os.environ["FERNET_KEY"].encode())
    except (KeyError, ValueError):
        raise Invalid("Configure FERNET_KEY on the server.") from None


def encrypt(provider, secret):
    if provider == "discord" and not re.fullmatch(
        r"https://discord\.com/api/webhooks/\d+/[a-zA-Z0-9_.-]+", secret
    ):
        raise Invalid("Enter a Discord webhook URL.")
    if not secret.isascii() or not secret.isprintable() or " " in secret:
        raise Invalid("Invalid credential format.")
    return cipher().encrypt(secret.encode()).decode()


def reveal(owner, id, provider):
    with Session() as db:
        item = (
            db.query(Credential)
            .filter_by(id=id, user_id=owner, provider=provider)
            .first()
        )
        if not item:
            raise Failure(f"Select a saved {provider} credential.")
        try:
            return cipher().decrypt(item.encrypted_data.encode()).decode()
        except InvalidToken:
            raise Failure("Check the configured encryption key.") from None

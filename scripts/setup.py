"""Create local secrets once. Never overwrite user configuration."""

from pathlib import Path
import base64
import secrets

template = Path(".env.example").read_text()
with Path(".env").open("x") as file:
    file.write(
        template.replace(
            "POSTGRES_PASSWORD=", "POSTGRES_PASSWORD=" + secrets.token_hex(24)
        ).replace(
            "FERNET_KEY=",
            "FERNET_KEY=" + base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
        )
    )

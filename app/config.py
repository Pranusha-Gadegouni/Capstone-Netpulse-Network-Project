import os
import secrets
from pathlib import Path

from dotenv import dotenv_values, load_dotenv
from filelock import FileLock

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)


def _signing_secret() -> str:
    configured = os.environ.get("JWT_SECRET_KEY")
    if configured:
        return configured
    with FileLock(str(ENV_PATH) + ".lock"):
        descriptor = os.open(ENV_PATH, os.O_RDWR | os.O_CREAT, 0o600)
        with os.fdopen(descriptor, "r+", encoding="utf-8") as env_file:
            existing = dotenv_values(stream=env_file).get("JWT_SECRET_KEY")
            if existing:
                return existing
            secret = secrets.token_urlsafe(48)
            env_file.seek(0, os.SEEK_END)
            if env_file.tell():
                env_file.write("\n")
            env_file.write(f"JWT_SECRET_KEY={secret}\n")
            return secret


JWT_SECRET_KEY = _signing_secret()
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
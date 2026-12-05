"""Environment-driven application configuration (never hardcode production secrets)."""

from __future__ import annotations

from dataclasses import dataclass
import logging
import os
from pathlib import Path
import socket
from dotenv import load_dotenv
from sqlalchemy.engine import make_url


load_dotenv()

DEFAULT_SQLITE_URL = "sqlite:///artifacts/retainai_local.db"
logger = logging.getLogger("retainai.config")


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    env: str
    database_url: str
    model_artifact_path: Path
    api_key_hash_secret: str
    admin_key: str
    rate_limit_per_minute: int
    log_level: str


def _is_tcp_reachable(host: str, port: int, timeout: float = 0.5) -> bool:
    """Return True if a TCP service accepts connections at host:port."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def resolve_database_url(raw_url: str, env: str) -> str:
    """Use configured DB URL; in non-prod dev, fall back to SQLite if Postgres is down."""
    if env == "production" or not raw_url.startswith("postgresql"):
        return raw_url

    parsed = make_url(raw_url)
    host = parsed.host or "localhost"
    port = int(parsed.port or 5432)
    if _is_tcp_reachable(host, port):
        return raw_url

    logger.warning(
        "PostgreSQL at %s:%d is unreachable in %s mode; falling back to %s",
        host,
        port,
        env,
        DEFAULT_SQLITE_URL,
    )
    return DEFAULT_SQLITE_URL


def get_settings() -> Settings:
    """Build validated runtime settings from environment variables."""
    env = os.getenv("RETAINAI_ENV", "development").lower()
    raw_database_url = os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL)
    database_url = resolve_database_url(raw_database_url, env)
    model_path = Path(os.getenv("MODEL_ARTIFACT_PATH", "artifacts/retainai_model_v1.joblib"))
    hash_secret = os.getenv("API_KEY_HASH_SECRET", "")
    admin_key = os.getenv("RETAINAI_ADMIN_KEY", "")
    rate_limit = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()

    if env == "production":
        if not hash_secret or not admin_key:
            raise RuntimeError(
                "RETAINAI_ENV=production requires API_KEY_HASH_SECRET and RETAINAI_ADMIN_KEY."
            )
    else:
        hash_secret = hash_secret or "dev-only-hmac-secret-do-not-use-in-prod"
        admin_key = admin_key or "dev-only-admin-key-do-not-use-in-prod"

    return Settings(
        env=env,
        database_url=database_url,
        model_artifact_path=model_path,
        api_key_hash_secret=hash_secret,
        admin_key=admin_key,
        rate_limit_per_minute=rate_limit,
        log_level=log_level,
    )

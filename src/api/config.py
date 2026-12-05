"""Environment-driven application configuration (never hardcode production secrets)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


load_dotenv()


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


def get_settings() -> Settings:
    """Build validated runtime settings from environment variables."""
    env = os.getenv("RETAINAI_ENV", "development").lower()
    database_url = os.getenv("DATABASE_URL", "sqlite:///artifacts/retainai_local.db")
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

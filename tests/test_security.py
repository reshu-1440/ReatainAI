"""Security tests: auth, key revocation, privilege separation, rate limits,
log hygiene, injection safety, and zero browser secrets (RET-042)."""

from __future__ import annotations

import logging
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from src.api.config import Settings, get_settings
from src.api.main import create_app
from src.api.models import APIKey


def test_missing_invalid_and_revoked_api_keys_rejected(issued_client_key, sample_customer_payload):
    client, _, raw_key, key_id = issued_client_key

    # Missing key
    assert client.post("/api/v1/predictions", json=sample_customer_payload).status_code == 401

    # Invalid key
    assert (
        client.post(
            "/api/v1/predictions",
            headers={"X-API-Key": "ret_invalid_key_123"},
            json=sample_customer_payload,
        ).status_code
        == 401
    )

    # Revoke key and verify immediate rejection
    rev = client.delete(
        f"/api/v1/admin/api-keys/{key_id}",
        headers={"X-Admin-Key": "pytest-admin-secret-key"},
    )
    assert rev.status_code == 200
    assert rev.json()["is_active"] is False

    assert (
        client.post(
            "/api/v1/predictions",
            headers={"X-API-Key": raw_key},
            json=sample_customer_payload,
        ).status_code
        == 401
    )


def test_admin_endpoints_reject_client_keys(issued_client_key):
    client, _, raw_key, _ = issued_client_key
    assert client.get("/api/v1/admin/usage").status_code == 401
    assert (
        client.get("/api/v1/admin/usage", headers={"X-Admin-Key": raw_key}).status_code == 401
    )
    assert (
        client.post(
            "/api/v1/admin/api-keys",
            headers={"X-Admin-Key": raw_key},
            json={"client_name": "Evil", "key_label": "evil"},
        ).status_code
        == 401
    )


def test_raw_key_not_in_db_and_not_in_logs(api_client, sample_customer_payload, caplog):
    client, app = api_client
    caplog.set_level(logging.INFO, logger="retainai.api")

    r_create = client.post(
        "/api/v1/admin/api-keys",
        headers={"X-Admin-Key": "pytest-admin-secret-key"},
        json={"client_name": "AuditTelco", "key_label": "audit"},
    )
    raw_key = r_create.json()["raw_api_key"]
    key_id = r_create.json()["key_id"]

    # DB stores 64-char HMAC hash, never raw key
    with app.state.session_factory() as db:
        row = db.query(APIKey).filter(APIKey.id == key_id).first()
        assert row is not None
        assert row.key_hash != raw_key
        assert len(row.key_hash) == 64

    client.post(
        "/api/v1/predictions",
        headers={"X-API-Key": raw_key},
        json=sample_customer_payload,
    )

    log_text = caplog.text
    assert raw_key not in log_text
    assert "pytest-admin-secret-key" not in log_text
    assert "Electronic check" not in log_text


def test_rate_limiting_enforced(tmp_path: Path, sample_customer_payload):
    settings = Settings(
        env="development",
        database_url=f"sqlite:///{(tmp_path / 'rate.db').as_posix()}",
        model_artifact_path=Path("artifacts/retainai_model_v1.joblib"),
        api_key_hash_secret="hmac-secret",
        admin_key="admin-secret",
        rate_limit_per_minute=3,
        log_level="INFO",
    )
    app = create_app(custom_settings=settings, auto_create_tables=True)
    with TestClient(app) as client:
        raw_key = client.post(
            "/api/v1/admin/api-keys",
            headers={"X-Admin-Key": "admin-secret"},
            json={"client_name": "RateClient", "key_label": "rl"},
        ).json()["raw_api_key"]

        for _ in range(3):
            assert (
                client.post(
                    "/api/v1/predictions",
                    headers={"X-API-Key": raw_key},
                    json=sample_customer_payload,
                ).status_code
                == 200
            )
        r_429 = client.post(
            "/api/v1/predictions",
            headers={"X-API-Key": raw_key},
            json=sample_customer_payload,
        )
        assert r_429.status_code == 429


def test_sql_injection_payload_rejected_safely(issued_client_key, sample_customer_payload):
    client, _, raw_key, _ = issued_client_key
    sqli_payload = dict(sample_customer_payload, Contract="Month-to-month'; DROP TABLE clients;--")
    assert (
        client.post(
            "/api/v1/predictions",
            headers={"X-API-Key": raw_key},
            json=sqli_payload,
        ).status_code
        == 422
    )
    assert (
        client.get(
            "/api/v1/predictions/' OR '1'='1",
            headers={"X-API-Key": raw_key},
        ).status_code
        == 404
    )


def test_production_env_requires_real_secrets(monkeypatch):
    monkeypatch.setenv("RETAINAI_ENV", "production")
    monkeypatch.delenv("API_KEY_HASH_SECRET", raising=False)
    monkeypatch.delenv("RETAINAI_ADMIN_KEY", raising=False)
    with pytest.raises(RuntimeError, match="RETAINAI_ENV=production"):
        get_settings()


def test_frontend_source_has_no_embedded_api_keys():
    src_files = list(Path("frontend/src").rglob("*.ts*"))
    assert len(src_files) > 0
    for p in src_files:
        text = p.read_text(encoding="utf-8")
        assert "X-API-Key" not in text
        assert "X-Admin-Key" not in text
        assert "RETAINAI_ADMIN_KEY" not in text

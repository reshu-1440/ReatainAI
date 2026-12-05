"""Shared pytest fixtures for RetainAI test suite (isolated temp DB per test module)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Any
import pytest
from fastapi.testclient import TestClient

from src.api.config import Settings
from src.api.main import create_app


@pytest.fixture()
def sample_customer_payload() -> Dict[str, Any]:
    """Valid 19-feature customer payload matching RetainAI API schema."""
    return {
        "gender": "Male",
        "SeniorCitizen": 1,
        "Partner": "No",
        "Dependents": "No",
        "tenure": 2,
        "PhoneService": "Yes",
        "MultipleLines": "Yes",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "No",
        "OnlineBackup": "No",
        "DeviceProtection": "No",
        "TechSupport": "No",
        "StreamingTV": "Yes",
        "StreamingMovies": "Yes",
        "Contract": "Month-to-month",
        "PaperlessBilling": "Yes",
        "PaymentMethod": "Electronic check",
        "MonthlyCharges": 99.65,
        "TotalCharges": 199.3,
    }


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Isolated SQLite settings pointing to the real packaged v1 model."""
    db_path = tmp_path / "test_retainai.db"
    return Settings(
        env="development",
        database_url=f"sqlite:///{db_path.as_posix()}",
        model_artifact_path=Path("artifacts/retainai_model_v1.joblib"),
        api_key_hash_secret="pytest-hmac-secret-key",
        admin_key="pytest-admin-secret-key",
        rate_limit_per_minute=100,
        log_level="INFO",
    )


@pytest.fixture()
def api_client(test_settings: Settings):
    """FastAPI TestClient with lifespan initialized."""
    app = create_app(custom_settings=test_settings, auto_create_tables=True)
    with TestClient(app) as client:
        yield client, app


@pytest.fixture()
def issued_client_key(api_client) -> tuple[TestClient, Any, str, int]:
    """Provision a test client and return (client, app, raw_api_key, key_id)."""
    client, app = api_client
    resp = client.post(
        "/api/v1/admin/api-keys",
        headers={"X-Admin-Key": "pytest-admin-secret-key"},
        json={
            "client_name": "TestTelco",
            "contact_email": "qa@testtelco.example",
            "key_label": "qa-key",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    return client, app, data["raw_api_key"], data["key_id"]

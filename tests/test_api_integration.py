"""API, database, and BFF integration tests (RET-040)."""

from __future__ import annotations

from pathlib import Path
import httpx
from fastapi.testclient import TestClient

from src.api.config import Settings
from src.api.main import create_app
from src.bff.main import create_bff_app


def test_health_endpoint_ok_and_degraded_when_model_missing(api_client, tmp_path: Path):
    client, _ = api_client
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "healthy"
    assert body["model_loaded"] is True
    assert body["model_version"] == "1.0.0"

    broken_settings = Settings(
        env="development",
        database_url=f"sqlite:///{(tmp_path / 'broken.db').as_posix()}",
        model_artifact_path=tmp_path / "missing_model.joblib",
        api_key_hash_secret="s",
        admin_key="a",
        rate_limit_per_minute=60,
        log_level="INFO",
    )
    broken_app = create_app(custom_settings=broken_settings, auto_create_tables=True)
    with TestClient(broken_app) as broken_client:
        r_bad = broken_client.get("/api/v1/health")
        assert r_bad.status_code == 503
        r_pred = broken_client.post("/api/v1/predictions", json={})
        assert r_pred.status_code in (401, 503)


def test_prediction_lifecycle_and_client_isolation(issued_client_key, sample_customer_payload):
    client, _, raw_key, _ = issued_client_key

    # Valid prediction
    r = client.post(
        "/api/v1/predictions",
        headers={"X-API-Key": raw_key},
        json=sample_customer_payload,
    )
    assert r.status_code == 200
    pred = r.json()
    assert pred["status"] == "success"
    assert pred["model_version"] == "1.0.0"
    assert pred["prediction"]["churn"] in {"Yes", "No"}
    req_id = pred["request_id"]

    # Retrieve single & list history
    r_one = client.get(f"/api/v1/predictions/{req_id}", headers={"X-API-Key": raw_key})
    assert r_one.status_code == 200
    assert r_one.json()["request_id"] == req_id

    r_list = client.get("/api/v1/predictions", headers={"X-API-Key": raw_key})
    assert r_list.status_code == 200
    assert r_list.json()["total"] == 1

    # Second client cannot read first client's prediction record
    r_key2 = client.post(
        "/api/v1/admin/api-keys",
        headers={"X-Admin-Key": "pytest-admin-secret-key"},
        json={"client_name": "OtherTelco", "key_label": "other-key"},
    )
    other_key = r_key2.json()["raw_api_key"]
    r_isolated = client.get(f"/api/v1/predictions/{req_id}", headers={"X-API-Key": other_key})
    assert r_isolated.status_code == 404


def test_invalid_and_missing_fields_return_422(issued_client_key, sample_customer_payload):
    client, _, raw_key, _ = issued_client_key

    # Missing required field
    missing = dict(sample_customer_payload)
    missing.pop("Contract")
    assert (
        client.post("/api/v1/predictions", headers={"X-API-Key": raw_key}, json=missing).status_code
        == 422
    )

    # Unexpected category
    bad_cat = dict(sample_customer_payload, Contract="Ten year")
    assert (
        client.post("/api/v1/predictions", headers={"X-API-Key": raw_key}, json=bad_cat).status_code
        == 422
    )

    # Negative tenure
    bad_num = dict(sample_customer_payload, tenure=-1)
    assert (
        client.post("/api/v1/predictions", headers={"X-API-Key": raw_key}, json=bad_num).status_code
        == 422
    )


def test_bff_integration_with_backend_api(issued_client_key, sample_customer_payload, monkeypatch):
    _, api_app, raw_key, _ = issued_client_key
    real_async_client = httpx.AsyncClient

    def inprocess_async_client(*args, **kwargs):
        kwargs["transport"] = httpx.ASGITransport(app=api_app)
        kwargs["base_url"] = "http://testserver"
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", inprocess_async_client)

    bff_app = create_bff_app(
        api_base_url="http://testserver",
        client_api_key=raw_key,
        env="development",
    )
    with TestClient(bff_app) as bff_client:
        r_health = bff_client.get("/bff/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "healthy"

        r_pred = bff_client.post("/bff/predictions", json=sample_customer_payload)
        assert r_pred.status_code == 200
        assert r_pred.json()["prediction"]["churn"] == "Yes"

        r_hist = bff_client.get("/bff/predictions")
        assert r_hist.status_code == 200
        assert r_hist.json()["total"] == 1

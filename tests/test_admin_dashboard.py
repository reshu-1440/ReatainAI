"""Tests for Admin MLOps Console: model hot-swapping, outcome feedback, live accuracy, and BFF admin proxy."""

from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from src.bff.main import create_bff_app


ADMIN_HEADERS = {"X-Admin-Key": "pytest-admin-secret-key"}


def test_admin_model_registry_and_hot_swap(issued_client_key, sample_customer_payload):
    client, _, raw_key, _ = issued_client_key

    # 1. Registry lists all 3 packaged models with 1.0.0 active
    r_models = client.get("/api/v1/admin/models", headers=ADMIN_HEADERS)
    assert r_models.status_code == 200
    versions = {m["version"]: m for m in r_models.json()}
    assert {"1.0.0", "1.0.0-logreg", "1.0.0-rf"}.issubset(versions.keys())
    assert versions["1.0.0"]["is_active"] is True

    # 2. Hot-swap to Logistic Regression with custom threshold 0.25
    r_act = client.post(
        "/api/v1/admin/models/activate",
        headers=ADMIN_HEADERS,
        json={"version": "1.0.0-logreg", "threshold": 0.25},
    )
    assert r_act.status_code == 200
    assert r_act.json()["is_active"] is True
    assert r_act.json()["threshold"] == 0.25

    # 3. Health and subsequent predictions reflect new model & threshold
    r_health = client.get("/api/v1/health")
    assert r_health.json()["model_version"] == "1.0.0-logreg"
    assert r_health.json()["active_threshold"] == 0.25

    r_pred = client.post(
        "/api/v1/predictions",
        headers={"X-API-Key": raw_key},
        json=sample_customer_payload,
    )
    assert r_pred.status_code == 200
    assert r_pred.json()["model_version"] == "1.0.0-logreg"
    assert r_pred.json()["prediction"]["threshold_used"] == 0.25


def test_admin_outcome_labeling_and_live_performance(issued_client_key, sample_customer_payload):
    client, _, raw_key, _ = issued_client_key

    # Generate 2 predictions (both high-risk -> predicted Yes)
    r1 = client.post("/api/v1/predictions", headers={"X-API-Key": raw_key}, json=sample_customer_payload)
    r2 = client.post("/api/v1/predictions", headers={"X-API-Key": raw_key}, json=sample_customer_payload)
    id1 = r1.json()["request_id"]
    id2 = r2.json()["request_id"]

    # Record 1 TP (actual Yes) and 1 FP (actual No) -> Accuracy = 0.5, Recall = 1.0, Precision = 0.5
    o1 = client.patch(
        f"/api/v1/admin/predictions/{id1}/outcome",
        headers=ADMIN_HEADERS,
        json={"actual_churn": "Yes"},
    )
    assert o1.status_code == 200
    assert o1.json()["actual_churn"] == "Yes"

    o2 = client.patch(
        f"/api/v1/admin/predictions/{id2}/outcome",
        headers=ADMIN_HEADERS,
        json={"actual_churn": "No"},
    )
    assert o2.status_code == 200

    perf = client.get("/api/v1/admin/performance", headers=ADMIN_HEADERS)
    assert perf.status_code == 200
    body = perf.json()
    assert body["labeled_count"] == 2
    assert body["unlabeled_count"] == 0
    assert body["accuracy"] == 0.5
    assert body["recall"] == 1.0
    assert body["precision"] == 0.5
    assert body["confusion_matrix"] == {"tp": 1, "fp": 1, "tn": 0, "fn": 0}
    assert len(body["per_model_breakdown"]) == 1


def test_admin_api_keys_list_and_bff_bearer_proxy(issued_client_key, monkeypatch):
    _, api_app, raw_key, _ = issued_client_key

    # Admin key listing hides raw key & hash
    r_keys = api_app_keys = TestClient(api_app).get("/api/v1/admin/api-keys", headers=ADMIN_HEADERS)
    assert r_keys.status_code == 200
    serialized = r_keys.text
    assert raw_key not in serialized
    assert "key_hash" not in serialized

    # BFF /bff/admin/* forwards Bearer token as X-Admin-Key
    real_async_client = httpx.AsyncClient

    def inprocess_async_client(*args, **kwargs):
        kwargs["transport"] = httpx.ASGITransport(app=api_app)
        kwargs["base_url"] = "http://testserver"
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", inprocess_async_client)
    bff_app = create_bff_app(api_base_url="http://testserver", client_api_key=raw_key, env="development")
    with TestClient(bff_app) as bff_client:
        r_unauth = bff_client.get("/bff/admin/models")
        assert r_unauth.status_code == 401

        r_ok = bff_client.get(
            "/bff/admin/models",
            headers={"Authorization": "Bearer pytest-admin-secret-key"},
        )
        assert r_ok.status_code == 200
        assert len(r_ok.json()) >= 3

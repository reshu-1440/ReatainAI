"""Tests for combined single-service cloud ASGI entrypoint (src/cloud_app.py)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.cloud_app import create_cloud_app


def test_cloud_app_serves_api_bff_and_admin_together(test_settings, sample_customer_payload):
    app = create_cloud_app(custom_settings=test_settings)
    with TestClient(app) as client:
        r_api_health = client.get("/api/v1/health")
        assert r_api_health.status_code == 200
        assert r_api_health.json()["status"] == "healthy"

        r_bff_health = client.get("/bff/health")
        assert r_bff_health.status_code == 200
        assert r_bff_health.json()["status"] == "healthy"

        r_pred = client.post("/bff/predictions", json=sample_customer_payload)
        assert r_pred.status_code == 200
        assert r_pred.json()["prediction"]["churn"] == "Yes"

        r_hist = client.get("/bff/predictions")
        assert r_hist.status_code == 200
        assert r_hist.json()["total"] == 1

        r_admin = client.get(
            "/bff/admin/models",
            headers={"Authorization": f"Bearer {test_settings.admin_key}"},
        )
        assert r_admin.status_code == 200
        assert len(r_admin.json()) >= 3

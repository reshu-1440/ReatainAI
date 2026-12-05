"""Monitoring & data/prediction drift tests (RET-048 / RET-049)."""

from __future__ import annotations

import pandas as pd

from src.monitoring.drift import evaluate_drift


def test_prometheus_metrics_and_admin_drift_report(issued_client_key, sample_customer_payload):
    client, _, raw_key, _ = issued_client_key
    r = client.post(
        "/api/v1/predictions",
        headers={"X-API-Key": raw_key},
        json=sample_customer_payload,
    )
    assert r.status_code == 200

    m = client.get("/api/v1/metrics")
    assert m.status_code == 200
    assert "retainai_predictions_total 1" in m.text
    assert "retainai_model_loaded 1" in m.text

    # Admin drift endpoint requires admin key
    assert client.get("/api/v1/admin/drift-report").status_code == 401
    d = client.get(
        "/api/v1/admin/drift-report",
        headers={"X-Admin-Key": "pytest-admin-secret-key"},
    )
    assert d.status_code == 200
    assert d.json()["status"] == "insufficient_data"
    assert d.json()["live_sample_size"] == 1


def test_drift_detection_flags_shifted_distribution():
    shifted_rows = [
        {
            "Contract": "Two year",
            "InternetService": "No",
            "PaymentMethod": "Bank transfer (automatic)",
            "tenure": 70,
            "MonthlyCharges": 20.0,
            "TotalCharges": 1400.0,
        }
        for _ in range(40)
    ]
    report = evaluate_drift(
        live_summaries=shifted_rows,
        live_probabilities=[0.03] * 40,
        live_labels=["No"] * 40,
    )
    assert report["status"] == "drift_alert"
    assert report["retrain_recommended"] is True
    assert report["numeric_drift"]["tenure"]["status"] == "alert"
    assert report["prediction_drift"]["status"] == "alert"


def test_drift_detection_healthy_on_validation_distribution():
    val_df = pd.read_csv("data/processed/val.csv").iloc[:120]
    summaries = []
    for _, row in val_df.iterrows():
        summaries.append(
            {
                "Contract": row["Contract"],
                "InternetService": row["InternetService"],
                "PaymentMethod": row["PaymentMethod"],
                "tenure": int(row["tenure"]),
                "MonthlyCharges": float(row["MonthlyCharges"]),
                "TotalCharges": 0.0 if int(row["tenure"]) == 0 else float(row["TotalCharges"]),
            }
        )
    report = evaluate_drift(
        live_summaries=summaries,
        live_probabilities=[0.26] * len(summaries),
        live_labels=["Yes" if i < 70 else "No" for i in range(len(summaries))],
    )
    assert report["status"] == "healthy"
    assert report["retrain_recommended"] is False

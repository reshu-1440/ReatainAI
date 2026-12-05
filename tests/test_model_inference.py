"""Model inference & edge-case consistency tests (RET-041)."""

from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
import pytest

from src.api.serving import ModelServingService
from src.preprocessing import RAW_FEATURE_COLUMNS


def test_model_inference_on_unseen_test_records():
    bundle = joblib.load("artifacts/retainai_model_v1.joblib")
    test_df = pd.read_csv("data/processed/test.csv")[RAW_FEATURE_COLUMNS].iloc[:25]
    probs = bundle["model"].predict_proba(test_df)[:, 1]
    assert probs.shape == (25,)
    assert np.all((probs >= 0.0) & (probs <= 1.0))


def test_model_handles_unseen_category_and_numeric_boundaries():
    bundle = joblib.load("artifacts/retainai_model_v1.joblib")
    base = pd.read_csv("data/processed/test.csv")[RAW_FEATURE_COLUMNS].iloc[[0]].copy()

    # Unseen category + tenure=0 + blank TotalCharges
    edge = base.copy()
    edge["Contract"] = "Five year"
    edge["tenure"] = 0
    edge["TotalCharges"] = " "
    prob_edge = float(bundle["model"].predict_proba(edge)[0, 1])
    assert 0.0 <= prob_edge <= 1.0

    # Max tenure boundary
    high_tenure = base.copy()
    high_tenure["tenure"] = 72
    high_tenure["MonthlyCharges"] = 118.75
    high_tenure["TotalCharges"] = 8550.0
    prob_high = float(bundle["model"].predict_proba(high_tenure)[0, 1])
    assert 0.0 <= prob_high <= 1.0


def test_model_rejects_malformed_missing_feature_column():
    bundle = joblib.load("artifacts/retainai_model_v1.joblib")
    bad_df = pd.DataFrame([{"tenure": 12, "MonthlyCharges": 50.0}])
    with pytest.raises(ValueError, match="Missing required input columns"):
        bundle["model"].predict_proba(bad_df)


def test_training_and_serving_inference_parity():
    bundle = joblib.load("artifacts/retainai_model_v1.joblib")
    svc = ModelServingService("artifacts/retainai_model_v1.joblib")
    svc.load()

    test_rows = pd.read_csv("data/processed/test.csv")[RAW_FEATURE_COLUMNS].iloc[:5]
    offline_probs = bundle["model"].predict_proba(test_rows)[:, 1]

    for idx, row in test_rows.iterrows():
        served = svc.predict_one(row.to_dict())
        assert served["churn_probability"] == round(float(offline_probs[idx]), 4)
        expected_label = "Yes" if float(offline_probs[idx]) >= bundle["threshold"] else "No"
        assert served["churn"] == expected_label

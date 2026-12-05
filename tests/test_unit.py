"""Unit tests for preprocessing, schemas, model serving, and security helpers (RET-039)."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from src.api.config import DEFAULT_SQLITE_URL, resolve_database_url
from src.api.schemas import CustomerPredictionRequest
from src.api.security import (
    SlidingWindowRateLimiter,
    generate_raw_api_key,
    hash_api_key,
    verify_constant_time,
)
from src.api.serving import ModelLoadError, ModelServingService
from src.preprocessing import (
    RAW_FEATURE_COLUMNS,
    RetainAIFeatureBuilder,
    build_preprocessing_pipeline,
    clean_customer_features,
)


def test_clean_customer_features_handles_zero_tenure_blank_total_charges(sample_customer_payload):
    row = dict(sample_customer_payload, tenure=0, TotalCharges=" ", SeniorCitizen=1)
    cleaned = clean_customer_features(pd.DataFrame([row]))
    assert cleaned.loc[0, "TotalCharges"] == 0.0
    assert cleaned.loc[0, "SeniorCitizen"] == "1"


def test_clean_customer_features_rejects_missing_column(sample_customer_payload):
    bad = dict(sample_customer_payload)
    bad.pop("Contract")
    with pytest.raises(ValueError, match="Missing required input columns"):
        clean_customer_features(pd.DataFrame([bad]))


def test_feature_builder_computes_row_level_features(sample_customer_payload):
    df = pd.DataFrame([sample_customer_payload])
    built = RetainAIFeatureBuilder().transform(df)
    assert np.isclose(built.loc[0, "avg_monthly_spend"], 199.3 / 2.0)
    assert np.isclose(built.loc[0, "charge_diff"], 99.65 - (199.3 / 2.0))
    assert built.loc[0, "num_addon_services"] == 2.0  # StreamingTV + StreamingMovies


def test_preprocessing_pipeline_output_shape_and_zero_nans():
    train_df = pd.read_csv("data/processed/train.csv")[RAW_FEATURE_COLUMNS]
    pipe = build_preprocessing_pipeline()
    X_t = pipe.fit_transform(train_df.iloc[:100])
    assert X_t.shape[0] == 100
    assert X_t.shape[1] == 49
    assert int(np.isnan(X_t).sum()) == 0


def test_pydantic_validation_rules(sample_customer_payload):
    # Blank TotalCharges allowed when tenure == 0
    valid_zero = CustomerPredictionRequest(**dict(sample_customer_payload, tenure=0, TotalCharges=""))
    assert valid_zero.TotalCharges == 0.0

    # Blank TotalCharges rejected when tenure > 0
    with pytest.raises(ValidationError):
        CustomerPredictionRequest(**dict(sample_customer_payload, tenure=5, TotalCharges=" "))

    # Extra unknown field rejected
    with pytest.raises(ValidationError):
        CustomerPredictionRequest(**dict(sample_customer_payload, customerID="1234-XYZ"))

    # Negative monthly charges rejected
    with pytest.raises(ValidationError):
        CustomerPredictionRequest(**dict(sample_customer_payload, MonthlyCharges=-10.0))


def test_model_serving_service_load_and_missing_artifact(tmp_path: Path, sample_customer_payload):
    missing_svc = ModelServingService(tmp_path / "does_not_exist.joblib")
    with pytest.raises(ModelLoadError):
        missing_svc.load()

    svc = ModelServingService(Path("artifacts/retainai_model_v1.joblib"))
    svc.load()
    assert svc.is_loaded is True
    assert svc.model_version == "1.0.0"
    res = svc.predict_one(sample_customer_payload)
    assert res["churn"] in {"Yes", "No"}
    assert 0.0 <= res["churn_probability"] <= 1.0


def test_security_hashing_and_rate_limiter():
    raw = generate_raw_api_key()
    assert raw.startswith("ret_")
    h1 = hash_api_key(raw, "secret-1")
    h2 = hash_api_key(raw, "secret-1")
    assert len(h1) == 64
    assert verify_constant_time(h1, h2) is True
    assert hash_api_key(raw, "secret-2") != h1

    limiter = SlidingWindowRateLimiter(max_requests_per_minute=2)
    limiter.check_and_record(key_id=1)
    limiter.check_and_record(key_id=1)
    with pytest.raises(HTTPException) as exc:
        limiter.check_and_record(key_id=1)
    assert exc.value.status_code == 429


def test_resolve_database_url_dev_fallback_and_prod_strict():
    unreachable_pg = "postgresql+psycopg2://retainai:pass@127.0.0.1:59999/retainai"
    assert resolve_database_url(unreachable_pg, "development") == DEFAULT_SQLITE_URL
    assert resolve_database_url(unreachable_pg, "production") == unreachable_pg

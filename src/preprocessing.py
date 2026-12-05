"""Reusable data cleaning, feature engineering, and preprocessing pipeline (Sprint 2).

Covers:
- RET-012: Data cleaning (TotalCharges numeric coercion & tenure==0 rule)
- RET-013: Domain feature engineering (zero leakage, row-wise only)
- RET-014: Categorical One-Hot Encoding (handle_unknown='ignore') + numeric scaling
- RET-016: Reusable scikit-learn Pipeline / ColumnTransformer
"""

from __future__ import annotations

from typing import List
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


RANDOM_STATE = 42

RAW_FEATURE_COLUMNS: List[str] = [
    "gender",
    "SeniorCitizen",
    "Partner",
    "Dependents",
    "tenure",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
    "MonthlyCharges",
    "TotalCharges",
]

ADDON_COLUMNS: List[str] = [
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]

NUMERIC_FEATURES: List[str] = [
    "tenure",
    "MonthlyCharges",
    "TotalCharges",
    "avg_monthly_spend",
    "charge_diff",
    "num_addon_services",
]

CATEGORICAL_FEATURES: List[str] = [
    "gender",
    "SeniorCitizen",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
]


def clean_customer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Clean raw customer feature columns without modifying caller's DataFrame.

    - Selects the 19 approved prediction-time input columns.
    - Coerces TotalCharges strings/blanks to float64.
    - Applies the RET-007 domain rule: TotalCharges = 0.0 when tenure == 0 and TotalCharges is NaN.
    - Ensures SeniorCitizen is cast cleanly as string category ('0' / '1') for uniform encoding.
    """
    missing_cols = [c for c in RAW_FEATURE_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required input columns: {missing_cols}")

    cleaned = df[RAW_FEATURE_COLUMNS].copy()
    cleaned["tenure"] = pd.to_numeric(cleaned["tenure"], errors="coerce")
    cleaned["MonthlyCharges"] = pd.to_numeric(cleaned["MonthlyCharges"], errors="coerce")
    cleaned["TotalCharges"] = pd.to_numeric(cleaned["TotalCharges"], errors="coerce")

    # Domain rule verified in RET-007: new customers (tenure == 0) have 0 billed charges so far
    zero_tenure_mask = (cleaned["tenure"] == 0) & (cleaned["TotalCharges"].isna())
    cleaned.loc[zero_tenure_mask, "TotalCharges"] = 0.0

    # Treat SeniorCitizen consistently as a categorical indicator
    cleaned["SeniorCitizen"] = cleaned["SeniorCitizen"].astype(str)
    return cleaned


class RetainAIFeatureBuilder(BaseEstimator, TransformerMixin):
    """Scikit-learn transformer applying deterministic cleaning and row-level features."""

    def fit(self, X: pd.DataFrame, y: pd.Series | None = None) -> "RetainAIFeatureBuilder":
        # Stateless row-wise transformations only — nothing fitted from dataset statistics
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = clean_customer_features(X)

        # RET-013 Feature 1: Historical average monthly spend (safe divide when tenure == 0)
        df["avg_monthly_spend"] = np.where(
            df["tenure"] > 0,
            df["TotalCharges"] / df["tenure"],
            df["MonthlyCharges"],
        )

        # RET-013 Feature 2: Current monthly bill minus historical average (detects recent price jumps)
        df["charge_diff"] = df["MonthlyCharges"] - df["avg_monthly_spend"]

        # RET-013 Feature 3: Count of active internet add-on services ('Yes')
        df["num_addon_services"] = (df[ADDON_COLUMNS] == "Yes").sum(axis=1).astype(float)
        return df


def build_preprocessing_pipeline() -> Pipeline:
    """Create the complete leakage-free preprocessing Pipeline (RET-014 / RET-016)."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "encoder",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            ),
        ]
    )

    column_transformer = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )

    return Pipeline(
        steps=[
            ("feature_builder", RetainAIFeatureBuilder()),
            ("column_transformer", column_transformer),
        ]
    )

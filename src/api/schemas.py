"""Strict Pydantic v2 schemas for RetainAI API requests and responses (RET-029 / RET-031)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Union
from pydantic import BaseModel, ConfigDict, Field, model_validator


class CustomerPredictionRequest(BaseModel):
    """19 approved prediction-time customer features (excludes customerID and Churn)."""

    model_config = ConfigDict(extra="forbid")

    gender: Literal["Female", "Male"]
    SeniorCitizen: Literal[0, 1]
    Partner: Literal["Yes", "No"]
    Dependents: Literal["Yes", "No"]
    tenure: int = Field(ge=0, le=120)
    PhoneService: Literal["Yes", "No"]
    MultipleLines: Literal["No", "Yes", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: Literal["No", "Yes", "No internet service"]
    OnlineBackup: Literal["No", "Yes", "No internet service"]
    DeviceProtection: Literal["No", "Yes", "No internet service"]
    TechSupport: Literal["No", "Yes", "No internet service"]
    StreamingTV: Literal["No", "Yes", "No internet service"]
    StreamingMovies: Literal["No", "Yes", "No internet service"]
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: Literal["Yes", "No"]
    PaymentMethod: Literal[
        "Bank transfer (automatic)",
        "Credit card (automatic)",
        "Electronic check",
        "Mailed check",
    ]
    MonthlyCharges: float = Field(gt=0.0, le=10000.0)
    TotalCharges: Union[float, str, None] = Field(default=None)

    @model_validator(mode="after")
    def validate_total_charges(self) -> "CustomerPredictionRequest":
        """Validate TotalCharges: allow blank/None only at tenure == 0, else >= 0 float."""
        val = self.TotalCharges
        if val is None or (isinstance(val, str) and val.strip() == ""):
            if self.tenure == 0:
                self.TotalCharges = 0.0
                return self
            raise ValueError("TotalCharges cannot be blank when tenure > 0.")

        try:
            numeric = float(val)
        except (TypeError, ValueError) as exc:
            raise ValueError("TotalCharges must be a valid non-negative number.") from exc

        if numeric < 0.0:
            raise ValueError("TotalCharges must be >= 0.")
        self.TotalCharges = numeric
        return self


class PredictionPayload(BaseModel):
    """Core churn classification result."""

    churn: Literal["Yes", "No"]
    churn_probability: float = Field(ge=0.0, le=1.0)


class PredictionResponse(BaseModel):
    """Standard prediction response contract (churn_prediction.pdf page 54)."""

    request_id: str
    prediction: PredictionPayload
    model_version: str
    status: Literal["success"] = "success"


class PredictionHistoryItem(BaseModel):
    """Stored prediction summary returned by history endpoints."""

    request_id: str
    churn: Literal["Yes", "No"]
    churn_probability: float
    threshold_used: float
    model_version: str
    latency_ms: float
    feature_summary: dict
    created_at: datetime


class PredictionHistoryListResponse(BaseModel):
    """Paginated prediction history response."""

    total: int
    items: list[PredictionHistoryItem]


class HealthResponse(BaseModel):
    """Service liveness & model readiness response."""

    status: Literal["healthy", "degraded"]
    model_loaded: bool
    model_version: str | None
    database_connected: bool


class CreateAPIKeyRequest(BaseModel):
    """Admin request to create a client + API key."""

    client_name: str = Field(min_length=2, max_length=120)
    contact_email: str | None = Field(default=None, max_length=255)
    key_label: str = Field(min_length=2, max_length=120)


class CreateAPIKeyResponse(BaseModel):
    """Returned ONCE when issuing a new API key; raw_api_key is never retrievable later."""

    key_id: int
    client_id: int
    client_name: str
    key_prefix: str
    raw_api_key: str
    label: str
    created_at: datetime


class RevokeAPIKeyResponse(BaseModel):
    """Confirmation returned after revoking an API key."""

    key_id: int
    is_active: bool
    revoked_at: datetime


class ClientUsageSummary(BaseModel):
    """Per-client API usage metrics for admin monitoring."""

    client_id: int
    client_name: str
    total_requests: int
    total_predictions: int
    error_requests: int
    avg_latency_ms: float


class UsageReportResponse(BaseModel):
    """Global API usage response for administrators."""

    clients: list[ClientUsageSummary]

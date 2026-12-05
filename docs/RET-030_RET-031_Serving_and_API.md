# RetainAI — Model Serving & Prediction API Report (`RET-030` / `RET-031`)

**Document IDs:** `RET-030`, `RET-031` | **Sprint:** 5 | **Implementation:** `src/api/serving.py`, `src/api/schemas.py`, `src/api/main.py` | **Status:** Completed  

## 1. Model Serving Layer (`ModelServingService`)

- Loads `artifacts/retainai_model_v1.joblib` once at FastAPI startup (`lifespan`) and registers the active `ModelVersion` (`1.0.0`, threshold `0.11`) in the database.
- Raises `ModelLoadError` if the artifact is missing or malformed, causing `/api/v1/health` and `/api/v1/predictions` to return HTTP `503 Service Unavailable`.
- **Verified Offline-to-API Parity:** Test-row prediction via `POST /api/v1/predictions` returned `churn_probability = 0.3287`, `churn = "Yes"`, matching `joblib.load("artifacts/retainai_model_v1.joblib")` offline output (`0.3287`) identically.

## 2. Input Validation (`CustomerPredictionRequest`)

- Uses Pydantic v2 (`extra="forbid"`) over all 19 approved features (`gender`, `SeniorCitizen`, `Partner`, `Dependents`, `tenure`, `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, `PaperlessBilling`, `PaymentMethod`, `MonthlyCharges`, `TotalCharges`).
- Enforces `TotalCharges` domain rule (`RET-007`): allows blank/`null` only when `tenure == 0` (coerced to `0.0`), rejecting blank `TotalCharges` when `tenure > 0` or negative values with HTTP `422`.

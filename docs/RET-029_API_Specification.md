# RetainAI — Backend Architecture & REST API Specification (`RET-029`)

**Document ID:** `RET-029` | **Sprint:** 5 | **Framework:** FastAPI + Pydantic v2 + SQLAlchemy + PostgreSQL | **Status:** Approved  

---

## 1. Base URL, Versioning & Authentication Policy

- **API Prefix:** `/api/v1`
- **Client Authentication (`X-API-Key` header):** Required on prediction and prediction-history endpoints. Raw API keys are generated once and stored **only as HMAC-SHA256 hashes** in PostgreSQL (`api_keys.key_hash`).
- **Admin Authentication (`X-Admin-Key` header):** Required on `/api/v1/admin/*` endpoints. Strictly separated from client prediction keys (`RETAINAI_ADMIN_KEY` environment variable).
- **Rate Limiting:** Per-key sliding-window limit (`RATE_LIMIT_PER_MINUTE`, default `60` req/min) returning HTTP `429 Too Many Requests` when exceeded.

---

## 2. Endpoint Contracts

| Method | Path | Auth | Success Status | Purpose |
|---|---|---|---|---|
| `GET` | `/api/v1/health` | Public | `200 OK` / `503` | Liveness + model artifact readiness check |
| `POST` | `/api/v1/predictions` | `X-API-Key` | `200 OK` | Validate 19 customer features, run v1 ML pipeline, persist record & usage, return prediction |
| `GET` | `/api/v1/predictions` | `X-API-Key` | `200 OK` | List recent predictions belonging to the authenticated client (paginated) |
| `GET` | `/api/v1/predictions/{id}` | `X-API-Key` | `200 OK` | Retrieve a single prediction belonging to the authenticated client |
| `POST` | `/api/v1/admin/api-keys` | `X-Admin-Key` | `201 Created` | Register/select client and issue a new API key (raw key returned **once**) |
| `DELETE` | `/api/v1/admin/api-keys/{id}` | `X-Admin-Key` | `200 OK` | Revoke an API key (`is_active = False`, `revoked_at` timestamp) |
| `GET` | `/api/v1/admin/usage` | `X-Admin-Key` | `200 OK` | View aggregated API request counts, error rates, and latency per client |

---

## 3. Request & Response Schemas

### `POST /api/v1/predictions` Request (19 Approved Features)
- `gender`: `"Female" | "Male"`
- `SeniorCitizen`: `0 | 1`
- `Partner`, `Dependents`, `PhoneService`, `PaperlessBilling`: `"Yes" | "No"`
- `tenure`: `int` (`0 <= tenure <= 120`)
- `MultipleLines`: `"No" | "Yes" | "No phone service"`
- `InternetService`: `"DSL" | "Fiber optic" | "No"`
- `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`: `"No" | "Yes" | "No internet service"`
- `Contract`: `"Month-to-month" | "One year" | "Two year"`
- `PaymentMethod`: `"Bank transfer (automatic)" | "Credit card (automatic)" | "Electronic check" | "Mailed check"`
- `MonthlyCharges`: `float` (`> 0` and `<= 10000`)
- `TotalCharges`: `float >= 0` (or `""` / `null` only when `tenure == 0`, coerced to `0.0`)

### `POST /api/v1/predictions` Response (`200 OK`)
```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "prediction": {
    "churn": "Yes",
    "churn_probability": 0.3287
  },
  "model_version": "1.0.0",
  "status": "success"
}
```

---

## 4. Standard Error Responses

| HTTP Status | Trigger Condition |
|---|---|
| `401 Unauthorized` | Missing, malformed, invalid, or revoked `X-API-Key` / `X-Admin-Key` |
| `404 Not Found` | `prediction_id` or `api_key_id` does not exist (or belongs to another client) |
| `422 Unprocessable Entity` | Invalid field type, out-of-range number, invalid category, or missing required feature |
| `429 Too Many Requests` | Client API key exceeded per-minute rate limit |
| `503 Service Unavailable` | Model artifact failed to load or database unavailable |

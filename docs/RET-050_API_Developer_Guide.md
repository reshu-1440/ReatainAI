# RetainAI — API Developer Documentation (`RET-050`)

**Document ID:** `RET-050` | **API Version:** `1.0.0` | **Base Path:** `/api/v1` | **Status:** Completed  

---

## 1. Authentication

| Scope | Header | Used On | Notes |
|---|---|---|---|
| **Client API Key** | `X-API-Key: ret_<token>` | `/api/v1/predictions*` | Issued once via admin endpoint; stored as HMAC-SHA256 digest (`api_keys.key_hash`). Subject to sliding-window rate limit (`RATE_LIMIT_PER_MINUTE`, default `60/min`). |
| **Admin Key** | `X-Admin-Key: <secret>` | `/api/v1/admin/*` | Configured via `RETAINAI_ADMIN_KEY` env var; isolated from client prediction keys. |
| **Public** | None | `/api/v1/health`, `/api/v1/metrics` | Readiness probe and Prometheus metrics scrape endpoint. |

> **Security Rule:** Browser frontends (React SPA) must **never** send `X-API-Key` directly. Route browser requests through the server-side BFF (`src/bff/main.py` at `/bff/*`).

---

## 2. Endpoint Reference

| Method | Path | Auth | Success | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/health` | Public | `200` | Returns service, model, and DB readiness (`503` if degraded). |
| `POST` | `/api/v1/predictions` | `X-API-Key` | `200` | Scores 19 customer features and persists prediction record. |
| `GET` | `/api/v1/predictions` | `X-API-Key` | `200` | Paginated list of authenticated client's predictions (`limit`, `offset`). |
| `GET` | `/api/v1/predictions/{id}` | `X-API-Key` | `200` | Retrieves single prediction scoped to authenticated client (`404` otherwise). |
| `POST` | `/api/v1/admin/api-keys` | `X-Admin-Key` | `201` | Creates client (if new) and issues an API key (shown **once**). |
| `GET` | `/api/v1/admin/api-keys` | `X-Admin-Key` | `200` | Lists safe API key metadata (never hashes or secrets). |
| `DELETE` | `/api/v1/admin/api-keys/{id}` | `X-Admin-Key` | `200` | Revokes key immediately (`is_active=false`). |
| `GET` | `/api/v1/admin/usage` | `X-Admin-Key` | `200` | Aggregated request count, prediction count, errors, and avg latency per client. |
| `GET` | `/api/v1/admin/models` | `X-Admin-Key` | `200` | Lists packaged models with validation benchmarks & active status. |
| `POST` | `/api/v1/admin/models/activate` | `X-Admin-Key` | `200` | Hot-swaps active model version and/or operating threshold live. |
| `GET` | `/api/v1/admin/predictions` | `X-Admin-Key` | `200` | Lists recent predictions across clients for outcome review. |
| `PATCH` | `/api/v1/admin/predictions/{id}/outcome` | `X-Admin-Key` | `200` | Records delayed ground-truth outcome (`actual_churn`: `Yes`/`No`). |
| `GET` | `/api/v1/admin/performance` | `X-Admin-Key` | `200` | Computes live accuracy, recall, precision, F1, Brier, & confusion matrix from labeled outcomes. |
| `GET` | `/api/v1/admin/drift-report` | `X-Admin-Key` | `200` | Computes PSI & distribution drift vs. `artifacts/reference_profile_v1.json`. |
| `GET` | `/api/v1/metrics` | Public | `200` | Prometheus plain-text counters and gauges. |

Interactive OpenAPI/Swagger UI is automatically available at `/docs` and ReDoc at `/redoc` when the FastAPI server is running.

---

## 3. Request Schema (`POST /api/v1/predictions`)

All 19 fields are required (unknown extra fields such as `customerID` or `Churn` are rejected with HTTP `422`):

| Field | Type / Allowed Values | Notes |
|---|---|---|
| `gender` | `"Female" \| "Male"` | Subscriber gender |
| `SeniorCitizen` | `0 \| 1` | Binary integer flag |
| `Partner` | `"Yes" \| "No"` | Has partner |
| `Dependents` | `"Yes" \| "No"` | Has dependents |
| `tenure` | `int` (`0..120`) | Months with company |
| `PhoneService` | `"Yes" \| "No"` | Active phone line |
| `MultipleLines` | `"No" \| "Yes" \| "No phone service"` | Multiple lines |
| `InternetService` | `"DSL" \| "Fiber optic" \| "No"` | Internet plan |
| `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies` | `"No" \| "Yes" \| "No internet service"` | Internet add-on services |
| `Contract` | `"Month-to-month" \| "One year" \| "Two year"` | Contract commitment |
| `PaperlessBilling` | `"Yes" \| "No"` | Paperless invoice |
| `PaymentMethod` | `"Bank transfer (automatic)" \| "Credit card (automatic)" \| "Electronic check" \| "Mailed check"` | Payment channel |
| `MonthlyCharges` | `float` (`> 0` and `<= 10000`) | Monthly invoice amount |
| `TotalCharges` | `float >= 0` (or `""`/`null` **only** when `tenure == 0`) | Cumulative billed charges |

---

## 4. Example Requests & Responses

### Issue a Client API Key (Admin)
```bash
curl -X POST "http://localhost:8000/api/v1/admin/api-keys" \
  -H "X-Admin-Key: $RETAINAI_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"client_name":"TelcoCRM","contact_email":"crm@telco.example","key_label":"prod-v1"}'
```

### Request a Churn Prediction (Python `httpx`)
```python
import httpx

payload = {
    "gender": "Male",
    "SeniorCitizen": 1,
    "Partner": "No",
    "Dependents": "No",
    "tenure": 2,
    "PhoneService": "Yes",
    "MultipleLines": "Yes",
    "InternetService": "Fiber optic",
    "OnlineSecurity": "No",
    "OnlineBackup": "No",
    "DeviceProtection": "No",
    "TechSupport": "No",
    "StreamingTV": "Yes",
    "StreamingMovies": "Yes",
    "Contract": "Month-to-month",
    "PaperlessBilling": "Yes",
    "PaymentMethod": "Electronic check",
    "MonthlyCharges": 99.65,
    "TotalCharges": 199.3,
}

resp = httpx.post(
    "http://localhost:8000/api/v1/predictions",
    headers={"X-API-Key": "ret_your_issued_key_here"},
    json=payload,
    timeout=10.0,
)
print(resp.status_code, resp.json())
```

### Example `200 OK` Response
```json
{
  "request_id": "5d8536ec-738d-4a12-bc4a-5ae9755c886a",
  "prediction": {
    "churn": "Yes",
    "churn_probability": 0.8843
  },
  "model_version": "1.0.0",
  "status": "success"
}
```

---

## 5. Error Status Codes

| Code | Meaning | Common Cause |
|---|---|---|
| `401` | Unauthorized | Missing, invalid, or revoked `X-API-Key` / `X-Admin-Key` |
| `404` | Not Found | Unknown `prediction_id` or record belongs to a different client |
| `422` | Unprocessable Entity | Invalid category, out-of-range numeric, blank `TotalCharges` with `tenure > 0`, or extra field |
| `429` | Too Many Requests | Per-key `RATE_LIMIT_PER_MINUTE` exceeded |
| `503` | Service Unavailable | Model bundle failed to load or database connection failed |

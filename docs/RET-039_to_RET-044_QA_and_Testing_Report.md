# RetainAI — Quality Assurance, Security, Performance & UAT Report (`RET-039` to `RET-044`)

**Document IDs:** `RET-039` through `RET-044` | **Sprint:** 7 | **Test Runner:** `pytest 9.2.0` (`24/24` passed in `11.28s`) | **Status:** Completed  

---

## 1. Automated Test Suite Summary (`.\.venv\Scripts\pytest.exe -v`)

| Ticket | Test File | Cases | Verified Result |
|---|---|---:|---|
| `RET-039` Unit Tests | `tests/test_unit.py` | `7` | **7/7 Passed** — Cleaning (`tenure=0` blank `TotalCharges`), feature builder, 49-col pipeline, Pydantic rules, `ModelServingService` (`ModelLoadError` on missing artifact), HMAC-SHA256 hashing & rate limiter. |
| `RET-040` API & BFF Integration | `tests/test_api_integration.py` | `4` | **4/4 Passed** — `/api/v1/health` (`200` + `503` degraded), prediction lifecycle, cross-client isolation (`404`), `422` validation errors, and full BFF (`/bff/health`, `POST`/`GET /bff/predictions`) integration. |
| `RET-041` Model Inference | `tests/test_model_inference.py` | `4` | **4/4 Passed** — Batch scoring on unseen `test.csv` records, unseen category (`"Five year"`) + `tenure=0` + max boundaries, missing-column guard, and exact offline-to-serving parity. |
| `RET-042` Security Assessment | `tests/test_security.py` | `7` | **7/7 Passed** — Missing/invalid/revoked keys (`401`), admin privilege separation (`401` on client key), zero raw keys in DB (`len=64` hash) or logs, sliding-window rate limiting (`429`), SQLi payload rejection (`422`/`404`), prod secret enforcement, and zero secrets in `frontend/src/`. |
| `RET-043` Performance & Concurrency | `tests/test_performance.py` | `2` | **2/2 Passed** — 30-request sequential latency budget & 6-worker / 18-request concurrent execution (`100%` `200 OK`). |

---

## 2. Performance Benchmark (`RET-043` — 30 Sequential Requests via `TestClient`)

- **Median Latency (`p50`):** **`58.30 ms`**
- **95th Percentile (`p95`):** **`110.07 ms`**
- **Max Latency (cold initial call):** **`314.72 ms`**
- **Concurrency:** `18/18` requests succeeded (`200 OK`) across `6` concurrent threads.

---

## 3. User Acceptance Testing (`RET-044` Sign-Off)

| UAT Journey | Expected Outcome | Status |
|---|---|---|
| 1. Check UI & API readiness | `/bff/health` returns `healthy`, `model_version="1.0.0"` | **Pass** |
| 2. Score High-Risk subscriber via BFF/API | Returns `Churn = Yes`, calibrated probability (`0.8843`), threshold `0.11`, request UUID | **Pass** |
| 3. Reject invalid subscriber input | `tenure=-5` or blank `TotalCharges` at `tenure > 0` returns HTTP `422` | **Pass** |
| 4. View client-scoped prediction history | `/bff/predictions` lists stored predictions; other clients receive `404` | **Pass** |
| 5. Revoke compromised key & block access | Revoked key immediately rejected with HTTP `401` | **Pass** |

**QA / Release Candidate Approval:** Approved to proceed to **Sprint 8 (Containerization, Deployment & Monitoring)**.

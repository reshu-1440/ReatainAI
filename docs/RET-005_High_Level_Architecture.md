# RetainAI — High-Level Architecture Document (`RET-005`)

**Document ID:** `RET-005`  
**Project:** RetainAI – Customer Retention Intelligence Platform  
**Status:** Approved / Completed (Sprint 0)  

---

## 1. Architectural Goals

1. **Train/Serve Consistency:** Apply the exact same preprocessing pipeline in production that was fitted during training.
2. **Security by Design:** Never store raw API keys in the database and never embed API secrets inside client-side browser/React code.
3. **Traceability & Auditability:** Record prediction requests, timestamps, client usage, and model version in PostgreSQL without logging sensitive customer PII or API secrets.
4. **Portability:** Package backend services in Docker so deployment behaves identically across developer machines and cloud hosts.

---

## 2. Preliminary System Architecture Diagram

```mermaid
flowchart LR
    User["Retention Agent / Client User"] -->|"1. Submits Customer Form"| UI["Frontend Web App"]
    UI -->|"2. Server-Side / BFF Request (No Secrets in Browser)"| BFF["Client Integration / BFF Layer"]
    BFF -->|"3. POST /api/v1/predictions + X-API-Key"| API["FastAPI Prediction Service"]

    subgraph Backend["RetainAI Backend Container"]
        API --> Auth["API Key Auth & Rate Check"]
        Auth --> Valid["Pydantic Input Validation (19 Features)"]
        Valid --> Serving["Model Serving Layer (joblib Pipeline)"]
        Serving -->|"Class + Calibrated Probability"| API
    end

    Auth <-->|"Verify Hashed Key"| DB[("PostgreSQL Database")]
    API -->|"Store Prediction Record & Usage"| DB
    Admin["Administrator"] -->|"Manage Keys & View Usage"| API
```

---

## 3. Major System Components

| Component | Responsibility | Candidate Technology |
|---|---|---|
| **1. Frontend UI** | Customer input form, client-side validation, loading/error states, displays prediction & history | **Streamlit** or **React** (formal trade-off decision in Phase 8) |
| **2. Secure Integration Layer** | Holds the client's API credential safely on the server side so browser JavaScript never exposes an API key | Server-side backend/BFF (or Streamlit server process) |
| **3. REST API Gateway** | Exposes versioned HTTP endpoints, enforces Pydantic schemas, handles errors cleanly | **FastAPI** (Python) |
| **4. Authentication & Admin Module** | Issues API keys, hashes keys at rest (`SHA-256` / `HMAC` with secret or `argon2`/`bcrypt`), supports revocation, enforces admin separation | FastAPI dependency + PostgreSQL |
| **5. ML Serving Layer** | Loads versioned `Pipeline` (`ColumnTransformer` + calibrated classifier + operating threshold) at startup; runs inference | `scikit-learn` / `joblib` |
| **6. Relational Database** | Stores `clients`, `api_keys` (metadata + key hash only), `model_versions`, and `prediction_records` | **PostgreSQL** |
| **7. Monitoring & Observability** | Tracks request count, latency, HTTP error rates, prediction distribution, and feature/data drift | Structured JSON logs + Prometheus/Grafana/Evidently (Phase 10) |

---

## 4. REST API Contract (Baseline Endpoints)

| Method | Endpoint | Auth Scope | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/predictions` | Client API Key | Validate 19 features, run ML pipeline, log record, return class + probability |
| `GET` | `/api/v1/predictions/{id}` | Client API Key | Retrieve an authorized prior prediction record |
| `GET` | `/api/v1/health` | Public / Internal | Readiness & model-loaded health check |
| `POST` | `/api/v1/admin/api-keys` | Admin Auth | Create a new client API key (shown once, stored hashed) |
| `DELETE` | `/api/v1/admin/api-keys/{id}` | Admin Auth | Revoke an existing API key |
| `GET` | `/api/v1/admin/usage` | Admin Auth | Inspect API usage metrics per client |

---

## 5. Key Technology Trade-offs & Decisions

| Decision Area | Selected Option | Alternative Considered | Trade-off Reasoning |
|---|---|---|---|
| **Backend Framework** | **FastAPI** | Flask / Django | FastAPI gives built-in Pydantic validation, automatic Swagger/OpenAPI docs, and clean dependency injection for API key auth—lighter than Django, stricter than raw Flask. |
| **Database** | **PostgreSQL** | SQLite / NoSQL | SQLite locks under concurrent writes and isn't suited for cloud multi-container serving; relational tables cleanly enforce foreign keys between clients, keys, and predictions. |
| **Model Serving** | **Embedded in FastAPI** (via `joblib`) | Separate TorchServe / Triton server | For a tabular scikit-learn/XGBoost model under moderate load, in-process serving avoids network hops and extra infrastructure complexity while staying fast. |
| **Frontend Credential Security** | **Server-side secret holding** | Putting `X-API-Key` in React `.env` | Browser `.env` variables get bundled into public JS and can be stolen via DevTools; secrets must stay server-side. |
| **Deployment** | **Docker + Cloud PaaS/VM** | Bare-metal manual Python install | Docker guarantees reproducible Python/library versions across Windows dev and Linux cloud (`NFR-10`). |

---

## 6. Acceptance Criteria (`RET-005`)

- [x] Preliminary client-server architecture diagram is prepared.
- [x] Major system components and REST endpoints are identified.
- [x] Security boundaries (hashed API keys, no browser secrets) are defined.
- [x] Technology options and trade-offs are documented.
- [x] PO / Technical Lead sign-off recorded after learner review.

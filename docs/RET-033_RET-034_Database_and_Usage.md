# RetainAI — Database Design & Usage Tracking (`RET-033` / `RET-034`)

**Document IDs:** `RET-033`, `RET-034` | **Sprint:** 5 | **Implementation:** `src/api/models.py`, `alembic/` | **Status:** Completed  

## 1. Relational Schema (5 Tables)

```mermaid
erDiagram
    CLIENTS ||--o{ API_KEYS : owns
    CLIENTS ||--o{ PREDICTION_RECORDS : requests
    API_KEYS ||--o{ PREDICTION_RECORDS : authenticates
    MODEL_VERSIONS ||--o{ PREDICTION_RECORDS : scores
    CLIENTS ||--o{ API_USAGE_LOGS : generates
    API_KEYS ||--o{ API_USAGE_LOGS : tracks
```

- **`clients`**: `id (PK)`, `name (unique)`, `contact_email`, `is_active`, `created_at`
- **`api_keys`**: `id (PK)`, `client_id (FK)`, `key_prefix`, `key_hash (unique, indexed)`, `label`, `is_active`, `created_at`, `revoked_at`, `last_used_at`
- **`model_versions`**: `id (PK)`, `version (unique)`, `algorithm`, `threshold`, `artifact_path`, `is_active`, `created_at`
- **`prediction_records`**: `id (UUID PK)`, `client_id (FK)`, `api_key_id (FK)`, `model_version_id (FK)`, `predicted_churn`, `churn_probability`, `threshold_used`, `latency_ms`, `feature_summary_json`, `created_at`
- **`api_usage_logs`**: `id (PK)`, `client_id (FK)`, `api_key_id (FK)`, `endpoint`, `method`, `status_code`, `latency_ms`, `created_at`

## 2. Migrations & Usage Tracking

- **Alembic Migrations:** Configured in `alembic.ini` and `alembic/versions/0001_initial_schema.py` reading `DATABASE_URL` (supporting PostgreSQL via `psycopg2` in Docker/production and SQLite locally). Verified `alembic upgrade head` exits `0`.
- **History & Usage Endpoints:** `GET /api/v1/predictions` & `GET /api/v1/predictions/{id}` return client-scoped history; `GET /api/v1/admin/usage` aggregates `total_requests`, `total_predictions`, `error_requests`, and `avg_latency_ms` per client.

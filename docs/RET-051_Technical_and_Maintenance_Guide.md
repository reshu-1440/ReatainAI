# RetainAI — Technical & Maintenance Documentation (`RET-051`)

**Document ID:** `RET-051` | **Sprint:** 9 | **Audience:** Platform, ML & Backend Engineers | **Status:** Completed  

---

## 1. Repository & System Architecture

```text
RetainAI/
├── data/                    # Raw CSV (read-only) + processed train/val/test splits
├── artifacts/               # Packaged model v1 bundle, metadata, preprocessor, drift baseline
├── alembic/                 # Versioned SQLAlchemy database migrations
├── src/
│   ├── eda_analysis.py      # Sprint 1 reproducible EDA & plots
│   ├── preprocessing.py     # Sprint 2 cleaning, feature builder & ColumnTransformer
│   ├── prepare_data.py      # Stratified 70/15/15 split + preprocessor verification
│   ├── train_models.py      # Sprint 3 MLflow experiments & RandomizedSearchCV tuning
│   ├── evaluate_model.py    # Sprint 4 calibration, threshold sweep, test eval, error analysis
│   ├── api/                 # Sprint 5 FastAPI backend, auth, serving & SQLAlchemy ORM
│   ├── bff/                 # Sprint 6 server-side BFF proxy isolating X-API-Key from browser
│   └── monitoring/          # Sprint 8 PSI & distribution drift engine
├── frontend/                # Sprint 6 React 19 + TypeScript + Vite SPA (+ Nginx Dockerfile)
├── tests/                   # Sprint 7–8 automated pytest suite (27 tests)
├── docs/                    # Complete engineering artifacts (RET-001 through RET-052)
├── docker-compose.yml       # PostgreSQL 16 + API + BFF + React/Nginx stack
└── .env.example             # Environment variable contract
```

---

## 2. Database Structure & Migrations

- **ORM:** `src/api/models.py` (`clients`, `api_keys`, `model_versions`, `prediction_records`, `api_usage_logs`).
- **Apply Migrations:**
  ```powershell
  .\.venv\Scripts\alembic.exe upgrade head
  ```
- **Schema Updates:** Add new Alembic revisions (`alembic revision -m "..."`) rather than editing `0001_initial_schema.py`. Keep migrations backward-compatible so container rollbacks stay safe.

---

## 3. Model Loading & Version Upgrade Procedure

1. At startup, `ModelServingService` (`src/api/serving.py`) loads `MODEL_ARTIFACT_PATH` (`artifacts/retainai_model_v1.joblib`) containing:
   - `model` (full `Pipeline`: `RetainAIFeatureBuilder` $\rightarrow$ `ColumnTransformer` $\rightarrow$ `XGBClassifier`)
   - `model_version` (`"1.0.0"`), `threshold` (`0.11`), `feature_columns` (19 raw inputs).
2. To deploy a future `v1.1.0` / `v2.0.0` model:
   - Re-run `python -m src.prepare_data`, `python -m src.train_models`, and `python -m src.evaluate_model` (updating `MODEL_VERSION`).
   - Regenerate `artifacts/reference_profile_v1.json` via `python -m src.monitoring.drift`.
   - Point `MODEL_ARTIFACT_PATH` to the new artifact and restart `api`; `ensure_model_version_row()` automatically inserts the new `model_versions` row while preserving older prediction audit links.

---

## 4. Environment Configuration & Secret Rules

| Variable | Required in Prod | Purpose |
|---|---|---|
| `RETAINAI_ENV` | Yes (`production`) | Enables strict secret startup checks |
| `DATABASE_URL` | Yes | PostgreSQL SQLAlchemy URI (`postgresql+psycopg2://...`) |
| `MODEL_ARTIFACT_PATH` | Yes | Path to `.joblib` bundle (`artifacts/retainai_model_v1.joblib`) |
| `API_KEY_HASH_SECRET` | **Mandatory** | HMAC-SHA256 secret used to hash/verify client API keys |
| `RETAINAI_ADMIN_KEY` | **Mandatory** | Secret key protecting `/api/v1/admin/*` |
| `RETAINAI_UI_API_KEY` | **Mandatory (BFF)** | Server-side client key used by `src/bff/main.py` |
| `RATE_LIMIT_PER_MINUTE` | Optional (`60`) | Per-key sliding-window quota |

> **Warning:** Changing `API_KEY_HASH_SECRET` invalidates all existing hashed keys in `api_keys`; rotate only alongside scheduled key re-issuance.

---

## 5. Running Locally vs. Docker Compose

- **Local Development (3 terminals):**
  1. `.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --port 8000`
  2. `.\.venv\Scripts\python.exe -m uvicorn src.bff.main:app --port 8001`
  3. `npm run --prefix frontend dev` (opens `http://localhost:5173`, proxying `/bff` to `:8001`)
- **Docker Compose (requires Docker Desktop Engine running):**
  ```powershell
  docker compose up --build -d
  ```
  Access UI at `http://localhost:3000`, API Swagger at `http://localhost:8000/docs`.

---

## 6. Troubleshooting Runbook

| Symptom | Likely Cause | Resolution |
|---|---|---|
| `/api/v1/health` returns `503` | Missing `.joblib` path or DB unreachable | Verify `MODEL_ARTIFACT_PATH` exists and PostgreSQL `DATABASE_URL` is accepting connections. |
| All API keys suddenly return `401` | `API_KEY_HASH_SECRET` mismatch or key revoked | Restore original `API_KEY_HASH_SECRET` or issue a new key via `POST /api/v1/admin/api-keys`. |
| `422` on `TotalCharges` | Blank `TotalCharges` sent with `tenure > 0` | Send `TotalCharges >= 0` whenever `tenure > 0` (`0.0` allowed only at `tenure == 0`). |
| `429 Too Many Requests` | Burst exceeded `RATE_LIMIT_PER_MINUTE` | Increase `RATE_LIMIT_PER_MINUTE` for high-volume client or add client-side backoff. |
| Drift report flags `drift_alert` | Live inputs/predictions shifted (`PSI >= 0.25`) | Inspect shifted features in `/api/v1/admin/drift-report`, gather fresh client labels, and evaluate retraining. |

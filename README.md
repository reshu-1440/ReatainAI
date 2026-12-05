# RetainAI — Customer Retention Intelligence Platform

End-to-end Telecommunications Customer Churn Prediction Platform built with **scikit-learn**, **XGBoost**, **MLflow**, **FastAPI**, **PostgreSQL / SQLAlchemy + Alembic**, **React + TypeScript**, and **Docker**.

---

## System Architecture

```mermaid
flowchart LR
    User["Retention Analyst"] --> UI["React + TypeScript UI (Nginx :3000)"]
    UI -->|"Same-Origin /bff/* (Zero Browser Secrets)"| BFF["Server-Side BFF Proxy (:8001)"]
    BFF -->|"X-API-Key"| API["FastAPI Service (:8000)"]
    API --> Model["XGBoost v1.0.0 Pipeline (joblib)"]
    API --> DB[("PostgreSQL 16")]
    API --> Mon["/api/v1/metrics & Drift Monitor"]
```

---

## Verified Model Performance (`v1.0.0` on Held-Out Test Set, `n = 1,057`)

- **Champion Algorithm:** Tuned `XGBClassifier` (`max_depth=2, n_estimators=200, learning_rate=0.05`) inside a leakage-free preprocessing `Pipeline` (`49` dense features).
- **ROC-AUC:** `0.8374` | **PR-AUC:** `0.6628` (vs. `0.2658` no-skill baseline)
- **Probability Calibration:** `Brier = 0.1382`, `ECE = 0.0325`
- **Operating Threshold (`0.11`, tuned on `val.csv` for 6:1 FN/FP cost):** `Recall = 91.81%` (`258/281` churners caught), reducing expected business cost from `$84,300` (no-action baseline) to `$25,500`.

---

## Quickstart

### 1. First-Time Windows Setup & One-Click Launch
```powershell
# First time after cloning: creates .venv, installs Python & npm deps, checks ML artifacts & DB
.\setup.bat

# Every day: verifies prerequisites/artifacts (auto-runs setup if missing) and launches all 3 services
.\start.bat
```

### 2. Run Automated Verification (Tests & Frontend Build)
```powershell
.\.venv\Scripts\pytest.exe -v
npm run --prefix frontend build
```

### 2. Run Locally (3 Terminals)
```powershell
# Terminal 1: FastAPI Prediction API
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --port 8000

# Terminal 2: Secure BFF Proxy
.\.venv\Scripts\python.exe -m uvicorn src.bff.main:app --port 8001

# Terminal 3: React Frontend
npm run --prefix frontend dev
```
Open `http://localhost:5173`.

### 3. Run Full Containerized Stack (Docker Desktop Required)
```powershell
Copy-Item .env.example .env
docker compose up --build -d
```
Open `http://localhost:3000` (API Swagger docs at `http://localhost:8000/docs`).

---

## Project Documentation Index (`RET-001` to `RET-052`)

- **Sprint 0 (Discovery & Architecture):** `docs/RET-001_BRD.md` through `docs/RET-005_High_Level_Architecture.md`
- **Sprint 1 (Data Validation & EDA):** `docs/RET-006_Data_Validation_Report.md` through `docs/RET-011_Feature_Suitability_Report.md` (`EDA.py`, `src/eda_analysis.py`, `reports/figures/01–04_*.png`)
- **Sprint 2 (Cleaning, Split & Pipeline):** `docs/RET-012_Data_Cleaning_Report.md` through `docs/RET-016_Reusable_Pipeline_Report.md` (`src/preprocessing.py`, `src/prepare_data.py`)
- **Sprint 3 (Experiments & MLflow):** `docs/RET-017_Baseline_Experiment_Report.md` through `docs/RET-023_Experiment_Tracking.md` (`model.py`, `src/train_models.py`, `reports/sprint3_experiments.*`)
- **Sprint 4 (Evaluation, Calibration & Model Card):** `docs/RET-024_Model_Evaluation_Report.md` through `docs/RET-028_Model_Card.md` (`src/evaluate_model.py`, `artifacts/retainai_model_v1.joblib`)
- **Sprint 5 (Backend & Database):** `docs/RET-029_API_Specification.md` through `docs/RET-033_RET-034_Database_and_Usage.md` (`src/api/`, `alembic/`)
- **Sprint 6 (React UI & BFF):** `docs/RET-035_UI_Design_Document.md`, `docs/RET-036_to_RET-038_Frontend_Integration.md` (`frontend/`, `src/bff/`)
- **Sprint 7 (QA, Security & Performance):** `docs/RET-039_to_RET-044_QA_and_Testing_Report.md` (`tests/`, `pyproject.toml`)
- **Sprint 8 (Docker & Monitoring):** `docs/RET-045_to_RET-047_Deployment_Architecture.md`, `docs/RET-048_to_RET-049_Monitoring_and_Drift.md` (`docker-compose.yml`, `src/monitoring/`)
- **Sprint 9 (Handover & Developer Docs):** `docs/RET-050_API_Developer_Guide.md`, `docs/RET-051_Technical_and_Maintenance_Guide.md`, `docs/RET-052_Final_Client_Handover.md`

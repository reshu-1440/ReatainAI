# RetainAI — Project Context & Mentorship Guide (`GEMINI.md`)

> **Important for any new chat / AI assistant:** Read this file and `churn_prediction.pdf` before taking any action. Keep this file updated at the end of every completed sprint.

---

## 1. Project Identity & Roles

- **Project Name:** RetainAI – Customer Retention Intelligence Platform (Telecommunications)
- **Objective:** Predict customer churn (`Churn = Yes` / `No`) and calibrated churn probability from 19 customer attributes, served behind an authenticated FastAPI REST API with PostgreSQL persistence, a client web UI, automated tests, Docker packaging, and monitoring.
- **User Role:** Beginner AI/ML student acting as Junior ML Engineer — primary goal is **learning how to build an end-to-end ML project independently**, not just getting generated code.
- **Assistant Role:** Senior ML Engineer, Technical Lead, Product Owner (PO), Software Architect, and patient teacher.

---

## 2. Non-Negotiable Teaching & Engineering Rules

1. **Teach before coding:** Always explain *what* problem we are solving, *why* it exists, the *underlying concepts*, *technical trade-offs*, and let the learner participate before generating code.
2. **Use the 13-part session format** when assigning or implementing significant tasks:
   Current task $\rightarrow$ Business reason $\rightarrow$ Learning objectives $\rightarrow$ Theory $\rightarrow$ Engineering decision $\rightarrow$ Implementation $\rightarrow$ Code explanation $\rightarrow$ Execution $\rightarrow$ Expected output $\rightarrow$ Testing $\rightarrow$ Knowledge check $\rightarrow$ Ticket review $\rightarrow$ Next task.
3. **Challenge weak decisions:** Never agree just to be supportive; explain *why* an assumption is flawed and propose the better engineering approach.
4. **No evidence, no ticket closure:** Do not mark any ticket Completed until deliverables/tests/outputs are verified.
5. **Engineering guardrails:**
   - Never train a model before completing EDA & data validation.
   - Never assume non-null values are valid (check whitespace/blank strings).
   - Never allow data leakage (split first; fit preprocessing inside `Pipeline` on training data only).
   - Never evaluate by accuracy alone (dataset is imbalanced).
   - Never claim `predict_proba()` outputs are calibrated without checking calibration.
   - Never expose API keys in frontend JS or store raw API keys in PostgreSQL / logs.
   - **Commit to Git at the end of every completed sprint** with a clear commit message, and update this `GEMINI.md` sprint status.

---

## 3. Master Backlog & Sprint Status (`RET-001` to `RET-052`)

Full 52-ticket backlog specification lives in `churn_prediction.pdf`.

| Sprint | Tickets | Scope | Status |
|---|---|---|---|
| **Sprint 0** | `RET-001` to `RET-005` | Business Requirements (BRD), Technical Feasibility, Dataset Docs, ML Formulation, High-Level Architecture | **Completed** |
| **Sprint 1** | `RET-006` to `RET-011` | Dataset Structure Validation, Missing-Value Investigation, Statistical Analysis, Churn Distribution, EDA, Data Leakage & Feature Suitability | **Completed** |
| **Sprint 2** | `RET-012` to `RET-016` | Data Cleaning, Feature Engineering, Encoding/Scaling, Stratified Split, Reusable Preprocessing Pipeline | **Completed** |
| **Sprint 3** | `RET-017` to `RET-023` | Dummy Baseline, Logistic Regression, Decision Tree, Random Forest, XGBoost, Hyperparameter Tuning, MLflow Tracking | **Completed** |
| **Sprint 4** | `RET-024` to `RET-028` | Comprehensive Evaluation, Threshold Optimization & Calibration, Error Analysis, Model Approval & Model Card | **Completed** |
| **Sprint 5** | `RET-029` to `RET-034` | Backend API Spec, Model Serving, FastAPI `/predictions`, Hashed API Key Auth, PostgreSQL Schema, Usage Tracking | **Completed** |
| **Sprint 6** | `RET-035` to `RET-038` | Frontend Design, Customer Form, API Integration, Prediction Results Dashboard | **Completed** |
| **Sprint 7** | `RET-039` to `RET-044` | Unit, API/Integration, Model Inference, Security, Performance Tests, UAT | **Completed** |
| **Sprint 8** | `RET-045` to `RET-049` | Dockerization, Deployment Architecture, Production Deployment, API & ML Drift Monitoring | **Completed (Local Config & Monitoring Tested; Live Docker Daemon/Cloud Pending)** |
| **Sprint 9** | `RET-050` to `RET-052` | API Docs, Technical Docs, Final Client Handover | **Completed** |

---

## 4. Verified Dataset & Workspace Map

- **Dataset:** `data/Customer-Churn.csv` (IBM Telco Customer Churn via `data/data.py` $\rightarrow$ `blastchar/telco-customer-churn`)
  - **Shape:** `7,043` rows × `21` columns (`0` exact duplicates, `0` `NaN`s)
  - **Target (`Churn`):** `No = 5,174` (`73.46%`), `Yes = 1,869` (`26.54%`)
  - **Known data issues:**
    - `TotalCharges` is `str` because of **11 blank/whitespace values** (to investigate in `RET-007`).
    - `customerID` has `7,043` unique values — exclude from features (`RET-011`).
    - `SeniorCitizen` is `int64` (`0`/`1`), representing a binary category.
- **Completed Sprint 0 Docs:**
  - `docs/RET-001_BRD.md`
  - `docs/RET-002_Technical_Feasibility_Report.md`
  - `docs/RET-003_Dataset_Documentation.md`
  - `docs/RET-004_ML_Problem_Formulation.md`
  - `docs/RET-005_High_Level_Architecture.md`
- **Completed Sprint 1 Docs & Code:**
  - `src/eda_analysis.py` — reproducible validation, statistical profiling, segment churn analysis, and plot generation (`reports/figures/*.png`).
  - `docs/RET-006_Data_Validation_Report.md` through `docs/RET-011_Feature_Suitability_Report.md`
  - **Key verified finding (`RET-007`):** All 11 blank `TotalCharges` rows have `tenure == 0` and `Churn == "No"` (exact 1:1 match with `tenure == 0` rows). Approved treatment: coerce to `float64` and set `TotalCharges = 0.0` where `tenure == 0` in Sprint 2.
- **Completed Sprint 2 Code, Artifacts & Docs:**
  - `src/preprocessing.py` — `clean_customer_features`, `RetainAIFeatureBuilder` (`avg_monthly_spend`, `charge_diff`, `num_addon_services`), `build_preprocessing_pipeline` (`49` dense features, `handle_unknown="ignore"`).
  - `src/prepare_data.py` — stratified 70/15/15 split (`train=4,930`, `val=1,056`, `test=1,057`, seed `42`, `~26.5%` churn rate preserved) in `data/processed/` + fitted `artifacts/preprocessor.joblib`.
  - `docs/RET-012_Data_Cleaning_Report.md` through `docs/RET-016_Reusable_Pipeline_Report.md`
- **Completed Sprint 3 Code, Reports & Tracking:**
  - `src/train_models.py` — 11 MLflow-tracked runs (`DummyClassifier`, `LogisticRegression`, `DecisionTreeClassifier`, `RandomForestClassifier`, `XGBClassifier` + `RandomizedSearchCV` on 5-fold stratified `train` CV).
  - Best validation ranking (`val_roc_auc = 0.8510`, `val_pr_auc = 0.6560`): `RET-022_XGBoost_Tuned` (`max_depth=2, n_estimators=200, learning_rate=0.05`); `RET-018_LogReg_Default` close behind (`val_roc_auc = 0.8455`, zero overfitting).
  - `reports/sprint3_experiments.csv`, `reports/sprint3_experiments.json`, and `docs/RET-017_*.md` through `docs/RET-023_*.md`.
- **Completed Sprint 4 Code, Reports & Approved Model:**
  - `src/evaluate_model.py` — validation calibration (`Brier`, `ECE`), 6:1 business-cost threshold sweep (`threshold = 0.11`), held-out `test.csv` evaluation, segment/fairness error analysis, and packaging.
  - Approved Champion (`v1.0.0`): `RET-022_XGBoost_Tuned` at `artifacts/retainai_model_v1.joblib` + `artifacts/model_metadata_v1.json` (`test ROC-AUC = 0.8374`, `PR-AUC = 0.6628`, `Brier = 0.1382`, `ECE = 0.0325`, `Recall = 0.9181` at `threshold = 0.11`).
  - Plots `05_calibration_curve.png`, `06_threshold_business_cost.png`, `07_test_evaluation_curves.png` in `reports/figures/`; summary in `reports/sprint4_evaluation.json`; docs `docs/RET-024_*.md` through `docs/RET-028_Model_Card.md`.

- **Completed Sprint 5 Backend, DB & Docs:**
  - `src/api/` (`config.py`, `database.py`, `models.py`, `schemas.py`, `security.py`, `serving.py`, `main.py`) + `.env.example` + Alembic (`alembic.ini`, `alembic/versions/0001_initial_schema.py`).
  - Endpoints verified via FastAPI `TestClient`: `/api/v1/health`, `/api/v1/predictions`, `/api/v1/predictions/{id}`, `/api/v1/admin/api-keys`, `/api/v1/admin/usage`, key revocation (`401`), HMAC-SHA256 hashed keys (`len=64`, never raw in DB/logs), and `0.3287` offline inference parity.
  - `docs/RET-029_API_Specification.md`, `docs/RET-030_RET-031_Serving_and_API.md`, `docs/RET-032_Authentication_Security.md`, `docs/RET-033_RET-034_Database_and_Usage.md`.

- **Completed Sprint 6 Frontend, BFF & Docs:**
  - `src/bff/main.py` — server-side Backend-for-Frontend proxy holding `X-API-Key` off browser JS.
  - `frontend/` (React 19 + TypeScript + Vite) — `CustomerForm.tsx` (19 validated features + smart dependency locks), `PredictionPanel.tsx` (probability gauge + `11.0%` threshold marker + risk signals), `PredictionHistory.tsx` (KPIs + filterable audit table), `services/api.ts` (zero secrets in browser).
  - Verified `tsc && vite build` (`3.15s`), zero secrets in `frontend/dist/assets/*.js`, and live BFF $\leftrightarrow$ API HTTP integration (`200`, `422`).
  - Docs: `docs/RET-035_UI_Design_Document.md`, `docs/RET-036_to_RET-038_Frontend_Integration.md`.

- **Completed Sprint 7 QA, Security, Performance & Docs:**
  - `pyproject.toml` + `tests/` (`conftest.py`, `test_unit.py`, `test_api_integration.py`, `test_model_inference.py`, `test_security.py`, `test_performance.py`) — **`24/24` tests passing (`11.28s`)**.
  - Verified latency (`p50 = 58.30 ms`, `p95 = 110.07 ms`, `18/18` concurrent `200 OK`), zero raw keys in DB/logs/frontend, rate limiting (`429`), and BFF $\leftrightarrow$ API integration.
  - Doc: `docs/RET-039_to_RET-044_QA_and_Testing_Report.md`.

- **Completed Sprint 8 Containerization, Monitoring & Docs:**
  - `src/monitoring/drift.py` + `artifacts/reference_profile_v1.json` — PSI & categorical/prediction drift detection + `/api/v1/metrics` (Prometheus format) + `/api/v1/admin/drift-report`.
  - `Dockerfile.api`, `Dockerfile.bff`, `frontend/Dockerfile`, `frontend/nginx.conf`, `docker-compose.yml` (PostgreSQL 16 + API + BFF + React/Nginx), `requirements-prod.txt`, `.dockerignore`.
  - Verified `docker compose config --quiet` (`True`) and **`27/27` pytest cases passing (`6.69s`)**. *(Note: Docker Desktop engine was stopped during execution, so live `docker compose up --build` and external cloud deployment remain pending user environment.)*
  - Docs: `docs/RET-045_to_RET-047_Deployment_Architecture.md`, `docs/RET-048_to_RET-049_Monitoring_and_Drift.md`.

- **Completed Sprint 9 Final Docs & Handover:**
  - `README.md` — full project overview, verified metrics, architecture, quickstarts, and documentation index.
  - `docs/RET-050_API_Developer_Guide.md`, `docs/RET-051_Technical_and_Maintenance_Guide.md`, `docs/RET-052_Final_Client_Handover.md`.
- **Completed Post-Handover Enhancements (Admin MLOps Console & Local Tooling):**
  - `src/package_registry.py` + `artifacts/models/` (`1.0.0` XGBoost, `1.0.0-logreg`, `1.0.0-rf`) + hot-swap model & threshold endpoints (`/api/v1/admin/models*`), outcome feedback (`/api/v1/admin/predictions/{id}/outcome`), live accuracy/confusion matrix (`/api/v1/admin/performance`), and Alembic `0002_outcome_and_model_registry.py`.
  - React `AdminDashboard.tsx` (protected by runtime `X-Admin-Key` login gate via BFF Bearer pass-through, zero secrets in browser JS).
  - Windows `setup.bat` & `start.bat` + dev-mode SQLite fallback in `src/api/config.py`.

---

## 5. Project Status Summary

All 10 Sprints (**Sprint 0 through Sprint 9**, tickets `RET-001` through `RET-052`) plus the **Admin MLOps Monitoring & Control Console** are complete and verified (`31/31` pytest cases passing, `tsc && vite build` passing, `docker compose config` valid). Live `docker compose up --build -d` and external cloud hosting remain ready for execution once Docker Desktop Engine and target cloud credentials are active.

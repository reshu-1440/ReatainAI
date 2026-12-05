# RetainAI — Experiment Tracking Documentation (`RET-023`)

**Document ID:** `RET-023` | **Sprint:** 3 | **Tool:** MLflow `3.18.0` | **Status:** Completed  

## 1. Tracking Configuration

- **Tracking Store:** Local SQLite store (`sqlite:///artifacts/mlflow.db`)
- **Experiment Name:** `RetainAI-Sprint3-Churn` (`11` tracked runs from `RET-017` through `RET-022`)
- **Logged per Run:** `ticket_id` tag, hyperparameters, `train_*` metrics, 5-fold `cv_*` metrics, `val_*` metrics, and full `Pipeline` artifact (`cloudpickle` format so custom `RetainAIFeatureBuilder` + preprocessing travel together).
- **Version-Controlled Summary Artifacts:**
  - `reports/sprint3_experiments.csv`
  - `reports/sprint3_experiments.json`

## 2. Reproducing & Viewing MLflow UI Locally

```powershell
.\.venv\Scripts\mlflow.exe ui --backend-store-uri sqlite:///artifacts/mlflow.db
```

*(Note: `artifacts/mlflow.db`, `mlruns/`, and `artifacts/candidates/` are gitignored to avoid storing large binary tracking databases in Git; running `.\.venv\Scripts\python.exe -m src.train_models` deterministically reproduces all 11 runs using `RANDOM_STATE = 42`.)*

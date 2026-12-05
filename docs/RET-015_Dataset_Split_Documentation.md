# RetainAI — Dataset Split Documentation (`RET-015`)

**Document ID:** `RET-015` | **Sprint:** 2 | **Script:** `src/prepare_data.py` | **Status:** Completed  

## 1. Splitting Strategy & Leakage Prevention

- **Split before preprocessing:** Raw data (`7,043` rows) is split *first*; `SimpleImputer`, `StandardScaler`, and `OneHotEncoder` are fitted **only** on `X_train`.
- **Reproducible Seed:** `RANDOM_STATE = 42`
- **Stratified Proportions (`70% / 15% / 15%`):**

| Split | File Path | Rows | Share | Observed Churn Rate |
|---|---|---:|---:|---:|
| **Train** | `data/processed/train.csv` | `4,930` | `70.00%` | `26.53%` |
| **Validation** | `data/processed/val.csv` | `1,056` | `14.99%` | `26.52%` |
| **Held-out Test** | `data/processed/test.csv` | `1,057` | `15.01%` | `26.58%` |

## 2. Governance Rule

`data/processed/test.csv` remains **strictly untouched** during Sprint 3 model training, cross-validation, and hyperparameter tuning; it is evaluated only in Sprint 4 (`RET-024`).

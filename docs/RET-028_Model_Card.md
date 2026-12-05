# RetainAI Model Card (`RET-028`)

**Model Name:** `RetainAI-XGBoost-Tuned`  
**Model Version:** `1.0.0`  
**Artifact Path:** `artifacts/retainai_model_v1.joblib` (metadata: `artifacts/model_metadata_v1.json`)  
**Status:** Approved for Backend Integration (Sprint 5)  

---

## 1. Model Overview & Architecture

- **Algorithm:** `XGBClassifier` (`n_estimators=200, max_depth=2, learning_rate=0.05, subsample=0.85, colsample_bytree=0.8, min_child_weight=1, scale_pos_weight=1.0, eval_metric="logloss", random_state=42`).
- **Integrated Preprocessing (`Pipeline`):**
  1. `RetainAIFeatureBuilder`: Validates 19 raw input columns, coerces `TotalCharges`, sets `TotalCharges = 0.0` for `tenure == 0`, computes `avg_monthly_spend`, `charge_diff`, and `num_addon_services`.
  2. `ColumnTransformer`: Median imputation + `StandardScaler` on 6 numeric features; most-frequent imputation + `OneHotEncoder(handle_unknown="ignore")` on 16 categorical features (`49` dense output features).
- **Operating Threshold:** `0.11` (`Yes` if `churn_probability >= 0.11`, else `No`), tuned on `val.csv` for 6:1 FN/FP retention cost asymmetry.

## 2. Training & Evaluation Data

- **Source:** IBM Telco Customer Churn (`data/Customer-Churn.csv`, `7,043` rows, `26.54%` churn).
- **Stratified Splits (seed `42`):** `train = 4,930` (`70%`), `val = 1,056` (`15%`), `test = 1,057` (`15%`).

## 3. Verified Performance Summary (`test.csv`, `n = 1,057`)

- **ROC-AUC:** `0.8374` | **PR-AUC:** `0.6628` (vs. `0.2658` no-skill)
- **Calibration:** `Brier = 0.1382`, `ECE = 0.0325`
- **At threshold `0.11`:** `Recall = 0.9181` (`258/281` churners caught), `Precision = 0.4095`, `F1 = 0.5664`, `Accuracy = 0.6263`, `Business Cost = $25,500` (vs. `$84,300` no-action baseline).

## 4. Intended Use & Out-of-Scope Uses

- **Intended Use:** Decision support for telecom retention teams to prioritize outreach and retention offers.
- **Out-of-Scope Uses:** Fully automated account termination, credit scoring, or direct deployment to a live telecom operator without client-data validation and drift monitoring.

## 5. Known Limitations & Clean-Environment Verification

- Misses rare churners on `Two year` contracts (`0/5` in test) and long-tenure/low-charge surprise cancellations lacking behavioral/outage logs.
- Verified clean-subprocess load & inference via `joblib.load("artifacts/retainai_model_v1.joblib")` (`exit code 0`, sample probabilities `[0.3287, 0.0991]`, labels `['Yes', 'No']`).

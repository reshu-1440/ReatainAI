# RetainAI — Technical Feasibility Report

**Document ID:** `RET-002`  
**Project:** RetainAI – Customer Retention Intelligence Platform  
**Version:** 1.0  
**Status:** Approved / Completed (Sprint 0 – Phase 1)  

---

## 1. Feasibility Summary

| Dimension | Assessment | Evidence & Notes |
|---|---|---|
| **ML / Data Feasibility** | **Feasible** | The problem maps cleanly to supervised binary classification on structured tabular data (`7,043` labeled customer rows, `21` columns, `~26.5%` positive `Churn` rate). |
| **Engineering / Serving Feasibility** | **Feasible** | Tabular scikit-learn / gradient boosting models are lightweight in memory and fast at inference (`<50 ms` per request locally), making REST API serving via FastAPI + Docker straightforward. |
| **Operational / Business Feasibility** | **Feasible with Caveats** | Outputting calibrated churn probabilities aligns with retention team workflows, provided stakeholders understand the limitations of training on a small historical public dataset. |

---

## 2. ML Problem Framing

- **Task Type:** Supervised Binary Classification (`Churn = Yes` vs. `No`), plus probability estimation (`predict_proba()`).
- **Data Modality:** Structured tabular data (mix of numerical features like `tenure`, `MonthlyCharges`, `TotalCharges` and categorical service/contract attributes).
- **Why not Unsupervised Learning?** Historical records already contain the ground-truth `Churn` label, so supervised learning can directly optimize predictive accuracy and ranking of churners.

---

## 3. Candidate Algorithm Comparison

Per engineering policy, **no algorithm is selected before running controlled experiments against a baseline**. All candidates will be evaluated on the exact same train/validation split using business-aligned metrics.

| Algorithm | How It Works | Strengths | Weaknesses | Scaling / Encoding Needs | Preliminary Role |
|---|---|---|---|---|---|
| **Dummy Classifier** (Baseline) | Always predicts the majority class (`No`) or stratified random | Establishes the minimum performance floor; zero complexity | Learns nothing from features; 0% Recall on churners (majority strategy) | Minimal | **Mandatory floor baseline** (`RET-017`) |
| **Logistic Regression** | Computes a weighted linear sum of features and passes it through a sigmoid function to output probability | Fast, highly interpretable coefficients, low overfitting risk, naturally reasonable probabilities | Assumes linear log-odds relationships; misses complex non-linear feature interactions without manual engineering | **Requires numerical scaling** + one-hot encoding | **Primary ML baseline** (`RET-018`) |
| **Decision Tree** | Learns sequential `if/else` threshold splits on features to separate classes | Captures non-linear interactions; easy to visualize; scale-invariant | **Overfits easily** if depth is unconstrained; high variance; coarse probabilities | One-hot encoding; no numerical scaling needed | **Interpretability / non-linear check** (`RET-019`) |
| **Random Forest** | Bagging ensemble: trains many Decision Trees on bootstrap row/feature subsets and averages predictions | Much lower variance than a single tree; handles non-linearities and outliers well | Larger artifact size, slower than Logistic Regression, less directly interpretable, may need probability calibration | One-hot encoding; no numerical scaling needed | **Strong ensemble candidate** (`RET-020`) |
| **XGBoost / Gradient Boosting** | Boosting ensemble: builds trees sequentially where each tree corrects errors of prior trees | Often achieves top ranking performance (ROC-AUC / PR-AUC) on tabular data; supports regularization | More hyperparameters to tune; risk of overfitting a 7,043-row dataset; adds extra package dependency (`xgboost`) | One-hot encoding; no numerical scaling needed | **High-performance candidate if justified** (`RET-021`) |

### Approaches Considered and Rejected (for v1)
- **Deep Neural Networks (MLP / TabNet):** Rejected for v1. On small structured tabular datasets (`7,043` rows), neural networks require heavier tuning, lack straightforward interpretability, and rarely outperform well-tuned linear/tree models.

---

## 4. Deployment & Infrastructure Feasibility

| Layer | Candidate Options | Preliminary Assessment |
|---|---|---|
| **ML Pipeline & Serialization** | `scikit-learn` `Pipeline` + `ColumnTransformer` (`joblib`) | Ensures identical preprocessing during training and API inference, preventing train/serve skew. |
| **Backend API** | FastAPI + Pydantic (vs. Flask / Django) | FastAPI provides automatic OpenAPI docs, strict Pydantic input validation, and clean async Python performance. |
| **Database** | PostgreSQL (vs. SQLite) | PostgreSQL supports concurrent API requests, relational integrity (clients, hashed API keys, prediction logs), and production cloud hosting. |
| **Frontend** | Streamlit vs. React | Will be formally decided in Phase 8 based on UI control vs. development speed. |
| **Packaging & Hosting** | Docker container on cloud PaaS/VM | Reproducible environment independent of local Windows/Linux setups (`NFR-10`). |

---

## 5. Key Technical Risks & Mitigations

1. **Class Imbalance (`~73.5% No` vs. `~26.5% Yes`):**
   - *Risk:* Models chasing accuracy can ignore churners.
   - *Mitigation:* Use stratified splitting, evaluate PR-AUC / ROC-AUC / Recall / F1, and test class weighting + threshold tuning.
2. **Data Leakage:**
   - *Risk:* Fitting encoders, scalers, or imputers on the full dataset leaks test-set statistics into training.
   - *Mitigation:* Split data first (`RET-015`), then fit all transformations strictly inside a `scikit-learn` `Pipeline` on training folds only.
3. **Hidden Data Quality Defects (`TotalCharges` blanks):**
   - *Risk:* `TotalCharges` contains 11 blank/whitespace strings causing string-type coercion failures.
   - *Mitigation:* Investigate root cause in Sprint 1 (`RET-007`) before deciding treatment.
4. **Uncalibrated Probabilities:**
   - *Risk:* Tree ensembles often push `predict_proba()` away from true empirical frequencies.
   - *Mitigation:* Run calibration curves and Brier score checks in Phase 5 (`RET-025`).

---

## 6. Preliminary Technical Recommendation

1. Proceed to **Dataset Investigation (`RET-003`)**, **ML Problem Formulation (`RET-004`)**, and **High-Level Architecture (`RET-005`)** to complete Sprint 0.
2. Shortlist **Logistic Regression, Decision Tree, Random Forest, and XGBoost** (benchmarked against a **Dummy Classifier**) for Sprint 3 experimentation.
3. Defer final model selection until cross-validation, held-out test metrics, probability calibration, and operational complexity are compared with evidence.

---

## 7. Acceptance Criteria (`RET-002`)

- [x] At least three candidate ML approaches are investigated (four candidates + rejected deep learning documented).
- [x] Advantages, disadvantages, and preprocessing implications are documented.
- [x] Deployment feasibility and technical risks are identified.
- [x] A preliminary evidence-based recommendation is submitted.
- [x] PO / Technical Lead sign-off recorded after learner review.

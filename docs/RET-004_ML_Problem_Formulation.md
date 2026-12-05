# RetainAI — ML Problem Formulation (`RET-004`)

**Document ID:** `RET-004`  
**Project:** RetainAI – Customer Retention Intelligence Platform  
**Status:** Approved / Completed (Sprint 0)  

---

## 1. Formal Machine Learning Definition

- **Learning Paradigm:** **Supervised Learning** — the model learns a mapping $f(X) \rightarrow \hat{y}$ from historical labeled examples $(X_i, y_i)$.
- **Task Type:** **Binary Classification** — each customer belongs to one of two mutually exclusive classes:
  - Positive class ($y = 1$): `Churn = Yes` (customer discontinued service)
  - Negative class ($y = 0$): `Churn = No` (customer retained)
- **Output Contract:**
  1. **Predicted Probability Score:** $\hat{p} = P(y = 1 \mid X) \in [0, 1]$
  2. **Predicted Class Label:** $\hat{y} = \text{Yes}$ if $\hat{p} \ge \tau$, else $\text{No}$ (where $\tau$ is an operating decision threshold, not blindly assumed to be `0.50`).

---

## 2. Feature Space ($X$) vs. Target ($y$)

- **Target ($y$):** `Churn` (`Yes` $\rightarrow$ `1`, `No` $\rightarrow$ `0`).
- **Excluded Identifier:** `customerID` (unique per row; excluded from $X$ to prevent memorization and because IDs carry no causal signal at inference time).
- **Candidate Feature Set ($X$ — 19 columns):**
  - *Demographic / Household:* `gender`, `SeniorCitizen`, `Partner`, `Dependents`
  - *Account Tenure & Contract:* `tenure`, `Contract`, `PaperlessBilling`, `PaymentMethod`
  - *Subscribed Services:* `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`
  - *Billing:* `MonthlyCharges`, `TotalCharges`
  *(Final inclusion/exclusion of every feature will be formally verified during Sprint 1 `RET-011`.)*

---

## 3. Class Imbalance Analysis

From our verified inspection of `data/Customer-Churn.csv`:
- `Churn = No`: **5,174** (`73.46%`)
- `Churn = Yes`: **1,869** (`26.54%`)

**Why this matters:**
A trivial model that ignores all customer features and *always* predicts `No` achieves **73.46% accuracy** while catching **0% of actual churners** (`Recall = 0.00`). Therefore, raw accuracy is misleading on imbalanced churn data and **must never be used as our primary selection metric**.

---

## 4. Candidate Evaluation Metrics & Justification

Because **missing an actual churner (False Negative)** generally costs the business far more than **contacting a loyal customer (False Positive)**, we evaluate models across multiple complementary metrics:

| Metric | What It Measures | Why RetainAI Needs It |
|---|---|---|
| **Confusion Matrix** | Exact counts of `TP`, `FP`, `TN`, `FN` | Shows real retention workload (`TP + FP`) vs. missed churners (`FN`). |
| **Recall (Sensitivity)** | $\frac{TP}{TP + FN}$ — share of actual churners caught | **Primary business protection metric:** directly measures how many at-risk customers we catch. |
| **Precision** | $\frac{TP}{TP + FP}$ — share of flagged customers who actually churn | Controls wasted retention budget and outreach fatigue. |
| **F1-Score** | Harmonic mean of Precision and Recall | Summarizes the trade-off when balancing missed churners vs. wasted offers. |
| **ROC-AUC** | Ability to rank a random churner higher than a random non-churner across all thresholds | Threshold-independent ranking quality. |
| **PR-AUC (Average Precision)** | Precision-Recall trade-off across thresholds | Often more informative than ROC-AUC on imbalanced datasets because it focuses on the minority (`Churn = Yes`) class. |
| **Calibration / Brier Score** | Whether predicted probabilities match real observed churn rates (e.g., among customers scored `0.80`, ~80% actually churn) | Required before presenting `churn_probability` as a reliable risk estimate (`NFR` / PO policy). |

---

## 5. What `churn_probability` Means (and Calibration Warning)

- Calling `model.predict_proba(X)` returns a number between `0.0` and `1.0`.
- **Critical engineering rule:** That raw number is **not automatically a true real-world probability**. Tree ensembles (Random Forest, XGBoost) and imbalanced training weights (`class_weight="balanced"`) distort predicted probabilities.
- **Verification plan:** During Phase 5 (`RET-025`), we will plot calibration curves, inspect the Brier score, and apply calibration (e.g., Platt scaling / isotonic regression) if needed, and separately tune the classification threshold $\tau$ on validation data using business costs.

---

## 6. Acceptance Criteria (`RET-004`)

- [x] Supervised binary classification problem is formally defined.
- [x] Features ($X$), excluded identifier (`customerID`), and target ($y$) are explicitly separated.
- [x] Class imbalance (`73.46%` vs `26.54%`) and its impact on accuracy are documented.
- [x] Candidate evaluation metrics and probability calibration rules are justified.
- [x] PO / Technical Lead sign-off recorded after learner review.

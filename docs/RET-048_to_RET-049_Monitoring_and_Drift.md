# RetainAI — API Observability & ML Model Monitoring (`RET-048` / `RET-049`)

**Document IDs:** `RET-048`, `RET-049` | **Sprint:** 8 | **Implementation:** `src/monitoring/drift.py`, `/api/v1/metrics`, `/api/v1/admin/drift-report` | **Status:** Completed  

---

## 1. API & Infrastructure Monitoring (`RET-048`)

- **`GET /api/v1/metrics`** exposes Prometheus-compatible counters and gauges:
  - `retainai_http_requests_total`
  - `retainai_http_errors_total`
  - `retainai_predictions_total`
  - `retainai_predicted_churn_positive_total`
  - `retainai_prediction_latency_ms_avg`
  - `retainai_model_loaded`
- **Alerting Thresholds (Recommended):**
  - Availability: `retainai_model_loaded == 0` or `/api/v1/health != 200` $\rightarrow$ **Critical alert**
  - Error rate: `5xx / total_requests > 2%` over 5 minutes $\rightarrow$ **High alert**
  - Latency: `p95 > 250 ms` sustained over 10 minutes $\rightarrow$ **Warning alert**

---

## 2. Drift Monitoring vs. Actual Model Performance (`RET-049`)

A common production ML mistake is confusing **drift monitoring** with **performance monitoring**:

| Concept | What It Measures | When Available? | RetainAI Implementation |
|---|---|---|---|
| **Data Drift (Covariate Shift)** | Whether incoming customer inputs (`tenure`, `MonthlyCharges`, `TotalCharges`, `Contract`, `InternetService`) differ from training data (`artifacts/reference_profile_v1.json`) | **Immediately** (no labels needed) | **PSI** (`<0.10` OK, `0.10–0.25` Warning, `>=0.25` Alert) + category proportion shifts via `GET /api/v1/admin/drift-report` |
| **Prediction Drift** | Whether flagged `Churn=Yes` share or mean predicted probability shifts away from baseline (`59.86%` at `0.11` threshold on `train`) | **Immediately** | Tracked in `prediction_drift` inside `/api/v1/admin/drift-report` |
| **Actual Model Performance (Concept Drift)** | Real-world `Recall`, `Precision`, `ROC-AUC`, `Brier score`, `ECE` | **Delayed** (requires waiting 30–60 days to observe whether customers actually churned) | Joined offline once monthly billing/cancellation ground-truth labels arrive |

## 3. Defined Retraining Triggers

Retraining + PO re-approval (`RET-027`) is triggered when **any** of the following holds (with `>= 30` live samples):
1. Numeric feature `PSI >= 0.25` or categorical share shift `>= 20%` sustained over a weekly window.
2. Live flagged churn rate shifts `>= 15` percentage points from baseline.
3. Delayed ground-truth evaluation shows `ROC-AUC < 0.78`, `Recall@threshold < 0.80`, or `ECE > 0.08`.

# RetainAI — Feature Engineering Report (`RET-013`)

**Document ID:** `RET-013` | **Sprint:** 2 | **Implementation:** `RetainAIFeatureBuilder` in `src/preprocessing.py` | **Status:** Completed  

## 1. Engineered Features (Zero Leakage, Row-Wise Only)

All engineered features depend strictly on a single customer's 19 raw inputs (no cross-row averages or future target information):

| Engineered Feature | Formula | Business & ML Reasoning |
|---|---|---|
| `avg_monthly_spend` | `TotalCharges / tenure` if `tenure > 0`, else `MonthlyCharges` | Captures the subscriber's historical average monthly spend (safe against divide-by-zero when `tenure == 0`). |
| `charge_diff` | `MonthlyCharges - avg_monthly_spend` | Highlights whether the customer's current monthly bill is higher than their historical average (detects recent price/plan increases). |
| `num_addon_services` | Count of `"Yes"` across `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies` | Summarizes product stickiness/bundling (`0.0` to `6.0`) into one monotonic signal for linear and tree models. |

## 2. Reproducibility & Inference Parity

Because `RetainAIFeatureBuilder` is the first step inside the scikit-learn `Pipeline`, both training and production API requests automatically compute these exact three features from the 19 raw inputs.

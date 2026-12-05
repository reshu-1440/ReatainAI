# RetainAI — Statistical Analysis Report (`RET-008`)

**Document ID:** `RET-008` | **Sprint:** 1 | **Status:** Completed  

## 1. Numerical Feature Summary (`EDA.py` Verified Output)

| Feature | Count | Mean | Median | Std Dev | Min | 25% | 75% | Max | IQR Outliers |
|---|---|---|---|---|---|---|---|---|---|
| `tenure` (months) | `7,043` | `32.37` | `29.00` | `24.56` | `0.00` | `9.00` | `55.00` | `72.00` | `0` |
| `MonthlyCharges` ($) | `7,043` | `64.76` | `70.35` | `30.09` | `18.25` | `35.50` | `89.85` | `118.75` | `0` |
| `TotalCharges` ($ numeric) | `7,032` | `2,283.30` | `1,397.48` | `2,266.77` | `18.80` | `401.45` | `3,794.74` | `8,684.80` | `0` |

## 2. Key Numerical Observations

- **`TotalCharges` right-skew:** Mean (`$2,283.30`) is much higher than median (`$1,397.48`), reflecting long-tenure high-plan subscribers pulling the right tail up.
- **No extreme statistical outliers:** All three continuous/discrete numeric columns fall inside `1.5 × IQR` fences (`0` outliers flagged).
- **Scale difference (`tenure` 0–72 vs. `TotalCharges` 0–8,684):** Confirms why **numerical scaling (`StandardScaler`)** will be required for linear models like Logistic Regression in Sprint 2.

## 3. Binary Flag & Key Categorical Frequencies

- **`SeniorCitizen` (`0/1` flag):** `0` (Non-Senior) = `5,901` (`83.79%`); `1` (Senior) = `1,142` (`16.21%`).
- **`Contract`:** `Month-to-month` (`55.02%`), `Two year` (`24.07%`), `One year` (`20.91%`).
- **`InternetService`:** `Fiber optic` (`43.96%`), `DSL` (`34.37%`), `No` (`21.67%`).
- **`PaymentMethod`:** `Electronic check` (`33.58%`), `Mailed check` (`22.89%`), `Bank transfer (automatic)` (`21.92%`), `Credit card (automatic)` (`21.61%`).
- **`PaperlessBilling`:** `Yes` (`59.22%`), `No` (`40.78%`).
- **`Partner` / `Dependents`:** `Partner` (`51.70% No / 48.30% Yes`), `Dependents` (`70.04% No / 29.96% Yes`).

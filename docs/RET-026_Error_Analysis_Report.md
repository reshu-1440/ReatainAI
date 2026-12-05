# RetainAI — Error Analysis Report (`RET-026`)

**Document ID:** `RET-026` | **Sprint:** 4 | **Evaluated on:** `test.csv` (`n = 1,057`, `threshold = 0.11`) | **Status:** Completed  

## 1. Error Profiles (Mean `tenure` & `MonthlyCharges`)

| Outcome | Count | Mean `tenure` (mo) | Mean `MonthlyCharges` ($) | Interpretation |
|---|---:|---:|---:|---|
| `TP` (Caught Churners) | `258` | `15.63` | `$72.78` | Classic early-tenure, higher-bill churners. |
| `TN` (Correct Loyal) | `404` | `48.77` | `$51.97` | Long-tenure, moderate-bill loyal subscribers. |
| `FP` (False Alarms) | `372` | `26.74` | `$69.41` | Medium-tenure, higher-bill users who stayed despite risk profile. |
| `FN` (Missed Churners) | `23` | `35.09` | `$54.15` | **Blind spot:** Longer-tenure, moderate-bill customers who still churned. |

## 2. Segment Breakdown & Fairness Check (`test.csv`)

- **`Contract`:** `Month-to-month` Recall = `97.12%` (`7` FN, `304` FP); `One year` Recall = `66.67%` (`11` FN); **`Two year` Recall = `0.00%`** (`5/5` actual churners missed because `Two year` churn rate is only `1.95%` and probabilities stay below `0.11`).
- **`Tenure Bucket`:** `0–12m` Recall = `95.95%`; `13–24m` Recall = `94.44%`; `25–48m` Recall = `84.91%`; `49–72m` Recall = `76.92%`.
- **`InternetService`:** `Fiber optic` Recall = `97.27%`; `DSL` Recall = `87.84%`; `No internet` Recall = `62.50%`.
- **`gender` Parity Check:** `Female` Recall = `91.84%` (`Precision = 42.59%`); `Male` Recall = `91.79%` (`Precision = 39.30%`) — balanced sensitivity across genders.

## 3. Limitations & Mitigations

1. **Snapshot blindness:** Missing `23` long-tenure/moderate-bill churners (`FN`) occurs because the dataset lacks support-ticket spikes, call drops, or competitor pricing changes. *Mitigation:* Add behavioral/usage telemetry in future client iterations.
2. **High FP volume on Month-to-month / Fiber optic:** At `0.11`, `304` of `372` FPs come from `Month-to-month` accounts. *Mitigation:* Expose probability scores alongside the label so retention teams reserve expensive offers for highest-probability (`>= 0.50`) customers and use low-cost nudges for medium risk (`0.11–0.49`).

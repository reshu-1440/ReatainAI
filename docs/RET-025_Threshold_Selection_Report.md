# RetainAI — Threshold Selection & Probability Calibration Report (`RET-025`)

**Document ID:** `RET-025` | **Sprint:** 4 | **Dataset Used:** `val.csv` (`n = 1,056`) | **Status:** Completed  

## 1. Probability Calibration Findings (`val.csv`)

| Candidate | `val_roc_auc` | `val_pr_auc` | `val_brier` (lower better) | `val_ece` (lower better) | Calibration Verdict |
|---|---:|---:|---:|---:|---|
| **`RET-022_XGBoost_Tuned` (Raw)** | **`0.8510`** | **`0.6560`** | **`0.1335`** | **`0.0166`** | **Best calibrated (~1.66% ECE)** |
| `RET-025_XGBoost_SigmoidCalibrated` | `0.8505` | `0.6516` | `0.1348` | `0.0395` | Slightly worse than raw logloss XGBoost |
| `RET-018_LogReg_Default` | `0.8455` | `0.6301` | `0.1366` | `0.0261` | Well calibrated |
| `RET-022_RandomForest_Tuned` (`balanced_subsample`) | `0.8470` | `0.6344` | `0.1616` | **`0.1461`** | **Miscalibrated (+14.6% upward bias)** |

**Lesson verified:** `RandomForest` with `balanced_subsample` pushed predicted probabilities far above true churn rates (`05_calibration_curve.png`). In contrast, shallow `XGBoost` (`max_depth=2`, `scale_pos_weight=1.0`, `logloss`) produced well-calibrated probabilities out of the box (`ECE = 0.0166` on `val`, `0.0325` on `test`).

## 2. Business-Cost Threshold Selection (`val.csv`)

- **Cost Model:** `FN = $300` (missed churner CLV/replacement loss), `FP = $50` (retention outreach/offer cost) — 6:1 asymmetry.
- **Validation Sweep (`0.10` to `0.90`):**
  - At default `0.50`: Recall = `53.21%`, Business Cost = `$42,950`.
  - At optimal **`0.11`**: Recall = `95.71%`, Precision = `41.61%`, Business Cost = **`$22,400`** (cuts cost nearly in half).
- **Operational Note (`06_threshold_business_cost.png`):** Because the validation cost curve stays relatively flat between `0.11` and `~0.25`, retention teams with limited outbound call capacity can increase the threshold (e.g., to `0.25–0.30`) at runtime without major cost impact while reducing false positives.

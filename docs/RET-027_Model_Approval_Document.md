# RetainAI — Model Selection & Approval Document (`RET-027`)

**Document ID:** `RET-027` | **Sprint:** 4 | **Status:** Approved for v1 Deployment  

## 1. Validation-Stage Candidate Comparison

Selection was performed strictly on `train` CV + `val.csv` evidence before unlocking `test.csv`:

| Candidate | `val_roc_auc` | `val_pr_auc` | `val_brier` | `val_ece` | Operational Complexity |
|---|---|---|---|---|---|
| **`RET-022_XGBoost_Tuned`** | **`0.8510`** | **`0.6560`** | **`0.1335`** | **`0.0166`** | Low-Medium (`200` shallow `depth=2` trees inside single `Pipeline`) |
| `RET-025_XGBoost_SigmoidCalibrated` | `0.8505` | `0.6516` | `0.1348` | `0.0395` | Medium (5-fold CV wrapper adds 5× inference models) |
| `RET-022_RandomForest_Tuned` | `0.8470` | `0.6344` | `0.1616` | `0.1461` | Higher memory, poor calibration |
| `RET-018_LogReg_Default` | `0.8455` | `0.6301` | `0.1366` | `0.0261` | Lowest complexity; strong backup baseline |

## 2. Approval Decision

- **Approved Champion (`v1.0.0`):** **`RET-022_XGBoost_Tuned`** with operating threshold **`0.11`**.
- **Evidence:** Highest validation `ROC-AUC` (`0.8510`), highest `PR-AUC` (`0.6560`), lowest `Brier` (`0.1335`), lowest `ECE` (`0.0166`), and clean single-pipeline serving.
- **Transparency Note on Test Set:** On held-out `test.csv`, `XGBoost_Tuned` achieved `PR-AUC = 0.6628`, `ROC-AUC = 0.8374`, `Recall = 91.81%`, while `LogReg_Default` scored `ROC-AUC = 0.8447` (`PR-AUC = 0.6572`). Per anti-overfitting governance, we do **not** reverse validation-based selection after viewing `test.csv`, and we retain `LogReg_Default` as an interpretable fallback benchmark.

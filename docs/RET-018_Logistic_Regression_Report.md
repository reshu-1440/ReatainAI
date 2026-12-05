# RetainAI — Experiment Report 01: Logistic Regression (`RET-018`)

**Document ID:** `RET-018` | **Sprint:** 3 | **Status:** Completed  

## 1. Results Comparison

| Run | `C` | `class_weight` | `train_roc_auc` | `cv_roc_auc` | `val_roc_auc` | `val_pr_auc` | `val_recall` | `val_precision` | `val_f1` |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `RET-018_LogReg_Default` | `1.0` | `None` | `0.8489` | `0.8441` | `0.8455` | `0.6301` | `0.5929` | `0.6510` | `0.6206` |
| `RET-018_LogReg_Balanced` | `1.0` | `"balanced"` | `0.8488` | `0.8439` | `0.8449` | `0.6305` | `0.8107` | `0.5056` | `0.6228` |

## 2. Generalization & Coefficient Insights

- **Generalization:** `train_roc_auc` (`0.8489`) and `val_roc_auc` (`0.8455`) are nearly identical—almost zero overfitting.
- **Class Weight Impact:** `class_weight="balanced"` keeps ranking (`ROC-AUC`) unchanged (`~0.845`) while shifting the `0.50` decision boundary to boost Recall from `59.3%` to `81.1%` (at the cost of lowering Precision from `65.1%` to `50.6%`).
- **Top Positive Churn Drivers (standardized log-odds):** `TotalCharges` (`+0.6223`), `Contract_Month-to-month` (`+0.5864`), `InternetService_Fiber optic` (`+0.5484`), `OnlineSecurity_No` (`+0.1980`), `PaymentMethod_Electronic check` (`+0.1944`).
- **Top Retention Drivers:** `tenure` (`-1.3044`), `Contract_Two year` (`-0.7335`), `InternetService_DSL` (`-0.5799`), `PaperlessBilling_No` (`-0.3517`).

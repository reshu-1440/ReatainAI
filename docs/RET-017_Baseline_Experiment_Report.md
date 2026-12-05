# RetainAI — Baseline Experiment Report (`RET-017`)

**Document ID:** `RET-017` | **Sprint:** 3 | **Code:** `src/train_models.py` (`model.py`) | **Status:** Completed  

## 1. Why a Dummy Baseline Is Mandatory

Before trusting any ML algorithm, we must measure how well a **zero-intelligence** baseline performs. Otherwise, a `73.5%` accuracy model might fool stakeholders into thinking it learned real churn patterns.

## 2. Verified Baseline Results (`train` 5-fold CV & `val`)

| Run | Strategy | `val_accuracy` | `val_precision` | `val_recall` | `val_f1` | `val_roc_auc` | `val_pr_auc` |
|---|---|---:|---:|---:|---:|---:|---:|
| `RET-017_Dummy_MostFrequent` | Always predict `No` | `0.7348` | `0.0000` | `0.0000` | `0.0000` | `0.5000` | `0.2652` |
| `RET-017_Dummy_Stratified` | Random by class prior | `0.6080` | `0.2590` | `0.2571` | `0.2581` | `0.4958` | `0.2636` |

**Takeaway:** Any useful RetainAI model must substantially beat `ROC-AUC = 0.50` and `PR-AUC = 0.265`, and must actually detect churners (`Recall > 0`).

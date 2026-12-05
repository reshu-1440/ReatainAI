# RetainAI — Comprehensive Model Evaluation Report (`RET-024`)

**Document ID:** `RET-024` | **Sprint:** 4 | **Script:** `src/evaluate_model.py` | **Status:** Completed  

## 1. Held-Out Test Set Evaluation (`data/processed/test.csv`, `n = 1,057`)

`test.csv` remained strictly untouched until final evaluation of our validation-selected champion (`RET-022_XGBoost_Tuned`, version `1.0.0`).

| Model & Operating Point | Threshold | Accuracy | Precision | Recall | Specificity | F1 | ROC-AUC | PR-AUC | Brier | Business Cost ($) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Dummy (`most_frequent`)** | `0.50` | `0.7342` | `0.0000` | `0.0000` | `1.0000` | `0.0000` | `0.5000` | `0.2658` | `0.2658` | `$84,300` |
| **Champion XGBoost @ Default** | `0.50` | `0.7900` | `0.6497` | `0.4555` | `0.9111` | `0.5356` | `0.8374` | `0.6628` | `0.1382` | `$49,350` |
| **Champion XGBoost @ Cost-Opt** | **`0.11`** | `0.6263` | `0.4095` | **`0.9181`** | `0.5206` | `0.5664` | **`0.8374`** | **`0.6628`** | **`0.1382`** | **`$25,500`** |
| **LogReg Default (Reference)** | `0.16` | `0.6793` | `0.4489` | `0.9075` | `0.5966` | `0.6007` | `0.8447` | `0.6572` | `0.1362` | `$23,450` |

## 2. Confusion Matrix (`Champion @ threshold = 0.11`)

| | Predicted `No` | Predicted `Yes` |
|---|---:|---:|
| **Actual `No` (`776`)** | `TN = 404` | `FP = 372` |
| **Actual `Yes` (`281`)** | `FN = 23` | `TP = 258` |

## 3. Why Accuracy Alone Would Have Misled Us

- At threshold `0.50`, accuracy looks high (`79.00%`), yet the model misses **153 out of 281 churners** (`Recall = 45.55%`), costing `$49,350`.
- At the validation-optimized threshold `0.11`, accuracy drops to `62.63%` due to extra outreach (`372` FPs), **but the model catches 258 of 281 churners (`91.81%` Recall)** and cuts expected business cost by **69.8%** compared to doing nothing (`$84,300` $\rightarrow$ `$25,500`)!
- Visual artifacts: `reports/figures/07_test_evaluation_curves.png`.

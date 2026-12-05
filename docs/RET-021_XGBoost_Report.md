# RetainAI — Experiment Report 04: Gradient Boosting / XGBoost (`RET-021`)

**Document ID:** `RET-021` | **Sprint:** 3 | **Status:** Completed  

## 1. Base XGBoost Results (`n_estimators=200, max_depth=4, learning_rate=0.05`)

- `train_roc_auc`: `0.9088` | `cv_roc_auc`: `0.8435` | `val_roc_auc`: `0.8473` | `val_pr_auc`: `0.6459`
- At default threshold `0.50`: `val_recall = 0.5286`, `val_precision = 0.6491`, `val_f1 = 0.5827`.

## 2. Trade-off Analysis

- Base XGBoost (`max_depth=4`) achieved the highest `val_pr_auc` (`0.6459`) among untuned models, but showed noticeable overfitting (`train_roc_auc = 0.9088` vs `cv_roc_auc = 0.8435`).
- Justified proceeding to `RET-022` hyperparameter tuning to constrain tree depth and learning rate.

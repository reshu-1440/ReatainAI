# RetainAI — Hyperparameter Tuning Report (`RET-022`)

**Document ID:** `RET-022` | **Sprint:** 3 | **Method:** `RandomizedSearchCV` (5-fold Stratified CV on `train.csv` only, scoring=`roc_auc`) | **Status:** Completed  

## 1. Tuned Candidate Comparison (Held-out `test.csv` Untouched)

| Model | Selected Hyperparameters | `train_roc_auc` | `cv_roc_auc` | `val_roc_auc` | `val_pr_auc` | `val_recall` (@0.5) | `val_precision` (@0.5) |
|---|---|---:|---:|---:|---:|---:|---:|
| `RET-022_LogReg_Tuned` | `C=10.0, class_weight=None` | `0.8491` | `0.8443` | `0.8454` | `0.6285` | `0.5929` | `0.6484` |
| `RET-022_RandomForest_Tuned` | `n_estimators=150, max_depth=12, min_samples_leaf=20, max_features='sqrt', class_weight='balanced_subsample'` | `0.8867` | `0.8471` | `0.8470` | `0.6344` | `0.8321` | `0.5283` |
| `RET-022_XGBoost_Tuned` | `n_estimators=200, max_depth=2, learning_rate=0.05, subsample=0.85, colsample_bytree=0.8, min_child_weight=1, scale_pos_weight=1.0` | `0.8661` | **`0.8481`** | **`0.8510`** | **`0.6560`** | `0.5321` | `0.6712` |

## 2. Key Tuning Insight

Reducing XGBoost `max_depth` from `4` down to `2` cut training overfitting (`0.9088` $\rightarrow$ `0.8661`) while achieving the highest validation ranking quality (`val_roc_auc = 0.8510`, `val_pr_auc = 0.6560`). Final champion selection is deferred to Sprint 4 after probability calibration, threshold optimization, and held-out test evaluation.

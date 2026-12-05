# RetainAI — Experiment Report 02: Decision Tree (`RET-019`)

**Document ID:** `RET-019` | **Sprint:** 3 | **Status:** Completed  

## 1. Overfitting Investigation (`max_depth=None` vs `max_depth=5`)

| Run | Params | `train_roc_auc` | `cv_roc_auc` | `val_roc_auc` | `val_pr_auc` | `val_f1` |
|---|---|---:|---:|---:|---:|---:|
| `RET-019_DecisionTree_Unconstrained` | `max_depth=None, min_samples_leaf=1` | **`1.0000`** | `0.6576` | **`0.6318`** | `0.3526` | `0.4618` |
| `RET-019_DecisionTree_Depth5` | `max_depth=5, min_samples_leaf=20` | `0.8529` | `0.8211` | `0.8355` | `0.6223` | `0.6138` |

## 2. Engineering Conclusion

- An unconstrained Decision Tree memorized every training row (`train_roc_auc = 1.0000`) and collapsed on validation (`0.6318`).
- Constraining `max_depth=5` and `min_samples_leaf=20` eliminated severe overfitting and lifted `val_roc_auc` by **+0.2037** (`0.8355`), though it still trails Logistic Regression (`0.8455`).

# RetainAI — Experiment Report 03: Random Forest (`RET-020`)

**Document ID:** `RET-020` | **Sprint:** 3 | **Status:** Completed  

## 1. Ensemble Performance (`200` Trees, `max_depth=8`, `min_samples_leaf=10`)

- `train_roc_auc`: `0.8938` | `cv_roc_auc`: `0.8470` | `val_roc_auc`: `0.8480` | `val_pr_auc`: `0.6434`
- At default threshold `0.50`: `val_recall = 0.5179`, `val_precision = 0.6591`, `val_f1 = 0.5800`.

## 2. Top Feature Importances (Impurity-Based)

1. `cat__Contract_Month-to-month` (`0.1590`)
2. `num__tenure` (`0.1193`)
3. `num__TotalCharges` (`0.0914`)
4. `cat__OnlineSecurity_No` (`0.0629`)
5. `cat__TechSupport_No` (`0.0568`)
6. `num__MonthlyCharges` (`0.0490`)
7. `cat__InternetService_Fiber optic` (`0.0479`)
8. `cat__PaymentMethod_Electronic check` (`0.0459`)
9. `num__avg_monthly_spend` (`0.0456` — engineered in `RET-013`)

**Trade-off:** Outperforms single Decision Tree (`0.8480` vs `0.8355` ROC-AUC) and edges out Logistic Regression (`0.8455`), at the cost of a larger model artifact and higher train/val gap (`0.8938` vs `0.8480`).

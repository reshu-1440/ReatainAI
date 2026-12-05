# RetainAI — Preprocessing Specification (`RET-014`)

**Document ID:** `RET-014` | **Sprint:** 2 | **Implementation:** `build_preprocessing_pipeline()` in `src/preprocessing.py` | **Status:** Completed  

## 1. Feature Transformations

| Feature Group | Columns | Pipeline Steps | Rationale |
|---|---|---|---|
| **Numerical (`6`)** | `tenure`, `MonthlyCharges`, `TotalCharges`, `avg_monthly_spend`, `charge_diff`, `num_addon_services` | `SimpleImputer(strategy="median")` $\rightarrow$ `StandardScaler()` | Handles unexpected numeric missing values without leakage; `StandardScaler` puts `tenure` (`0–72`) and `TotalCharges` (`0–8,684`) on unit variance for Logistic Regression. |
| **Categorical (`16`)** | `gender`, `SeniorCitizen`, `Partner`, `Dependents`, `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, `PaperlessBilling`, `PaymentMethod` | `SimpleImputer(strategy="most_frequent")` $\rightarrow$ `OneHotEncoder(handle_unknown="ignore", sparse_output=False)` | Converts nominal categories without inventing false numeric order; `handle_unknown="ignore"` prevents inference crashes on unseen categories. |

## 2. Output Dimensions

After `fit_transform(X_train)`, the `ColumnTransformer` produces **49 dense numerical features** (`6` scaled numeric + `43` one-hot encoded categorical indicators).

# RetainAI — Data Cleaning Report (`RET-012`)

**Document ID:** `RET-012` | **Sprint:** 2 | **Implementation:** `src/preprocessing.py` (`clean_customer_features`) | **Status:** Completed  

## 1. Cleaning Rules Applied

1. **Raw Dataset Preserved:** `data/Customer-Churn.csv` remains completely unmodified on disk.
2. **Column Selection & Schema Guard:** Enforces presence of the 19 approved prediction-time columns (`RAW_FEATURE_COLUMNS`), raising `ValueError` if any required column is missing.
3. **`TotalCharges` Numeric Coercion:** Converts `TotalCharges` from string to `float64` using `pd.to_numeric(..., errors="coerce")`.
4. **Domain-Rule Missing Treatment (`RET-007`):** Where `tenure == 0` and `TotalCharges` is `NaN`, sets `TotalCharges = 0.0` (verified on all 11 blank rows). Any unexpected `NaN` when `tenure > 0` is left for the training-fitted `SimpleImputer(strategy="median")` inside the `Pipeline` to avoid leakage.
5. **`SeniorCitizen` Standardization:** Cast to string (`"0"` / `"1"`) so it is handled uniformly as a categorical flag rather than a continuous number.

## 2. Verification

Executed `.venv\Scripts\python.exe -m src.prepare_data`: `0` `NaN`s remain in `train` (`4,930`), `val` (`1,056`), and `test` (`1,057`), and a synthetic blank `TotalCharges` + `tenure=0` inference record transforms with `0` `NaN`s.

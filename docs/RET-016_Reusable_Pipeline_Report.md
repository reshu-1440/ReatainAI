# RetainAI — Reusable Preprocessing Pipeline Report (`RET-016`)

**Document ID:** `RET-016` | **Sprint:** 2 | **Artifact:** `artifacts/preprocessor.joblib` | **Status:** Completed  

## 1. Pipeline Architecture

`build_preprocessing_pipeline()` chains:
1. `feature_builder`: `RetainAIFeatureBuilder` (cleaning + 3 row-level engineered features)
2. `column_transformer`: `ColumnTransformer` (numeric `SimpleImputer + StandardScaler`, categorical `SimpleImputer + OneHotEncoder`)

## 2. Verification Results (`.venv\Scripts\python.exe -m src.prepare_data`)

- `X_train` transformed shape: `(4930, 49)` | `0` NaNs
- `X_val` transformed shape: `(1056, 49)` | `0` NaNs
- `X_test` transformed shape: `(1057, 49)` | `0` NaNs
- **Edge-case inference test:** Input with unseen `"Contract": "Five year"`, `tenure = 0`, and `TotalCharges = " "` transformed cleanly to shape `(1, 49)` with `0` NaNs.
- **Serialization test:** Saved to `artifacts/preprocessor.joblib`, reloaded via `joblib.load()`, and verified `np.allclose` parity on validation samples.

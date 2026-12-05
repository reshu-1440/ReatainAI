# RetainAI — Data Validation Report (`RET-006`)

**Document ID:** `RET-006`  
**Sprint:** Sprint 1 – Data Understanding & EDA  
**Script Verified:** `EDA.py` (executed via `.venv\Scripts\python.exe EDA.py`, exit code `0`)  
**Status:** Completed  

---

## 1. Dimensions & Schema Verification

- **Source File:** `data/Customer-Churn.csv`
- **Verified Shape:** `7,043` rows × `21` columns (`1.1 MB` in memory)
- **Dtype Breakdown:**
  - `int64` (`2`): `SeniorCitizen`, `tenure`
  - `float64` (`1`): `MonthlyCharges`
  - `str` (`18`): `customerID`, `gender`, `Partner`, `Dependents`, `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, `PaperlessBilling`, `PaymentMethod`, `TotalCharges`, `Churn`

---

## 2. Duplicate & Identifier Analysis

| Check | Observed Result | Verdict |
|---|---|---|
| Exact duplicate rows (`df.duplicated().sum()`) | `0` | Pass |
| Unique `customerID` count (`nunique()`) | `7,043` | Pass (100% unique) |
| Duplicate `customerID` count | `0` | Pass |

---

## 3. Target & Categorical Value Validation

- **Target (`Churn`) Value Counts (`dropna=False`):**
  - `No`: `5,174` (`73.46%`)
  - `Yes`: `1,869` (`26.54%`)
  - `NaN`: `0`
- **Categorical / Binary Columns Checked:** All 18 non-continuous, non-ID columns (`gender`, `SeniorCitizen`, `Partner`, `Dependents`, `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, `PaperlessBilling`, `PaymentMethod`, `Churn`) contain clean, expected categories with no trailing spaces, typos, or unexpected values.
- **Note on `SeniorCitizen`:** Valid values are `[0, 1]` (`mean = 0.162147`, ~16.2% senior citizens). Represents a binary category stored as `int64`.

---

## 4. Hidden Missing & Invalid Value Findings

| Check | Result | Finding |
|---|---|---|
| Standard nulls (`df.info()` non-null count) | `7,043` non-null in all 21 columns | `0` explicit `NaN` values |
| Zero-length empty strings (`df == ''`) | `0` in all 21 columns | No `""` values |
| Whitespace-trimmed blanks (`str.strip().eq('')`) | **`11` in `TotalCharges`**, `0` elsewhere | **Issue found:** `TotalCharges` contains 11 whitespace-only strings (`" "`), preventing numeric typing (`str` instead of `float64`). |

---

## 5. Acceptance Criteria Sign-Off (`RET-006`)

- [x] Dataset dimensions verified (`7,043 × 21`).
- [x] Duplicate analysis documented (`0` row duplicates, `0` ID duplicates).
- [x] Invalid values identified (`11` whitespace strings in `TotalCharges`).
- [x] Every column's data type and meaning verified (cross-referenced with `RET-003`).

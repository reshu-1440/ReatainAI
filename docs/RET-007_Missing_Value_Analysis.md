# RetainAI — Missing-Value Analysis (`RET-007`)

**Document ID:** `RET-007` | **Sprint:** 1 | **Status:** Completed  

## 1. Missingness Summary by Column

| Column | Explicit `NaN` | Whitespace Blank (`""` after strip) | Total Missing | % of Rows |
|---|---|---|---|---|
| `TotalCharges` | `0` | `11` | `11` | `0.16%` |
| All other 20 columns | `0` | `0` | `0` | `0.00%` |

Running `pd.to_numeric(df["TotalCharges"], errors="coerce")` produced **exactly 11 `NaN`s**, confirming all remaining `7,032` rows convert cleanly to `float64`.

## 2. Root-Cause Investigation of the 11 Rows

Inspecting the 11 affected rows (`488, 753, 936, 1082, 1340, 3331, 3826, 4380, 5218, 6670, 6754`) revealed:
- **Every single one of the 11 rows has `tenure == 0`** (`0` months with the company).
- Across the entire 7,043-row dataset, `(df["tenure"] == 0).sum() == 11`—a **100% 1-to-1 match**.
- All 11 rows are `One year` or `Two year` contracts with `Churn = No`.

**Business explanation:** Brand-new customers at `tenure = 0` have not completed their first monthly billing cycle yet, so their cumulative `TotalCharges` field was left blank in the source billing export.

## 3. Justified Treatment Decision (for Sprint 2 `RET-012`)

- **Rejected:** Silently dropping the 11 rows (violates data retention policy and removes valid `tenure = 0` customers) or imputing with the dataset mean (`$2,283.30`) / median (`$1,397.48`) (falsely signals that a 0-month customer has already paid thousands of dollars, and leaks dataset statistics if done before splitting).
- **Approved Treatment:** Convert `TotalCharges` to `float64` (`errors="coerce"`), set `TotalCharges = 0.0` where `tenure == 0` (exact domain rule: `0 months × MonthlyCharges = $0`), and keep a median imputer inside the training `Pipeline` as a defensive fallback for any unexpected missing `TotalCharges` when `tenure > 0` at inference time.

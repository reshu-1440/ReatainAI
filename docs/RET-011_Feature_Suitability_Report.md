# RetainAI — Data Leakage & Feature Suitability Report (`RET-011`)

**Document ID:** `RET-011` | **Sprint:** 1 | **Status:** Completed  

## 1. Prediction-Time Availability & Target Leakage Check

Every candidate input feature must be **known before churn occurs** and available when a retention agent fills out the client form:
- **Target (`Churn`):** Ground truth label ($y$). **Must be excluded** from feature matrix $X$ and API inputs.
- **Identifier (`customerID`):** Unique row identifier (`7,043` unique values). **Excluded** from $X$ because IDs do not generalize to unseen customers.
- **No future leakage detected** in the remaining 19 columns: demographic attributes, active contract type, subscribed add-ons, payment method, tenure, monthly charges, and cumulative charges to date are all observable prior to cancellation.

## 2. Feature Classification Matrix (All 21 Columns)

| Column | Decision | Reasoning & Notes |
|---|---|---|
| `customerID` | **Excluded** | Non-predictive identifier; zero generalization value. |
| `Churn` | **Target ($y$)** | Label to predict (`Yes=1`, `No=0`). |
| `gender` | **Approved (Monitor Fairness)** | Available at prediction time; keep for v1 and verify in Error Analysis (`RET-026`) that it adds no unwanted bias. |
| `SeniorCitizen` | **Approved (Binary `0/1`)** | Available at prediction time; treat as binary flag rather than continuous scale. |
| `Partner`, `Dependents` | **Approved** | Household attributes known at onboarding/CRM lookup. |
| `tenure` | **Approved (Numerical)** | Strongest negative correlation with churn (`-0.352`). |
| `PhoneService`, `MultipleLines` | **Approved** | Active service configuration; handle `"No phone service"` cleanly via One-Hot Encoding. |
| `InternetService` | **Approved** | Strong segment signal (`Fiber optic` vs `DSL` vs `No`). |
| `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies` | **Approved** | Service add-ons known at prediction time; note `"No internet service"` structural redundancy with `InternetService`. |
| `Contract`, `PaperlessBilling`, `PaymentMethod` | **Approved** | Strongest billing/commitment signals (`Month-to-month`, `Electronic check`). |
| `MonthlyCharges` | **Approved (Numerical)** | Current monthly rate (`float64`). |
| `TotalCharges` | **Approved (Needs Cleaning)** | Must be coerced from `str` to `float64` and `0.0`-filled for `tenure == 0` (`RET-012`). |

## 3. Formal Input Schema Approval

The **19 approved features** match the initial prediction API schema (`RET-005` / `churn_prediction.pdf` page 54). Sprint 1 data validation is officially complete, clearing the gate to begin **Sprint 2 (Data Preprocessing & Feature Engineering)**.

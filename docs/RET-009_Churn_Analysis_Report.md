# RetainAI — Churn Distribution Analysis (`RET-009`)

**Document ID:** `RET-009` | **Sprint:** 1 | **Status:** Completed  

## 1. Overall Target Distribution & Class Imbalance

- `Churn = No`: **5,174** (`73.46%`)
- `Churn = Yes`: **1,869** (`26.54%`)
- **Imbalance Ratio:** ~`2.77 : 1` (moderate class imbalance).
- **Engineering Impact:** Stratified train/val/test splitting is mandatory so every split preserves the `26.54%` churn rate, and models must be evaluated with Recall, Precision, F1, ROC-AUC, and PR-AUC rather than accuracy alone.

## 2. Churn Rate by Business Segment (`EDA.py` Verified Output)

| Segment Dimension | Category | Customers | Churn Rate |
|---|---|---|---|
| **Contract** | `Month-to-month` | `3,875` | **`42.71%`** |
| | `One year` | `1,473` | `11.27%` |
| | `Two year` | `1,695` | `2.83%` |
| **Tenure Bucket** | `0–12m` | `2,186` | **`47.44%`** |
| | `13–24m` | `1,024` | `28.71%` |
| | `25–48m` | `1,594` | `20.39%` |
| | `49–72m` | `2,239` | `9.51%` |
| **PaymentMethod** | `Electronic check` | `2,365` | **`45.29%`** |
| | `Mailed check` | `1,612` | `19.11%` |
| | `Bank transfer (automatic)` | `1,544` | `16.71%` |
| | `Credit card (automatic)` | `1,522` | `15.24%` |
| **InternetService** | `Fiber optic` | `3,096` | **`41.89%`** |
| | `DSL` | `2,421` | `18.96%` |
| | `No` | `1,526` | `7.40%` |
| **SeniorCitizen** | `1` (Yes) | `1,142` | **`41.68%`** |
| | `0` (No) | `5,901` | `23.61%` |
| **TechSupport** | `No` | `3,473` | **`41.64%`** |
| | `Yes` | `2,044` | `15.17%` |
| | `No internet service` | `1,526` | `7.40%` |
| **OnlineSecurity** | `No` | `3,498` | **`41.77%`** |
| | `Yes` | `2,019` | `14.61%` |
| | `No internet service` | `1,526` | `7.40%` |

# RetainAI — Exploratory Data Analysis (EDA) Report (`RET-010`)

**Document ID:** `RET-010` | **Sprint:** 1 | **Reproducible Code:** `EDA.py` $\rightarrow$ `src/eda_analysis.py` | **Status:** Completed  

## 1. Visual Artifacts Generated

Running `.venv\Scripts\python.exe EDA.py` deterministically regenerates:
1. `reports/figures/01_churn_distribution.png` — Target class imbalance (`73.5%` vs `26.5%`).
2. `reports/figures/02_numeric_distributions_by_churn.png` — Overlapping density histograms for `tenure`, `MonthlyCharges`, and `TotalCharges`.
3. `reports/figures/03_churn_rate_by_segments.png` — Churn rates across `Contract`, `InternetService`, and `PaymentMethod`.
4. `reports/figures/04_numeric_correlation_heatmap.png` — Pearson correlation matrix across numeric columns + `churn_flag`.

## 2. Numeric Correlation Matrix

| Feature | `SeniorCitizen` | `tenure` | `MonthlyCharges` | `TotalCharges_num` | `churn_flag` |
|---|---:|---:|---:|---:|---:|
| `SeniorCitizen` | `1.000` | `0.017` | `0.220` | `0.102` | `0.151` |
| `tenure` | `0.017` | `1.000` | `0.248` | **`0.826`** | **`-0.352`** |
| `MonthlyCharges` | `0.220` | `0.248` | `1.000` | **`0.651`** | `0.193` |
| `TotalCharges_num` | `0.102` | **`0.826`** | **`0.651`** | `1.000` | `-0.199` |
| `churn_flag` | `0.151` | **`-0.352`** | `0.193` | `-0.199` | `1.000` |

## 3. Key EDA Insights (Without Claiming Causation)

1. **Early-tenure vulnerability:** Churners cluster heavily in months `1–12` (`47.44%` churn rate in `0–12m` vs. `9.51%` in `49–72m`).
2. **Contract commitment is strongly associated with retention:** `Month-to-month` accounts show `42.71%` churn vs. `2.83%` for `Two year` contracts.
3. **Fiber optic + high monthly charges + missing support add-ons:** `Fiber optic` (`41.89%`), `Electronic check` (`45.29%`), and lacking `OnlineSecurity`/`TechSupport` (`~41.7%`) are all associated with higher churn—note that these factors often co-occur (correlation $\neq$ causation: e.g., fiber plans cost more and may correlate with month-to-month signups).
4. **Collinearity (`tenure` vs `TotalCharges` = `0.826`):** `TotalCharges` roughly equals `tenure × MonthlyCharges`. Tree models handle this easily, while linear models benefit from regularization (`L2`) and potentially engineered ratio/difference features (`RET-013`).

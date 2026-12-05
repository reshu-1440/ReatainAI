# RetainAI — Dataset Documentation (`RET-003`)

**Document ID:** `RET-003`  
**Project:** RetainAI – Customer Retention Intelligence Platform  
**Status:** Approved / Completed (Sprint 0)  

---

## 1. Dataset Provenance, Source, and Licensing

- **Dataset Name:** Telco Customer Churn (IBM Watson Analytics Sample Dataset)
- **Local File:** `data/Customer-Churn.csv` (977,501 bytes)
- **Acquisition Script:** `data/data.py` using `kagglehub.dataset_download("blastchar/telco-customer-churn")` (Kaggle slug: `blastchar/telco-customer-churn`, bundle version `1`)
- **Original Context:** A fictional/anonymized telecommunications customer snapshot originally published by IBM for analytics and churn modeling education. Each row represents one subscriber account at a single point in time, along with whether that subscriber left within the last month (`Churn`).
- **Licensing & Commercial Use Note:** Public Kaggle/IBM sample dataset intended for learning, prototyping, and benchmarking. Before deploying RetainAI for a real commercial telecommunications client, the model **must** be retrained and validated on the client's own authorized, production-representative customer records.

---

## 2. Dataset Comparison (Why This Dataset Was Selected)

Per Sprint 0 discovery rules, at least two candidate telecom churn datasets were evaluated:

| Criterion | IBM Telco Customer Churn (`blastchar/telco-customer-churn`) | Alternative: Orange / Cell2Cell / Telco Call-Usage Datasets |
|---|---|---|
| **Size** | `7,043` rows × `21` columns | Typically `3,333` rows (Orange) or larger anonymized call-detail tables |
| **Feature Clarity** | Business-readable subscription, contract, add-on, and billing fields (`Contract`, `InternetService`, `PaymentMethod`, `MonthlyCharges`) | Heavy focus on raw call minutes (`Total day minutes`, `Intl calls`) or anonymized feature codes |
| **Alignment with RetainAI UI** | **High** — directly maps to a clean CRM/retention-agent customer input form | **Low/Medium** — raw call-switch aggregates are hard for retention staff to type manually |
| **Missing Data Profile** | `0` explicit `NaN`s; `11` hidden blank strings in `TotalCharges` (great for teaching data validation) | Varies; some versions pre-cleaned or heavily anonymized |
| **Decision** | **Provisionally Selected** (pending Sprint 1 data validation) | Rejected as primary dataset |

---

## 3. Verified Dataset Profile (Read-Only Inspection)

- **Total Rows:** `7,043`
- **Total Columns:** `21`
- **Exact Duplicate Rows:** `0`
- **Unique `customerID` Values:** `7,043` (100% unique)
- **Explicit Nulls (`NaN`):** `0` across all 21 columns
- **Blank / Whitespace Strings:** `11` in `TotalCharges`; `0` in all other 20 columns
- **Target (`Churn`) Breakdown:**
  - `No`: `5,174` (`73.46%`)
  - `Yes`: `1,869` (`26.54%`)

---

## 4. Complete 21-Column Data Dictionary

| # | Column | Raw Dtype | Semantic Type | Observed Values / Range | Role & Notes |
|---|---|---|---|---|---|
| 1 | `customerID` | `str` | Unique Identifier | 7,043 unique IDs (e.g., `7590-VHVEG`) | **Exclude from features** — arbitrary ID has no predictive meaning and risks memorization. |
| 2 | `gender` | `str` | Nominal Categorical (Binary) | `Female`, `Male` | Candidate feature (check fairness/impact during EDA). |
| 3 | `SeniorCitizen` | `int64` | Binary Flag (Categorical in disguise) | `0`, `1` | Stored as integer `0/1` instead of `No/Yes`; treat as binary categorical, not continuous quantity. |
| 4 | `Partner` | `str` | Binary Categorical | `No`, `Yes` | Whether the customer has a partner. |
| 5 | `Dependents` | `str` | Binary Categorical | `No`, `Yes` | Whether the customer has dependents. |
| 6 | `tenure` | `int64` | Numerical (Discrete) | `0` to `72` | Number of months the customer has stayed with the company. |
| 7 | `PhoneService` | `str` | Binary Categorical | `No`, `Yes` | Whether the customer has phone service. |
| 8 | `MultipleLines` | `str` | Nominal Categorical | `No`, `No phone service`, `Yes` | Multi-line status; note structural dependency on `PhoneService`. |
| 9 | `InternetService` | `str` | Nominal Categorical | `DSL`, `Fiber optic`, `No` | Type of internet subscription. |
| 10 | `OnlineSecurity` | `str` | Nominal Categorical | `No`, `No internet service`, `Yes` | Add-on; structurally tied to `InternetService`. |
| 11 | `OnlineBackup` | `str` | Nominal Categorical | `No`, `No internet service`, `Yes` | Add-on; structurally tied to `InternetService`. |
| 12 | `DeviceProtection` | `str` | Nominal Categorical | `No`, `No internet service`, `Yes` | Add-on; structurally tied to `InternetService`. |
| 13 | `TechSupport` | `str` | Nominal Categorical | `No`, `No internet service`, `Yes` | Add-on; structurally tied to `InternetService`. |
| 14 | `StreamingTV` | `str` | Nominal Categorical | `No`, `No internet service`, `Yes` | Add-on; structurally tied to `InternetService`. |
| 15 | `StreamingMovies` | `str` | Nominal Categorical | `No`, `No internet service`, `Yes` | Add-on; structurally tied to `InternetService`. |
| 16 | `Contract` | `str` | Ordinal / Nominal Categorical | `Month-to-month`, `One year`, `Two year` | Contract commitment term. |
| 17 | `PaperlessBilling` | `str` | Binary Categorical | `No`, `Yes` | Whether billing is paperless. |
| 18 | `PaymentMethod` | `str` | Nominal Categorical | `Bank transfer (automatic)`, `Credit card (automatic)`, `Electronic check`, `Mailed check` | Payment channel. |
| 19 | `MonthlyCharges` | `float64` | Numerical (Continuous) | `18.25` to `118.75` | Current monthly billed amount. |
| 20 | `TotalCharges` | `str` | Numerical (stored as string) | Numeric strings + `11` blank/whitespace values | **Sprint 1 investigation (`RET-007`):** must inspect the 11 blank rows before converting to `float`. |
| 21 | `Churn` | `str` | Binary Target (`y`) | `No` (5,174), `Yes` (1,869) | **Target variable** — never passed as an inference input. |

---

## 5. Known Limitations & Representativeness Gaps

1. **Snapshot Bias (Static Cross-Section):** We have a single snapshot rather than time-series monthly billing history; we cannot see whether a customer's monthly charges recently increased.
2. **Domain & Scale Gap:** `7,043` historical sample records do not automatically reflect a live `100,000`-customer telecom operator's pricing, regional competition, or churn base rate.
3. **Missing Operational Signals:** No data on network outages, dropped calls, bandwidth throttling, customer support tickets, or competitor promotions.
4. **Structural Redundancy Across Add-ons:** Seven columns encode `"No phone service"` or `"No internet service"`, which partially duplicates `PhoneService` and `InternetService` (important for linear models and one-hot encoding in Sprint 2).
5. **Unverified `TotalCharges` Blanks:** `11` rows contain whitespace strings—to be formally investigated in Sprint 1 (`RET-007`) without silent deletion.

---

## 6. Acceptance Criteria (`RET-003`)

- [x] Dataset source, version, and licensing context are documented.
- [x] At least two datasets are compared and the selection is justified.
- [x] All 21 columns are documented with types, observed values, and roles.
- [x] Data limitations and representativeness gaps are documented.
- [x] PO / Technical Lead sign-off recorded after learner review.

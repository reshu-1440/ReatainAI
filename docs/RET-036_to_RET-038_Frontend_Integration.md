# RetainAI — Frontend Implementation & Integration (`RET-036` to `RET-038`)

**Document IDs:** `RET-036`, `RET-037`, `RET-038` | **Sprint:** 6 | **Status:** Completed  

## 1. Customer Input Form (`RET-036` — `CustomerForm.tsx`)

- Captures all **19 approved features** grouped across 4 sections (*Customer Profile*, *Account & Contract*, *Connectivity & Add-On Services*, *Billing Summary*).
- Enforces client-side validation (`tenure` `0–120` integer, `MonthlyCharges > 0`, `TotalCharges >= 0` with `0.00` rule at `tenure == 0`) and dependent-field consistency (`PhoneService="No"` locks `MultipleLines="No phone service"`; `InternetService="No"` locks all 6 add-ons to `"No internet service"`).
- Includes 1-click sample presets (*Sample High Risk*, *Sample Loyal*, *Reset*) for rapid analyst testing.

## 2. Secure API Integration (`RET-037` — `src/bff/main.py` & `frontend/src/services/api.ts`)

- React communicates exclusively with `/bff/health` and `/bff/predictions` on the same origin.
- `src/bff/main.py` holds `RETAINAI_UI_API_KEY` server-side and injects `X-API-Key` when forwarding to FastAPI `/api/v1/*`.
- Production bundle security scan verified **0 secret strings** inside `frontend/dist/assets/*.js`.
- Live BFF $\leftrightarrow$ API verification: `/bff/health` `200 OK`, `POST /bff/predictions` `200 OK` (`0.8843` probability for high-risk preset), `GET /bff/predictions` `200 OK`, and invalid `tenure=-5` rejected with `422`.

## 3. Prediction Dashboard & History (`RET-038` — `PredictionPanel.tsx` & `PredictionHistory.tsx`)

- **Assessment Panel:** Displays predicted class (`Yes`/`No`), calibrated probability gauge with an explicit **`11.0%` operating threshold marker**, plain-English probability caveat (*probability $\neq$ certainty*), contextual retention guidance, observed profile risk signals, and audit `request_id` + `model_version`.
- **History Dashboard:** Displays KPI summary strip (`Total`, `Flagged Churn Share`, `Mean Probability`, `Mean Latency`) and searchable/filterable prediction table backed by `GET /bff/predictions`.

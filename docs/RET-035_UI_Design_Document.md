# RetainAI — Frontend Architecture & UI Design Document (`RET-035`)

**Document ID:** `RET-035` | **Sprint:** 6 | **Stack:** React 19 + TypeScript + Vite (backed by Server-Side BFF Proxy) | **Status:** Approved  

---

## 1. Framework Decision: React vs. Streamlit

| Criterion | Streamlit | React + TypeScript + Vite (+ Server BFF) |
|---|---|---|
| **Development Speed** | Very fast for prototypes | Moderate (requires Node/Vite + component structure) |
| **UI / UX Craft & Layout Control** | Limited default widget styling | **Full design control** (custom grid, tabular typography, threshold gauge, smart dependent-field locking) |
| **API Credential Security** | Server-side Python by default | **Requires a Backend-for-Frontend (BFF)** so `X-API-Key` never touches browser JS |
| **Decision** | Alternative for rapid internal MVPs | **Selected** to deliver a production-grade UX while enforcing strict server-side secret isolation via BFF |

---

## 2. Security Architecture (Zero Secrets in Browser)

Per `NFR-02` and `churn_prediction.pdf` (pp. 40–41), the React SPA **never** holds `X-API-Key` or `X-Admin-Key`:

```mermaid
flowchart LR
    Browser["React SPA (Browser)"] -->|"Same-Origin /bff/* (No API Keys)"| BFF["Server-Side BFF Proxy (src/bff/app.py)"]
    BFF -->|"Attaches server-env X-API-Key"| API["FastAPI Prediction API (/api/v1/*)"]
    API -->|"Auth + Inference + Persist"| DB[("Database")]
```

---

## 3. Visual Design System (Senior Enterprise Analytics Theme)

- **Aesthetic Direction:** Clean light-slate enterprise workspace (inspired by Stripe / Linear / Datadog analytics consoles) built for all-day use by telecom retention analysts.
- **Palette:**
  - Canvas: `#F7F8FA` | Card Surface: `#FFFFFF` | Hairline Borders: `#E2E8F0`
  - Primary Ink: `#0F172A` | Secondary Ink: `#475569` | Muted Ink: `#64748B`
  - Brand Cobalt Accent: `#1D4ED8` (Hover `#1E40AF`)
  - Semantic Risk Tokens: High Risk `#DC2626` / `#FEF2F2`, Watch `#D97706` / `#FFFBEB`, Retained `#059669` / `#ECFDF5`
- **Typography:** Clean geometric sans-serif + `tabular-nums` monospace for probabilities, thresholds, charges, latencies, and request UUIDs.

---

## 4. Layout & User Flow Wireframe

1. **Top Bar (`56px`):** Brand identity (`RetainAI`), view switcher (`Risk Predictor` | `Prediction History`), live `/bff/health` status badge (`Model v1.0.0`).
2. **Risk Predictor View (`7 / 5` Desktop Grid):**
   - **Left (`7 cols`) — 19-Feature Customer Form (`RET-036`):** 4 grouped fieldsets (*Customer Profile*, *Account & Contract*, *Services & Add-ons*, *Billing*), quick sample-profile presets, automatic dependent-field consistency (`InternetService="No"` locks add-ons to `"No internet service"`), and inline validation.
   - **Right (`5 cols`) — Sticky Prediction Assessment Panel (`RET-038`):** Displays predicted label (`Yes`/`No`), calibrated churn probability vs. `11.0%` operating threshold marker bar, probability-vs-certainty explanation, contextual retention guidance, observed risk signals, and audit UUID.
3. **Prediction History View (`RET-038`):** Live KPI summary strip (`Total`, `Flagged Rate`, `Avg Probability`, `Avg Latency`) + searchable table backed by `GET /bff/predictions`.

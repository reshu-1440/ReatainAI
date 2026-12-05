# RetainAI — Business Requirements Document (BRD)

**Document ID:** `RET-001`  
**Project:** RetainAI – Customer Retention Intelligence Platform  
**Industry:** Telecommunications (Internet & Mobile Services)  
**Version:** 1.0  
**Status:** Approved / Completed (Sprint 0 – Phase 0)  

---

## 1. Executive Summary & Business Problem

The client telecommunications company is losing subscribers to competitors every month. Retaining an existing customer is significantly less expensive than acquiring a new one, and losing a recurring subscriber results in lost Customer Lifetime Value (CLV).

**Business Objective:**  
Build an intelligent churn prediction platform that identifies customers likely to discontinue service (`Churn = Yes` vs. `Churn = No`) and provides an estimated churn probability so the retention team can prioritize outreach and take preventive action before the customer cancels.

---

## 2. Error Cost & Business Priority

Not all prediction errors cost the company equally:

| Prediction Outcome | Meaning | Business Impact |
|---|---|---|
| **False Negative (FN)** | Model predicts *No Churn*, but customer actually leaves | **High cost:** Lost recurring monthly revenue plus higher Customer Acquisition Cost (CAC) to replace the customer. |
| **False Positive (FP)** | Model predicts *Churn*, but customer would have stayed | **Moderate/low cost:** Wasted retention outreach or small promotional discount; excessive false positives can strain retention team capacity. |

**Business Rule:** Missing an actual churner (`FN`) is generally costlier than contacting a loyal customer (`FP`). Model evaluation and operating thresholds must reflect this asymmetry rather than optimizing raw accuracy alone.

---

## 3. Stakeholders & System Actors

| Actor | Role in RetainAI |
|---|---|
| **Client Company** | Telecommunications provider integrating RetainAI into retention workflows |
| **Client Application / Retention Team** | Submits customer subscription/billing/service attributes and acts on risk predictions |
| **API Consumer** | Authorized system authenticating with an API key to request predictions |
| **Administrator** | Provisions/revokes client API keys and monitors API usage |
| **ML Engineer** | Researches, trains, evaluates, calibrates, and maintains the ML pipeline |
| **Backend / Frontend Engineer** | Builds and integrates the prediction REST API, database, and UI |
| **QA Engineer** | Validates functional correctness, edge cases, and security |
| **Product Owner (PO)** | Defines requirements and approves deliverables at each gate |

---

## 4. Expected Inputs & Outputs (Initial Scope)

- **Input (19 Customer Attributes):** Subscription, demographic, service add-on, contract, and billing fields (excluding `customerID` as a non-predictive identifier and `Churn` as the target variable, subject to formal feature approval in `RET-011`).
- **Output:**
  - Predicted class (`Yes` / `No`)
  - Churn probability score (must be evaluated for probability calibration before treating scores as true risk estimates)
  - Model version and request tracking metadata

---

## 5. Functional Requirements (`FR`)

*What the platform must do:*

| ID | Requirement | Priority |
|---|---|---|
| `FR-01` | Accept customer information via API and frontend form | High |
| `FR-02` | Validate incoming customer fields (types, allowed values, required fields) | High |
| `FR-03` | Authenticate prediction API requests using API keys | High |
| `FR-04` | Generate binary churn predictions (`Yes` / `No`) | High |
| `FR-05` | Return an estimated churn probability with each prediction | High |
| `FR-06` | Display predicted class and churn probability on the frontend | High |
| `FR-07` | Support API key creation and revocation (admin-only) | High |
| `FR-08` | Record prediction request metadata in a database | Medium |
| `FR-09` | Provide prediction history retrieval where authorized | Medium |
| `FR-10` | Provide model performance reports | Medium |
| `FR-11` | Allow administrators to monitor API usage | Medium |
| `FR-12` | Support future model versions without breaking existing clients | Medium |

---

## 6. Non-Functional Requirements (`NFR`)

*Quality, security, and operational constraints:*

| ID | Requirement |
|---|---|
| `NFR-01` | API responses must be reliable and consistent |
| `NFR-02` | API keys must be stored securely (hashed at rest; never stored in plaintext or exposed in client-side frontend code) |
| `NFR-03` | Sensitive customer information must be protected |
| `NFR-04` | Invalid or unauthorized requests must return clear, meaningful HTTP error responses |
| `NFR-05` | All API endpoints, schemas, and error codes must be documented |
| `NFR-06` | Trained model and preprocessing artifacts must be version-controlled |
| `NFR-07` | Model deployments must be reproducible across environments |
| `NFR-08` | Application logs must never expose API secrets or unnecessary sensitive customer data |
| `NFR-09` | System behavior must be covered by automated tests |
| `NFR-10` | The system must be containerized and deployable independently of a developer laptop |

*(Concrete latency, availability, and throughput SLAs will be defined during architecture planning.)*

---

## 7. Project Scope (Version 1)

### In Scope (v1)
- Supervised binary classification ML pipeline trained and validated on the telecom dataset
- Probability calibration and business-cost-aligned threshold selection
- FastAPI REST backend with API key authentication and PostgreSQL persistence
- Web UI for submitting customer records, viewing predictions/probabilities, and viewing authorized history
- Automated test suite, Docker packaging, cloud deployment, and monitoring/handover documentation

### Out of Scope (v1 — Deferred to Future Releases)
- Automated outbound marketing actions (e.g., automatically emailing or applying billing discounts to customers)
- Real-time streaming ingestion from live billing/network switches
- Multi-tenant billing or self-service public developer portal

---

## 8. Business Limitations & Risks

1. **Dataset Provenance & Domain Mismatch:** Initial development uses a public historical dataset (`7,043` records, `21` columns). Real client telecom data will differ in pricing, customer demographics, and baseline churn rate; performance on this dataset does **not** guarantee identical performance on live client data without client-specific validation.
2. **Temporal / Concept Drift:** Customer preferences, competitor plans, and economic conditions change over time, requiring ongoing monitoring and periodic retraining.
3. **Missing Behavioral Signals:** The available dataset lacks operational signals such as network outage history, support call frequency, and actual data/voice usage volume.
4. **Probability Misinterpretation Risk:** Raw classifier scores (`predict_proba()`) are not guaranteed to equal true real-world probabilities without calibration testing.

---

## 9. Acceptance Criteria (`RET-001`)

- [x] Business problem is clearly documented.
- [x] Target users and system actors are identified.
- [x] Functional and non-functional requirements are documented.
- [x] Business limitations and v1 scope boundaries are defined.
- [x] PO / Technical Lead sign-off recorded after learner review.

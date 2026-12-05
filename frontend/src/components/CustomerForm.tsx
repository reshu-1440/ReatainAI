import { useState, type FormEvent } from "react";
import { AlertCircle, RotateCcw, Sparkles } from "lucide-react";
import {
  DEFAULT_CUSTOMER,
  HIGH_RISK_PRESET,
  LOYAL_PRESET,
  type CustomerFeatures,
  type InternetAddonValue,
} from "../types/retainai";

interface CustomerFormProps {
  value: CustomerFeatures;
  onChange: (next: CustomerFeatures) => void;
  onSubmit: (validated: CustomerFeatures) => Promise<void>;
  isLoading: boolean;
}

const ADDON_FIELDS: Array<{ key: keyof CustomerFeatures; label: string }> = [
  { key: "OnlineSecurity", label: "Online Security" },
  { key: "OnlineBackup", label: "Online Backup" },
  { key: "DeviceProtection", label: "Device Protection" },
  { key: "TechSupport", label: "Tech Support" },
  { key: "StreamingTV", label: "Streaming TV" },
  { key: "StreamingMovies", label: "Streaming Movies" },
];

export function CustomerForm({
  value,
  onChange,
  onSubmit,
  isLoading,
}: CustomerFormProps) {
  const [errors, setErrors] = useState<Record<string, string>>({});

  function updateField<K extends keyof CustomerFeatures>(
    field: K,
    nextVal: CustomerFeatures[K]
  ) {
    const updated: CustomerFeatures = { ...value, [field]: nextVal };

    // Keep dependent telecom service fields consistent before submission
    if (field === "PhoneService" && nextVal === "No") {
      updated.MultipleLines = "No phone service";
    } else if (
      field === "PhoneService" &&
      nextVal === "Yes" &&
      updated.MultipleLines === "No phone service"
    ) {
      updated.MultipleLines = "No";
    }

    if (field === "InternetService" && nextVal === "No") {
      for (const { key } of ADDON_FIELDS) {
        (updated[key] as InternetAddonValue) = "No internet service";
      }
    } else if (
      field === "InternetService" &&
      nextVal !== "No" &&
      updated.OnlineSecurity === "No internet service"
    ) {
      for (const { key } of ADDON_FIELDS) {
        (updated[key] as InternetAddonValue) = "No";
      }
    }

    if (field === "tenure" && Number(nextVal) === 0) {
      updated.TotalCharges = 0;
    }

    setErrors((prev) => {
      const copy = { ...prev };
      delete copy[String(field)];
      return copy;
    });
    onChange(updated);
  }

  function validate(form: CustomerFeatures): Record<string, string> {
    const errs: Record<string, string> = {};
    if (!Number.isInteger(form.tenure) || form.tenure < 0 || form.tenure > 120) {
      errs.tenure = "Tenure must be a whole number between 0 and 120 months.";
    }
    if (!Number.isFinite(form.MonthlyCharges) || form.MonthlyCharges <= 0 || form.MonthlyCharges > 10000) {
      errs.MonthlyCharges = "Monthly charges must be between $0.01 and $10,000.";
    }
    if (!Number.isFinite(form.TotalCharges) || form.TotalCharges < 0) {
      errs.TotalCharges = "Total charges must be $0 or greater.";
    }
    if (form.tenure > 0 && form.TotalCharges === 0) {
      errs.TotalCharges = "Customers with tenure > 0 should have positive total charges.";
    }
    return errs;
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const validationErrors = validate(value);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }
    setErrors({});
    await onSubmit(value);
  }

  const noInternet = value.InternetService === "No";
  const noPhone = value.PhoneService === "No";

  return (
    <form className="card form-card" onSubmit={handleSubmit} noValidate>
      <div className="card-header">
        <div>
          <h2 className="card-title">Subscriber Intake Profile</h2>
          <p className="card-subtitle">
            Enter the 19 approved subscription, service, and billing attributes.
          </p>
        </div>
        <div className="preset-actions">
          <button
            type="button"
            className="btn-ghost"
            onClick={() => {
              setErrors({});
              onChange(HIGH_RISK_PRESET);
            }}
          >
            Sample High Risk
          </button>
          <button
            type="button"
            className="btn-ghost"
            onClick={() => {
              setErrors({});
              onChange(LOYAL_PRESET);
            }}
          >
            Sample Loyal
          </button>
          <button
            type="button"
            className="btn-ghost"
            title="Reset form"
            onClick={() => {
              setErrors({});
              onChange(DEFAULT_CUSTOMER);
            }}
          >
            <RotateCcw size={14} />
          </button>
        </div>
      </div>

      {/* Section 1: Customer Profile */}
      <fieldset className="form-section">
        <legend className="section-label">1. Customer Profile</legend>
        <div className="grid-4">
          <label className="field">
            <span>Gender</span>
            <select
              value={value.gender}
              onChange={(e) =>
                updateField("gender", e.target.value as CustomerFeatures["gender"])
              }
            >
              <option value="Female">Female</option>
              <option value="Male">Male</option>
            </select>
          </label>

          <label className="field">
            <span>Senior Citizen</span>
            <select
              value={value.SeniorCitizen}
              onChange={(e) =>
                updateField("SeniorCitizen", Number(e.target.value) as 0 | 1)
              }
            >
              <option value={0}>No (0)</option>
              <option value={1}>Yes (1)</option>
            </select>
          </label>

          <label className="field">
            <span>Partner</span>
            <select
              value={value.Partner}
              onChange={(e) =>
                updateField("Partner", e.target.value as CustomerFeatures["Partner"])
              }
            >
              <option value="No">No</option>
              <option value="Yes">Yes</option>
            </select>
          </label>

          <label className="field">
            <span>Dependents</span>
            <select
              value={value.Dependents}
              onChange={(e) =>
                updateField(
                  "Dependents",
                  e.target.value as CustomerFeatures["Dependents"]
                )
              }
            >
              <option value="No">No</option>
              <option value="Yes">Yes</option>
            </select>
          </label>
        </div>
      </fieldset>

      {/* Section 2: Account & Contract */}
      <fieldset className="form-section">
        <legend className="section-label">2. Account &amp; Contract</legend>
        <div className="grid-4">
          <label className="field">
            <span>Tenure (Months)</span>
            <input
              type="number"
              min={0}
              max={120}
              step={1}
              value={value.tenure}
              onChange={(e) => updateField("tenure", Number(e.target.value))}
            />
            {errors.tenure && (
              <span className="field-error">
                <AlertCircle size={12} /> {errors.tenure}
              </span>
            )}
          </label>

          <label className="field">
            <span>Contract Term</span>
            <select
              value={value.Contract}
              onChange={(e) =>
                updateField("Contract", e.target.value as CustomerFeatures["Contract"])
              }
            >
              <option value="Month-to-month">Month-to-month</option>
              <option value="One year">One year</option>
              <option value="Two year">Two year</option>
            </select>
          </label>

          <label className="field">
            <span>Paperless Billing</span>
            <select
              value={value.PaperlessBilling}
              onChange={(e) =>
                updateField(
                  "PaperlessBilling",
                  e.target.value as CustomerFeatures["PaperlessBilling"]
                )
              }
            >
              <option value="Yes">Yes</option>
              <option value="No">No</option>
            </select>
          </label>

          <label className="field">
            <span>Payment Method</span>
            <select
              value={value.PaymentMethod}
              onChange={(e) =>
                updateField(
                  "PaymentMethod",
                  e.target.value as CustomerFeatures["PaymentMethod"]
                )
              }
            >
              <option value="Electronic check">Electronic check</option>
              <option value="Mailed check">Mailed check</option>
              <option value="Bank transfer (automatic)">
                Bank transfer (automatic)
              </option>
              <option value="Credit card (automatic)">
                Credit card (automatic)
              </option>
            </select>
          </label>
        </div>
      </fieldset>

      {/* Section 3: Services & Add-ons */}
      <fieldset className="form-section">
        <legend className="section-label">3. Connectivity &amp; Add-On Services</legend>
        <div className="grid-3">
          <label className="field">
            <span>Phone Service</span>
            <select
              value={value.PhoneService}
              onChange={(e) =>
                updateField(
                  "PhoneService",
                  e.target.value as CustomerFeatures["PhoneService"]
                )
              }
            >
              <option value="Yes">Yes</option>
              <option value="No">No</option>
            </select>
          </label>

          <label className="field">
            <span>Multiple Lines</span>
            <select
              disabled={noPhone}
              value={value.MultipleLines}
              onChange={(e) =>
                updateField(
                  "MultipleLines",
                  e.target.value as CustomerFeatures["MultipleLines"]
                )
              }
            >
              {noPhone ? (
                <option value="No phone service">No phone service</option>
              ) : (
                <>
                  <option value="No">No</option>
                  <option value="Yes">Yes</option>
                </>
              )}
            </select>
          </label>

          <label className="field">
            <span>Internet Service</span>
            <select
              value={value.InternetService}
              onChange={(e) =>
                updateField(
                  "InternetService",
                  e.target.value as CustomerFeatures["InternetService"]
                )
              }
            >
              <option value="Fiber optic">Fiber optic</option>
              <option value="DSL">DSL</option>
              <option value="No">No</option>
            </select>
          </label>
        </div>

        <div className="grid-3 addon-grid">
          {ADDON_FIELDS.map(({ key, label }) => (
            <label key={key} className="field">
              <span>{label}</span>
              <select
                disabled={noInternet}
                value={value[key] as string}
                onChange={(e) =>
                  updateField(key, e.target.value as InternetAddonValue)
                }
              >
                {noInternet ? (
                  <option value="No internet service">No internet service</option>
                ) : (
                  <>
                    <option value="No">No</option>
                    <option value="Yes">Yes</option>
                  </>
                )}
              </select>
            </label>
          ))}
        </div>
      </fieldset>

      {/* Section 4: Billing */}
      <fieldset className="form-section form-section-last">
        <legend className="section-label">4. Billing Summary</legend>
        <div className="grid-2">
          <label className="field">
            <span>Monthly Charges (USD)</span>
            <input
              type="number"
              min={0.01}
              max={10000}
              step="0.05"
              className="mono-input"
              value={value.MonthlyCharges}
              onChange={(e) =>
                updateField("MonthlyCharges", Number(e.target.value))
              }
            />
            {errors.MonthlyCharges && (
              <span className="field-error">
                <AlertCircle size={12} /> {errors.MonthlyCharges}
              </span>
            )}
          </label>

          <label className="field">
            <span>
              Total Charges (USD)
              {value.tenure === 0 && (
                <em className="field-hint"> · $0.00 for new tenure=0 accounts</em>
              )}
            </span>
            <input
              type="number"
              min={0}
              step="0.05"
              className="mono-input"
              value={value.TotalCharges}
              onChange={(e) =>
                updateField("TotalCharges", Number(e.target.value))
              }
            />
            {errors.TotalCharges && (
              <span className="field-error">
                <AlertCircle size={12} /> {errors.TotalCharges}
              </span>
            )}
          </label>
        </div>
      </fieldset>

      <div className="form-footer">
        <span className="footer-note">
          Validated client-side &amp; via Pydantic v2 before scoring.
        </span>
        <button type="submit" className="btn-primary" disabled={isLoading}>
          <Sparkles size={15} />
          {isLoading ? "Scoring Subscriber..." : "Run Churn Prediction"}
        </button>
      </div>
    </form>
  );
}
